"""Drehzahlbegrenzer mit Zuendschnitt, Launch Control, Flatshift, Pit Limiter. Nur Modell;
die Drehzahl ist vorgegeben (kein Motormodell), geprueft wird, welche Funken und Pulse ausfallen."""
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

# Drehzahlbegrenzer
for name,cut,soll_f,soll_i in (('Kraftstoff und Zuendung (Vorgabe)',3,0,0),('nur Kraftstoff',1,1,0),('nur Zuendung',2,0,1)):
    def m(c,cut=cut): c.rev_cut=cut
    cfg,e=fest(7000,mod=m); f,i=anteil(cfg,7000)
    check('Grenze 6800, hart, '+name,abs(f-soll_f)<0.05 and abs(i-soll_i)<0.05,'Funken %.2f, Pulse %.2f'%(f,i))
def weich(c): c.rev_cut=2; c.rev_window=400
for rpm,soll in ((6300,1.0),(6500,0.75),(6600,0.5),(6700,0.25),(6850,0.0)):
    cfg,e=fest(rpm,mod=weich); f,i=anteil(cfg,rpm,1500)
    check('Weich (Fenster 400), %d/min: Funkenanteil'%rpm,abs(f-soll)<0.07 and i>0.95,'%.2f (Soll %.2f), Pulse %.2f'%(f,soll,i))
cfg,e=fest(6600,mod=weich); t0=L.sim_time(); L.sim_go(3000); n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
je=[sum(1 for x in ev if x.us>t0 and x.mod==1 and x.ch==k and x.level==0) for k in range(4)]
check('Ausfaelle verteilen sich auf alle Ausgaenge',min(je)>0.35*330 and max(je)<0.65*330,str(je))
an=[];  zeit={}
for x in ev:
    if x.mod==1 and x.ch<4:
        if x.level: zeit[x.ch]=x.us
        elif x.ch in zeit: an.append((x.us-zeit.pop(x.ch))/1000)
check('Keine abgebrochene Ladung (jede Ladung in voller Laenge)',min(an)>2.0 and max(an)<3.5,'%.2f..%.2f ms'%(min(an),max(an)))
cfg,e=fest(6600,mod=weich); v=e.live()
check('Anzeige: Begrenzer, Anteil, Zaehler',v['lim']==1 and 40<=v['scut_pct']<=60 and v['cuts']>20,'lim %d, %d %%, %d'%(v['lim'],v['scut_pct'],v['cuts']))

# Launch Control
def lc(c): c.sw_lc.src=sim.SW_CLUTCH; c.lc_window=0; c.lc_enrich=10; c.lc_adv=0
cfg,e=fest(4500,mod=lambda c:None); press(); f,i=anteil(cfg,4500)
check('Ab Werk aus: Kupplung ohne Wirkung',f>0.95 and e.live()['lim']==0)
def anfahren(mod,vor=None,rpm=4500,tps=80):
    cfg,e=start([(0,1500),(1000,1500),(2500,rpm)],mod=mod,warte=700,tps=tps)
    if vor: vor()
    press(); L.sim_go(2000); return cfg,e
cfg,e=anfahren(lc); v=e.live(); f,i=anteil(cfg,4500)
check('Kupplung bei 1500, dann 4500: Zuendschnitt an lc_rpm',f<0.05 and i>0.95 and v['lim']==2 and v['sw']&1,'Funken %.2f, Pulse %.2f, lim %d'%(f,i,v['lim']))
cfg,e=anfahren(lc,rpm=3800); v=e.live()
check('Knapp darunter: Zuendwinkel zurueck auf lc_adv',v['adv_01']==0 and v['lim']==0,'%.1f Grad'%(v['adv_01']/10))
pw_an=v['pw_us']; press(False); L.sim_go(100); w=e.live()
check('Einkuppeln: Zuendwinkel und Menge wieder normal',w['adv_01']>100 and w['pw_us']<pw_an,'%.1f Grad, %d -> %d us'%(w['adv_01']/10,pw_an,w['pw_us']))
check('Anfettung 10 %',0.07<(pw_an-w['pw_us'])/(w['pw_us']-w['dead_us'] if 'dead_us' in w else w['pw_us']-900)<0.13,'%d / %d us'%(pw_an,w['pw_us']))
cfg,e=anfahren(lc,tps=30); f,i=anteil(cfg,4500)
check('Zu wenig Gas (30 %): kein Launch',f>0.95)
cfg,e=fest(4500,mod=lc); press(); f,i=anteil(cfg,4500)
check('Kupplung erst bei 4500 (Schaltvorgang): kein Launch',f>0.95)
def lcv(c): lc(c); mit_vss(c)
cfg,e=anfahren(lcv,vor=lambda:vss(40)); 
for _ in range(10): vss(40); L.sim_go(100)
f,i=anteil(cfg,4500,300)
check('Mit Geschwindigkeit 40 km/h: kein Launch',f>0.95,'%.2f'%f)
def lcz(c): lc(c); c.lc_max_ms=1000
cfg,e=anfahren(lcz); L.sim_go(800); f,i=anteil(cfg,4500)
check('Nach lc_max_ms am Begrenzer: beendet (Abgastemperatur)',f>0.95,'%.2f'%f)
press(False); press(); check('  und erst bei niedriger Drehzahl wieder scharf',e.live()['lim']==0)

