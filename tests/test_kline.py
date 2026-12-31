"""K-Line: tune.py gegen die Firmware im Modell (SCI mit Zeichenzeit, Echo, 1 Zeichen Puffer)."""
import ctypes as C, random, test_hw as T, sim, cal, tune
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D; L.sim_sci_baud.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-52s %s'%('ok' if cond else 'FEHL',name,text))
class Draht:                                  # Ersatz fuer serial.Serial; die Modellzeit laeuft beim Lesen
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def over(): return C.c_int.in_dll(L,'sim_sci_overruns').value
def start(rpm=900,**kw):
    cfg=sim.config(); cfg.ase_ms=0
    for k,v in kw.items(): setattr(cfg,k,v)
    t=(D*1)(0); r=(D*1)(rpm); start.keep=(t,r,cfg)
    L.sim_reset(t,r,1,0,0,1); T.apply(cfg,20,60); L.sim_begin(C.byref(cfg)); L.sim_go(600); return cfg
def wirft(f):
    try: f(); return ''
    except RuntimeError as e: return str(e)
# Modell-Firmware rechnet in PC-Byteordnung: Speicherbild und Werte hier in PC-Ordnung auslesen
cfg=start(); e=tune.Ecu(Draht())
name,ver,size=e.info(); check('Kennung',name=='MS45FW01' and size==C.sizeof(sim.Cfg),'%s Version %d, %d Byte'%(name,ver,size))
v=e.live(); check('Live-Werte',abs(v['rpm']-900)<5 and v['map_kpa']==60 and v['tps_pct']==20 and v['sync']==2 and v['cfg_err']==0 and v['flags']&1,
    '%d/min %d kPa %d%% Zuendung %.1f Grad Einspritzung %d us'%(v['rpm'],v['map_kpa'],v['tps_pct'],v['adv_01']/10,v['pw_us']))
raw=bytes(cfg); check('Kalibrierung lesen',e.read(0,size)==raw,'%d Byte'%size)
def w(name,val):                              # Schreiben in PC-Byteordnung (Modell)
    f=getattr(sim.Cfg,name); e.write(f.offset,int(val).to_bytes(f.size,'little',signed=val<0))
p0=e.live()['pw_us']; w('req_fuel_us',8000); L.sim_go(20); p1=e.live()['pw_us']
check('Verstellen wirkt sofort: req_fuel halbiert',cfg.req_fuel_us==8000 and 0.4<p1/p0<0.65,'%d -> %d us'%(p0,p1))
w('fix_adv',150); w('fix_on',1); L.sim_go(20); a=e.live()['adv_01']; w('fix_on',0); L.sim_go(20); b=e.live()['adv_01']
check('Fester Zuendwinkel ein und aus',a==150 and b!=150,'%.1f / %.1f Grad'%(a/10,b/10))
off=sim.Cfg.ve.offset+sim.Map.v.offset+3*12+5; e.write(off,bytes([77])); check('Einzelne Kennfeldzelle',cfg.ve.v[3][5]==77)
for feld,val in (('ncyl',2),('zyl_paar',1),('teeth',60),('ign_invert',1),('boost_out',5),('idle_freq_hz',200)):
    f=getattr(sim.Cfg,feld); alt=bytes(cfg); m=wirft(lambda:w(feld,val))
    check('Nur mit Flashen: %s'%feld,'nicht im Lauf' in m and bytes(cfg)==alt,m)
for feld,val in (('dwell_max_us',20000),('rev_limit',15000),('rev_limit',100),('tooth0_btdc',-5),('crank_adv',900),('idle_max',150)):
    alt=bytes(cfg); m=wirft(lambda:w(feld,val)); check('Grenze: %s = %d'%(feld,val),'abgelehnt' in m and bytes(cfg)==alt,m)
alt=bytes(cfg); m=wirft(lambda:e.write(sim.Cfg.adv.offset+sim.ZMap.v.offset,bytes([127]))); check('Grenze: Zuendkennfeld 90 Grad','abgelehnt' in m and bytes(cfg)==alt,m)
m=wirft(lambda:e.read(size-4,8)); check('Lesen ueber das Ende wird abgelehnt',m!='',m)
m=wirft(lambda:e.request([0x10,0x86])); check('Unbekannter Dienst',m=='Dienst unbekannt',m)
# Muell auf der Leitung und falsche Pruefsumme
d=e.s; alt=bytes(cfg)
for muell in (bytes([0xB8,0x12,0xF1,2,0x21,0xF0,0x00]),bytes(random.Random(1).randrange(256) for _ in range(300)),bytes([0xB8,0x12,0xF1,250])+bytes(50)):
    d.write(muell); L.sim_go(150)
d.reset_input_buffer()
check('Muell und falsche Pruefsumme: keine Wirkung, danach wieder Antwort',bytes(cfg)==alt and e.info()[0]=='MS45FW01')
cfg=start(boost_out=sim.OUT['X4_4'],boost_cut_kpa=200); e=tune.Ecu(Draht()); e.info()
alt=bytes(cfg); m=wirft(lambda:w('boost_cut_kpa',0)); check('Ladedruck an: Abschaltdruck nicht loeschbar','abgelehnt' in m and bytes(cfg)==alt,m)
# Dauerbetrieb bei hoher Drehzahl: stoert die Schnittstelle den Motor?
cfg=start(6500); e=tune.Ecu(Draht()); v0=e.live(); n=0; t0=L.sim_time(); o0=over()
while L.sim_time()-t0<3e6:
    e.live(); n+=1
    if n%5==0: e.write(sim.Cfg.ve.offset+sim.Map.v.offset,bytes(64))
    if n%7==0: e.read(0,200)
