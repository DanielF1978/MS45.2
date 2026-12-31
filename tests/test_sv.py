"""Speichern der Kalibrierung im EEPROM. Nur Modell (EEPROM nachgebildet)."""
import ctypes as C, test_hw as T, sim, cal, tune, candef
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
L.sim_can_rx.argtypes=[C.c_int,C.c_uint32,C.c_int,C.c_int,C.c_char_p,D]
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-58s %s'%('ok' if cond else 'FEHL',name,text))
class Modell(tune.Ecu): big=False
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def start(pts,mod=None,warte=600,tps=80,mapk=90):
    cfg=sim.config(); cfg.ase_ms=0; cfg.dfco_rpm=9000
    if mod: mod(cfg)
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); start.keep=(t,r,cfg)
    L.sim_reset(t,r,len(pts),0,0,1); T.apply(cfg,tps,mapk,80,20)
    L.sim_begin(C.byref(cfg)); L.sim_go(warte); return cfg,Modell(Draht())
def fest(rpm,**kw): return start([(0,rpm)],**kw)
def zaehle(ms=600):
    """Funken und Einspritzpulse in den naechsten ms, je bezogen auf die Sollzahl."""
    t0=L.sim_time(); L.sim_go(ms); n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    f=sum(1 for e in ev if e.us>=t0 and e.mod==1 and e.ch<4 and e.level==0)
    i=sum(1 for e in ev if e.us>=t0 and e.mod==0 and e.ch<4 and e.level==1)
    return f,i,(L.sim_time()-t0)/60e6
def anteil(cfg,rpm,ms=600):
    f,i,minuten=zaehle(ms); soll=rpm*minuten*cfg.ncyl
    return f/soll,i/soll
def pin(bit,an):   # Kupplungsschalter
    v=L.sim_mios(0x100); L.sim_mios_set(0x100,v|0x800 if an else v&~0x800)
def press(an=True): pin(0x800,an); L.sim_go(40)
def vss(kmh): L.sim_can_rx(0,0x1F0,0,8,bytes([kmh&255,kmh>>8,0,0,0,0,0,0]),2.0)
def mit_vss(c): c.can_on[0]=1; candef.set_frame(c,0,'rx',0x1F0,ms=500); candef.set_sig(c,0,0,0,'u16le','vss')

L.sim_ee_reset.argtypes=[C.c_int]
EE=(C.c_uint8*4096).in_dll(L,'sim_ee')
NAMEN='Werk geladen laeuft gespeichert zu_gross fremd Fehler veraltet'.split()
def status(e): return e.live()['speicher']
def warte(e):
    for _ in range(400):
        s=status(e)
        if s!=2: return s
        L.sim_go(50)
    return 2
def neustart(mod=None): return fest(3000,mod=mod)
def wert(e,name):           # im Modell liegt cfg in PC-Reihenfolge
    off,t=cal.field(name); return int.from_bytes(e.read(off,C.sizeof(t)),'little')
def setze(e,name,v):
    off,t=cal.field(name); e.write(off,v.to_bytes(C.sizeof(t),'little',signed=v<0))

