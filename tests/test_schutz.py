"""Motorschutz und Fehlerspeicher. Nur Modell; Drehzahl, Sonden und Geber vorgegeben."""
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


def rx(i,daten): L.sim_can_rx(0,i,0,8,bytes(daten)+bytes(8-len(daten)),2.0)
def le(*w): return b''.join(int(x).to_bytes(2,'little',signed=True) for x in w)
def can(c,sigs):
    """sigs: (CAN-Kennung, [(Byte, Format, Groesse), ...])"""
    c.can_on[0]=1; n=0
    for f,(i,liste) in enumerate(sigs):
        candef.set_frame(c,f,'rx',i,ms=500)
        for pos,fmt,name in liste: candef.set_sig(c,n,f,pos,fmt,name); n+=1
def lauf(ms,*botschaften):
    """laufen lassen und dabei die Botschaften alle 100 ms wiederholen"""
    for _ in range(ms//100):
        for i,d in botschaften: rx(i,d)
        L.sim_go(100)
VSS=(0x1F0,[(0,'u16le','vss')]); EGT=(0x200,[(0,'u16le','egt')]); ETH=(0x201,[(0,'u8','eth')]); GEAR=(0x202,[(0,'u8','gear')])
RAD=(0x1F3,[(0,'u16le','wfl'),(2,'u16le','wfr'),(4,'u16le','wrl'),(6,'u16le','wrr')])

# Ausgaenge der Endstufe aus den letzten Telegrammen lesen
def spi():
    a=(C.c_uint8*4*8).in_dll(L,'sim_atic'); o=0
    for f in a:
        for byte,basis in ((0,16),(1,0)):
            h=f[byte]&0xF0
            if h in (0x20,0x30,0x40,0x50): o|=(f[byte]&15)<<(basis+4*((h>>4)-2))
    return o

lam=L.sim_lam
CJD=(C.c_uint8*2).in_dll(L,'sim_cj_diag'); CJX=(C.c_uint8*2).in_dll(L,'sim_cj_dead')
def ri_counts(ohm): return min(range(61,1020),key=lambda c:abs(10000*(4*c-241)/(63426-(4*c-241))-ohm))
def an(ch,v): T.set_an(cfg,ch,v)
L.sim_ee_reset(0xFF)
def pulse(ms=300): return zaehle(ms)[1]

# Ansaugluft-Zuendkorrektur
def iat(c): c.iat_adv=sim.curve([(30,0),(60,-60),(90,-120)])
cfg,e=fest(3000,mod=iat); a0=e.live()['adv_01']; T.apply(cfg,80,90,80,60); L.sim_go(500); a1=e.live()['adv_01']
check('Ansaugluft 60 Grad: 6 Grad weniger Zuendung',abs((a0-a1)-60)<=3,'%.1f -> %.1f'%(a0/10,a1/10))

# Magerabschaltung
def mager(c): c.lean_on=1; c.lam_on=1; c.lam_pre_s=5
def sonde(mod=mager,kpa=90):
    global cfg
    for i in range(2): CJD[i]=0xFF; CJX[i]=0
    cfg,e=fest(3000,mod=lambda c:(mod(c),),mapk=kpa,warte=1)
    an(cfg.ch_lam[0],307); an(cfg.ch_ri[0],1000); L.sim_go(5600); an(cfg.ch_ri[0],ri_counts(80)); an(cfg.ch_lam[0],305); L.sim_go(1500)
    return cfg,e
cfg,e=sonde(); v=e.live()
check('Sonde bereit, Lambda 1: keine Abschaltung',v['schutz']==0 and pulse()>0,'Lambda %d'%v['lambda1_pm'])
an(cfg.ch_lam[0],420); L.sim_go(300); v=e.live(); a=v['schutz']; L.sim_go(600); v=e.live()
check('Mager unter Last: erst nach 0,5 s, dann Kraftstoff aus',a==0 and v['schutz']==1 and pulse()==0,'Lambda %d'%v['lambda1_pm'])
an(cfg.ch_lam[0],305); L.sim_go(500)
check('  bleibt aus, auch wenn die Sonde wieder passt',e.live()['schutz']==1 and pulse()==0)
T.apply(cfg,0,90,80,20); an(cfg.ch_ri[0],ri_counts(80)); L.sim_go(100); T.apply(cfg,80,90,80,20); an(cfg.ch_ri[0],ri_counts(80)); L.sim_go(100)
check('  Gas weg hebt die Abschaltung auf',e.live()['schutz']==0 and pulse()>0)
cfg,e=sonde(kpa=50); an(cfg.ch_lam[0],420); L.sim_go(1500)
check('Mager in der Teillast: keine Abschaltung',e.live()['schutz']==0)

# Oeldruck und Oeltemperatur
KLAPPE=17
def oel(c): c.oilp_src=1; c.ch_oilp=49; c.oilt_src=1; c.ch_oilt=51; c.warn_out=KLAPPE; c.boost_out=sim.OUT['X4_3']
def warn(): return (spi()>>0x0E)&1
def geber(kpa=400,grad=90): an(49,kpa*1023/1000); an(51,T.adc_for(cfg.clt_ntc,grad))
def oelstart(mod=oel,rpm=3000):
    global cfg
    cfg,e=fest(rpm,mod=mod,warte=1); geber(); L.sim_go(4000); return cfg,e
def a2(c): oel(c); c.oilp_act=2
cfg,e=oelstart(a2); v=e.live(); check('Oeldruck 400 kPa: alles gut',v['schutz']==0 and not warn() and pulse()>0)
geber(kpa=100); L.sim_go(300); a=e.live()['schutz']; L.sim_go(400); v=e.live()
check('100 kPa bei 3000/min: nach 0,5 s Kraftstoff aus, Lampe an',a==0 and v['schutz']==2 and pulse()==0 and warn())
geber(); L.sim_go(500); check('  bleibt bis Motorstillstand',e.live()['schutz']==2 and pulse()==0)
def a1_(c): oel(c); c.oilp_act=1; c.prot_rpm=2500
cfg,e=oelstart(a1_); geber(kpa=100); L.sim_go(700); check('Aktion Drehzahlgrenze: ueber 2500 kein Kraftstoff',e.live()['schutz']==2 and pulse()==0)
cfg,e=oelstart(); geber(kpa=100); L.sim_go(700); check('Aktion melden: Lampe, Motor laeuft',e.live()['schutz']==2 and warn() and pulse()>0)
cfg,e=oelstart(); geber(grad=150); L.sim_go(300); v=e.live(); check('Oel 150 Grad: Schutzbetrieb',v['schutz']==4 and warn(),'%d'%v['schutz'])
geber(grad=120); L.sim_go(300); check('  abgekuehlt: wieder frei',e.live()['schutz']==0 and not warn())
an(49,0); L.sim_go(800); v=e.live(); check('Druckgeber ab: nur Fehler, kein Eingriff',v['schutz']==0 and v['fehler_bits']&(1<<16) and pulse()>0)
def canoel(c): can(c,[(0x210,[(0,'u16le','oilp'),(2,'u16le','oilt')])]); c.oilp_src=2; c.oilt_src=2; c.oilp_act=2
cfg,e=fest(3000,mod=canoel,warte=1); lauf(3600,(0x210,le(400,90))); a=e.live()['schutz']; lauf(900,(0x210,le(50,90)))
check('Oeldruck vom CAN',a==0 and e.live()['schutz']==2 and pulse()==0)

# Hoehenwert (nur Alpha-N)
def hoehe(on):
    def m(c): c.load_mode=1; c.baro_on=on
    global cfg
    cfg,e=fest(0,mod=m,mapk=80,tps=40,warte=600)
    return cfg,e
def pw_bei(on):
    cfg,e=start([(0,0),(700,0),(1200,3000)],mod=lambda c:(setattr(c,'load_mode',1),setattr(c,'baro_on',on)),mapk=80,tps=40,warte=600)
    T.apply(cfg,40,80,80,20); L.sim_go(100); T.apply(cfg,40,45,80,20); L.sim_go(2000); return e.live()
a,b=pw_bei(0),pw_bei(1); q=(b['pw_us']-0)/a['pw_us']
check('Alpha-N, 80 kPa beim Start: weniger Kraftstoff',b['baro_kpa'] in (79,80) and 0.75<q<0.88,'%d kPa, %d -> %d us'%(b['baro_kpa'],a['pw_us'],b['pw_us']))

# Fehlerspeicher
L.sim_ee_reset(0xFF)
cfg,e=fest(3000); check('Leer: keine Fehler',e.fehler()==[])
an(cfg.ch_clt,0); L.sim_go(300); a=e.fehler(); L.sim_go(600); f=e.fehler()
check('Wasserfuehler ab: nach 0,5 s gespeichert',a==[] and f==[('Wasserfuehler',1,3000)],str(f))
cfg,e=fest(2000); check('Uebersteht Neustart',e.fehler()==[('Wasserfuehler',1,3000)],str(e.fehler()))
an(cfg.ch_clt,0); L.sim_go(900); an(cfg.ch_clt,T.adc_for(cfg.clt_ntc,80)); L.sim_go(100); an(cfg.ch_clt,0); L.sim_go(900)
check('Je Einschalten einmal gezaehlt',e.fehler()==[('Wasserfuehler',2,2000)],str(e.fehler()))
e.speichern(); L.sim_go(3000); check('Speichern der Kalibrierung geht daneben weiter',e.live()['speicher']==3,str(e.live()['speicher']))
an(cfg.ch_clt,T.adc_for(cfg.clt_ntc,80)); L.sim_go(100); e.fehler(True); L.sim_go(500); cfg,e=fest(2000); check('Loeschen bleibt nach Neustart',e.fehler()==[],str(e.fehler()))
ee=(C.c_uint8*4096).in_dll(L,'sim_ee')
L.sim_ee_reset(0x11); cfg,e=fest(2000); an(cfg.ch_clt,0); L.sim_go(900)
check('Fremde Daten im EEPROM: nicht angefasst',all(x==0x11 for x in ee) and e.fehler()==[('Wasserfuehler',1,2000)])
L.sim_ee_reset(0xFF)

# K-Line
cfg,e=fest(3000)
def nein(name,b):
    try: e.write(cal.field(name)[0],b); return False
    except RuntimeError: return True
e.write(cal.field('lean_on')[0],b'\x01'); e.write(cal.field('lean_delta')[0],b'\x0f')
check('Neue Werte schreibbar, Unsinn abgewiesen, Kanaele fest',nein('oilp_act',b'\x07') and nein('ch_oilp',b'\x01'))
def aus(c): pass
cfg,e=fest(3000,mod=aus); L.sim_go(1000); v=e.live(); check('Ab Werk kein Eingriff',v['schutz']==0 and pulse()>0)
print('GESAMT:','ok' if ok else 'FEHLER')