v=e.live()
check('6500/min, Dauerabfrage mit Schreiben',v['sync']==2 and v['sync_losses']==v0['sync_losses'] and v['late']==v0['late'] and v['noise']==v0['noise'],
      '%d Abfragen in 3 s, Verluste %d, verpasst %d, Empfangsueberlaeufe %d'%(n,v['sync_losses'],v['late'],over()-o0))
# Namenszugriff von tune.py gegen ein Speicherbild wie im Steuergeraet (big-endian)
class Bild(tune.Ecu):
    def __init__(self): self.m=bytearray(cal.to_bytes(sim.config()))
    def read(self,off,n): return bytes(self.m[off:off+n])
    def write(self,off,d): self.m[off:off+len(d)]=d
b=Bild(); c=sim.config()
check('tune get: Zahl, Kurve, Kennfeld',b.get('rev_limit')==c.rev_limit and b.get('fix_adv')==c.fix_adv and b.get('adv_clt.y')==list(c.adv_clt.y)
      and b.get('adv.rpm')==list(c.adv.rpm) and b.get('ve.v')[3][5]==c.ve.v[3][5] and b.get('boost_target')['x']==list(c.boost_target.x))
b.set('rev_limit',[5800]); b.set('adv_clt.y',[-30,0,0,0,0,0,10,20]); b.set('ve.v',[3,5,77]); b.set('crank_adv',[-20])
n=cal.from_bytes(bytes(b.m))
check('tune set: Zahl, Kurve, Kennfeldzelle, negativ',n.rev_limit==5800 and list(n.adv_clt.y)==[-30,0,0,0,0,0,10,20] and n.ve.v[3][5]==77 and n.crank_adv==-20)

# ---- FEAT_BMW_DIAG: Baudumschaltung (SID 10), freie Messwertliste (SID 2C/21 F0), TesterPresent (SID 3E)
cfg=start(); e=tune.Ecu(Draht())
fest=e.request([0x21,0xF0])
r=e.request([0x10,0x81,6,0x01,0xE8,0x48]); check('SID 10: Baudumschaltung auf 125000',r==b'\x50',r.hex())
check('  Register passt zur neuen Baudrate',abs(L.sim_sci_baud()-125000)<2000,'%.0f Baud'%L.sim_sci_baud())
e.request([0x10,0x81,3]); check('  zurueck auf 38400',abs(L.sim_sci_baud()-37879)<5,'%.0f Baud'%L.sim_sci_baud())
m=wirft(lambda:e.request([0x10,0x81,6,0,0,1])); check('  zu niedrige Baudrate abgelehnt','abgelehnt' in m,m)
r=e.request([0x3E]); check('SID 3E: TesterPresent',r==b'\x7E',r.hex())
off=sim.Cfg.rev_limit.offset; off2=sim.Cfg.fix_adv.offset
m1=[1,1,2,off>>16&0xFF,off>>8&0xFF,off&0xFF]
m2=[1,2,2,off2>>16&0xFF,off2>>8&0xFF,off2&0xFF]
r=e.request([0x2C,0xF0]+m1+m2); check('SID 2C: Messwertliste definieren',r==b'\x6C\xF0',r.hex())
d=e.request([0x21,0xF0])
soll=e.read(off,2)+e.read(off2,2)                   # Rohbytes wie SID 23, in der Reihenfolge des Rechners beim Test
check('SID 21 F0: liest die eigene Liste statt der festen',d[2:]==soll,d.hex())
e.request([0x2C,0xF0,4])
d=e.request([0x21,0xF0])
check('  nach dem Loeschen wieder die feste Liste',len(d)==len(fest),'%d/%d Byte'%(len(d),len(fest)))

# ---- Kennungen (eigene Platzhalter)
d=e.request([0x21,0x01]); check('SID 21 01: leere Liste',d[2:]==b'\xff'*73,d.hex())
for k,n in ((1,4),(2,21),(3,36),(4,51),(6,2)):
    r=e.request([0x22,0x25,k]); check('SID 22 250%d: Platzhalter, %d Byte'%(k,n),r[:3]==bytes([0x62,0x25,k]) and len(r)==3+n and (n<21 or r[3:].startswith(b'MS45.2-PLATZHALTER')),r.hex())
m=wirft(lambda:e.request([0x22,0x25,0x00])); check('  2500 (RAM, nicht bekannt) abgelehnt','abgelehnt' in m,m)
r=e.request([0x11,0x01]); check('SID 11: ECUReset (nur Bestaetigung)',r==b'\x51\x01',r.hex())
r=e.request([0x20]); check('SID 20: StopDiagnosticSession',r==b'\x60',r.hex())

# Achsen der Kennfelder: ve_ruhe immer, VANOS-Sollwerte nur mit zugehoerigem Ausgang
def achse(feld,o0,o1):
    import sim as S
    c=S.config(60,2); c.vvt_out[0],c.vvt_out[1]=o0,o1; g=L.kl_plausibel(C.byref(c)); getattr(c,feld).rpm[3]=1; return g,L.kl_plausibel(C.byref(c))
soll={('ve_ruhe',0,0):0,('ve_ruhe',1,1):0,('vvt_map_in',0,0):1,('vvt_map_in',0,2):1,('vvt_map_in',1,0):0,('vvt_map_ex',0,0):1,('vvt_map_ex',1,0):1,('vvt_map_ex',0,2):0}
ist={k:achse(*k) for k in soll}; check('Fallende Achse abgelehnt: ve_ruhe immer, VANOS nur mit Ausgang',all(ist[k]==(1,soll[k]) for k in soll),'' if all(ist[k]==(1,soll[k]) for k in soll) else str(ist))
print('GESAMT','ok' if ok else 'FEHLER')