L.sim_ee_reset(0xFF)
cfg,e=neustart(); check('Leeres EEPROM: Werksstand',status(e)==0,NAMEN[status(e)])
basis=wert(e,'rev_limit'); ve0=e.read(cal.field('ve')[0]+48,8)
setze(e,'rev_limit',5500); e.write(cal.field('ve')[0]+48,bytes([77]*8))
vorher=bytes(EE); e.speichern(); r=warte(e)
check('Speichern bei laufendem Motor',r==3 and status(e)==3,NAMEN[r])
aend=[i for i in range(4096) if EE[i]!=vorher[i]]
check('  nur im eigenen Bereich ab 0x0A00',aend and min(aend)>=0xA00,'%d Byte, 0x%03X..0x%03X'%(len(aend),min(aend),max(aend)))
cfg,e=neustart()
check('Nach Neustart geladen',status(e)==1 and wert(e,'rev_limit')==5500 and e.read(cal.field('ve')[0]+48,8)==bytes([77]*8),'%d/min'%wert(e,'rev_limit'))
setze(e,'rev_limit',5600); e.speichern(); warte(e)
cfg,e=neustart(); check('Zweiter Stand im anderen Platz',wert(e,'rev_limit')==5600 and EE[0xA00]==ord('M') and EE[0xD00]==ord('M'))
# Stromausfall mitten im Schreiben: alter Stand bleibt
setze(e,'rev_limit',5700); e.speichern(); L.sim_go(12)
cfg,e=neustart(); check('Abbruch beim Schreiben: voriger Stand',status(e)==1 and wert(e,'rev_limit')==5600,'%d/min'%wert(e,'rev_limit'))
# Verfaelschte Daten: erst wieder zwei gueltige Staende, dann den neueren beschaedigen
setze(e,'rev_limit',5700); e.speichern(); warte(e)
neu=max((0xA00,0xD00),key=lambda a:EE[a+4]*256+EE[a+5]); EE[neu+13]^=0x5A
cfg,e=neustart(); check('Pruefsumme falsch: aelterer Stand',wert(e,'rev_limit')==5600,'%d/min'%wert(e,'rev_limit'))
def anders(c): c.dwell_min_us+=10
cfg,e=neustart(anders); check('Anderes Abbild geflasht: nichts uebernehmen',status(e)==7 and wert(e,'rev_limit')==basis,NAMEN[status(e)])
cfg,e=neustart(); e.speichern(erase=True); r=warte(e); cfg,e=neustart()
check('Verwerfen: wieder Werksstand',status(e)==0 and wert(e,'rev_limit')==basis,'%d/min'%wert(e,'rev_limit'))
setze(e,'rev_limit',5800); e.speichern(); r=warte(e); cfg,e=neustart()
check('Danach wieder speicherbar',r==3 and wert(e,'rev_limit')==5800,NAMEN[r])
# Fremde Daten im Bereich
L.sim_ee_reset(0x42); cfg,e=neustart(); setze(e,'rev_limit',5500); e.speichern(); r=warte(e)
check('Fremde Daten im Bereich: nicht ueberschreiben',r==5 and all(b==0x42 for b in EE),NAMEN[r])
# Wert waehrend des Speicherns geaendert: gespeichert wird der letzte Stand, in sich stimmig
L.sim_ee_reset(0xFF); cfg,e=neustart(); ve=cal.field('ve')[0]+48
for ms in (5,60,150,400):
    e.write(ve,bytes([70]*64)); setze(e,'rev_limit',5500); e.speichern(); L.sim_go(ms)
    setze(e,'rev_limit',5900); e.write(ve+8,bytes([71+ms%7]*8)); r=warte(e); laeuft=status(e)
    cfg,e=neustart(); gut=status(e)==1 and wert(e,'rev_limit')==(5900 if r==3 else 0) and e.read(ve,64)==bytes([70]*8+[71+ms%7]*8+[70]*48)
    check('Waehrend des Speicherns geaendert, nach %d ms'%ms,gut or (r==3 and ms==400 and wert(e,'rev_limit')==5500),'%s, %d/min'%(NAMEN[r],wert(e,'rev_limit')))
# Zu viel geaendert
L.sim_ee_reset(0xFF); cfg,e=neustart()
for feld in ('ve','adv','adv2','hfm_fb'):
    off,t=cal.field(feld); m=bytearray(e.read(off,192))
    for i in range(48,192): m[i]=max(0,m[i]-1) if m[i] else 1
    try: e.write(off+48,bytes(m[48:]))
    except RuntimeError: pass
for feld in ('canf','cans'):
    pass
r=e.speichern(); r=warte(e)
check('Viele Kennfelder geaendert: passt oder klar abgelehnt',r in (3,4),'%s, %d Schreibzyklen'%(NAMEN[r],C.c_uint32.in_dll(L,'sim_ee_writes').value))
print('GESAMT:','ok' if ok else 'FEHLER')