# Flatshift
def fs(c): c.sw_fs.src=sim.SW_CLUTCH; c.fs_window=0; c.fs_max_ms=500
cfg,e=fest(5500,mod=fs); press(); v=e.live(); f,i=zaehle(150)[:2]
check('Flatshift: Grenze 5000, Funken aus, Pulse laufen',v['lim']==4 and f==0 and i>30 and v['adv_01']==0,'lim %d, Funken %d, Pulse %d'%(v['lim'],f,i))
L.sim_go(600); f,i=anteil(cfg,5500,300)
check('Nach fs_max_ms wieder normal (Kupplung noch getreten)',f>0.95 and e.live()['lim']==0)
press(False); press(); check('Neues Kuppeln: greift wieder',e.live()['lim']==4)
press(False); f,i=anteil(cfg,5500,300); check('Einkuppeln beendet sofort',f>0.95)
cfg,e=fest(5500,mod=fs,tps=30); press(); check('Ohne Gas kein Flatshift',e.live()['lim']==0)
cfg,e=fest(3000,mod=fs); press(); check('Unter fs_rpm_min kein Flatshift',e.live()['lim']==0)
def beide(c): lc(c); fs(c)
cfg,e=anfahren(beide); v=e.live()
check('Launch und Flatshift am selben Schalter: beim Anfahren Launch',v['lim']==2,'lim %d'%v['lim'])

# Pit Limiter und Schalterquellen
def pit(c,src=None): c.sw_pit.src=src if src is not None else sim.SW_CLUTCH; c.pit_window=0
cfg,e=fest(4000,mod=pit); f0,_=anteil(cfg,4000); press(); f,i=anteil(cfg,4000)
check('Pit 3500: aus ohne Schalter, an mit Schalter',f0>0.95 and f<0.05 and i>0.95,'%.2f -> %.2f'%(f0,f))
def pv(c): pit(c); c.pit_rpm=9000; c.pit_vss=60; mit_vss(c)
cfg,e=fest(4000,mod=pv); vss(50); press(); vss(50); L.sim_go(50); f1,_=anteil(cfg,4000,300)
vss(63); L.sim_go(50); f2,_=anteil(cfg,4000,300)
check('Pit nach Geschwindigkeit (60 km/h)',f1>0.95 and f2<0.05,'50 km/h: %.2f, 63 km/h: %.2f'%(f1,f2))
for name,src,setz in (('Bremslicht',sim.SW_BRAKE,lambda c:L.sim_mios_set(0x7E,0x8000)),
                      ('Bremslicht-Test',sim.SW_BRAKE_TEST,lambda c:L.sim_mios_set(0x66,0x8000)),
                      ('Analogeingang',sim.SW_AN1,lambda c:T.set_an(c,c.ch_sw[0],900))):
    def q(c,src=src): pit(c,src); c.ch_sw[0]=0x80+59
    cfg,e=fest(4000,mod=q); a=e.live()['lim']; setz(cfg); L.sim_go(60)
    check('Schalter '+name,a==0 and e.live()['lim']==8)
def pc(c): pit(c,sim.SW_CAN); c.sw_pit.arg=2; c.can_on[0]=1; candef.set_frame(c,0,'rx',0x1F0,ms=100); candef.set_sig(c,0,0,0,'u8','switch')
cfg,e=fest(4000,mod=pc); a=e.live()['lim']; L.sim_can_rx(0,0x1F0,0,1,bytes([4,0,0,0,0,0,0,0]),2.0); L.sim_go(60); b=e.live()['lim']; L.sim_go(300)
check('Schalter ueber CAN (Bit 2), faellt ohne Empfang ab',a==0 and b==8 and e.live()['lim']==0)
def pi(c): pit(c,sim.SW_CAN); c.sw_pit.inv=1
cfg,e=fest(4000,mod=pi); check('CAN invertiert ohne Empfang: nicht betaetigt',e.live()['lim']==0)
# K-Line
cfg,e=fest(5000); e.set_=None
off,t=cal.field('rev_limit'); e.write(off,(4500).to_bytes(2,'little')); L.sim_go(100); f,i=anteil(cfg,5000,300)
check('Grenze im Lauf verstellbar',f<0.05 and i<0.05)
def nein(off,b):
    try: e.write(off,b); return False
    except RuntimeError: return True
check('Unsinn wird abgewiesen',nein(cal.field('rev_cut')[0],b'\x00') and nein(cal.field('sw_lc')[0],b'\x0a'))
print('GESAMT:','ok' if ok else 'FEHLER')
