"""Nockenwellenverstellung: Messung, Lernen der Ruhelage, Regelung, Fehlerfaelle. Ventil und
Verstelleinheit sind ein angenommenes Modell (siehe model.c), nichts davon ist vermessen."""
import ctypes as C, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_cam.argtypes=[C.c_int,D,D]; L.sim_cam_add.argtypes=[C.c_int,D,D]; L.sim_vvt.argtypes=[C.c_int,C.c_int,D,D,D,D]
L.sim_vvt_shift.argtypes=[C.c_int,D]; L.sim_vvt_pos.restype=D; L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-58s %s'%('ok' if cond else 'FEHL',name,text))
REG={'VANOS0':0xF8,'VANOS1':0x70}
# Einlass: Flanke in Ruhelage bei 100 Grad, verstellt nach frueh. Auslass: 260 Grad, nach spaet.
NOCKE=(dict(ch=10,deg=100.0,dir=-1,range=40,out='VANOS0'),dict(ch=12,deg=260.0,dir=1,range=25,out='VANOS1'))
def mapk_(wert): return sim.mkmap(lambda r,l: wert)
def mios_duty(reg):
    b=L.sim_mios(0x306000+reg+2-0x306000); return 1.0 if b==0xFFFF else b/512.0
def start(soll=(20,15),rpm=((0,900),),learn=1,cam_on=0,hold=0.36,speed=120.0,clt=80,vbat=13.8,mod=None,signal=(1,1),ref=None,outs=(1,1),dirs=None):
    pts=list(rpm); t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts])
    L.sim_reset(t,r,len(pts),0.0,0.0,3)
    cfg=sim.config(36,1); cfg.ase_ms=0
    for i,n in enumerate(NOCKE):
        cfg.vvt_ch[i]=n['ch']; cfg.vvt_out[i]=sim.OUT[n['out']] if outs[i] else 0; cfg.vvt_dir[i]=(dirs or (-1,1))[i]
        cfg.vvt_rising[i]=1; cfg.vvt_range[i]=n['range']*10
        if ref: cfg.vvt_ref[i]=ref[i]
    cfg.vvt_learn=learn; cfg.vvt_map_in=mapk_(soll[0]); cfg.vvt_map_ex=mapk_(soll[1])
    cfg.cam_on=cam_on; cfg.cam_ch=10; cfg.cam_rising=1; cfg.cam_angle=1000; cfg.cam_win=450
    if mod: mod(cfg)
    T.apply(cfg,20,60,clt,20,vbat)
    L.sim_cam(0,0,0)
    for i,n in enumerate(NOCKE):
        if not signal[i]: continue
        L.sim_cam_add(n['ch'],n['deg'],180.0)
        L.sim_vvt(n['ch'],REG[n['out']],n['range'],n['dir'],hold,speed)
    start.keep=(t,r,cfg); L.sim_begin(C.byref(cfg)); return cfg
def w(i,what): return L.sim_vvt_state(i,what)      # 0 pos, 1 soll, 2 pm, 3 fehler, 4 bekannt, 5 ruhewinkel, 6 ausgang
def gehe(ms):
    'bis zum absoluten Zeitpunkt weiterrechnen (sim_go erwartet eine Dauer)'
    d=ms-L.sim_time()/1000
    if d>0: L.sim_go(d)
def pos(i): return L.sim_vvt_pos(NOCKE[i]['ch'])
def verlauf(von,bis,schritt=20):
    l=[[],[]]; t=von
    while t<bis:
        t+=schritt; gehe(t)
        for i in (0,1): l[i].append(pos(i))
    return l

# Lernen und Regeln
start()
gehe(1800); check('vor dem Lernen stromlos',w(0,2)==0 and w(1,2)==0 and not w(0,4) and pos(0)==0)
gehe(4500); check('Ruhelage gelernt (Einlass 100 / Auslass 260 Grad)',w(0,4) and w(1,4) and abs(w(0,5)-1000)<=12 and abs(w(1,5)-2600)<=12,'%.1f / %.1f Grad'%(w(0,5)/10,w(1,5)/10))
gehe(7000); l=verlauf(7000,9000)
for i,s,n in ((0,20,'Einlass'),(1,15,'Auslass')):
    check(n+': Soll %d Grad erreicht (wahre Lage)'%s,abs(sum(l[i])/len(l[i])-s)<1.5 and max(l[i])-min(l[i])<3,'%.1f..%.1f Grad, gemessen %.1f'%(min(l[i]),max(l[i]),w(i,0)/10))
check('keine Fehler',not w(0,3) and not w(1,3))
# Haltetastgrad, Ventilstreuung, Spannung, Drehzahl
for name,kw in (('Haltetastgrad 28 % statt Kennlinie',dict(hold=0.28)),('Haltetastgrad 46 %',dict(hold=0.46)),('Bordnetz 11 V',dict(vbat=11.0)),
                ('Bordnetz 14,5 V',dict(vbat=14.5)),('langsame Verstellung 40 Grad/s',dict(speed=40.0)),('schnelle Verstellung 200 Grad/s',dict(speed=200.0)),
                ('3000/min',dict(rpm=((0,900),(5000,900),(6000,3000)))),('6000/min',dict(rpm=((0,900),(5000,900),(7000,6000))))):
    start(**kw); gehe(12000); l=verlauf(12000,14000)
    mi=[sum(x)/len(x) for x in l]; sw=[max(x)-min(x) for x in l]
    check(name,abs(mi[0]-20)<2 and abs(mi[1]-15)<2 and max(sw)<5 and not w(0,3) and not w(1,3),'%.1f/%.1f Grad, Schwankung %.1f/%.1f'%(mi[0],mi[1],sw[0],sw[1]))
# Sprungantwort und Ueberschwingen
start(soll=(0,0)); gehe(5000)
def setze(a,b): 
    k=start.keep[2]; k.vvt_map_in=mapk_(a); k.vvt_map_ex=mapk_(b)
setze(30,20); l=verlauf(5000,9000)
t90=next((j*20 for j,x in enumerate(l[0]) if x>=27),None)
check('Sprung 0 -> 30 Grad: in 1,5 s bei 90 %',t90 is not None and t90<1500,'%s ms'%t90)
check('Ueberschwingen unter 6 Grad',max(l[0])<36 and max(l[1])<25.5,'max %.1f / %.1f'%(max(l[0]),max(l[1])))
setze(0,0); l=verlauf(9000,11000)
check('zurueck auf 0: stromlos, Anschlag',pos(0)<0.5 and pos(1)<0.5 and w(0,2)==0 and w(1,2)==0)
setze(60,60); l=verlauf(11000,15000)
check('Soll ueber dem Bereich wird begrenzt (40 / 25)',w(0,1)==400 and w(1,1)==250 and abs(pos(0)-40)<1.5 and abs(pos(1)-25)<1.5 and not w(0,3))
# Freigabebedingungen
start(clt=10); gehe(8000); check('kalter Motor: stromlos',w(0,2)==0 and w(1,2)==0 and pos(0)==0)
start(rpm=((0,600),)); gehe(8000); check('unter vvt_rpm_min: stromlos',w(0,2)==0 and pos(0)==0)
start(soll=(20,15),outs=(0,0)); gehe(8000)
check('ohne Ausgang: nur messen',w(0,4) and w(0,2)==0 and pos(0)==0 and abs(w(0,0))<8)
# Fehlerfaelle
start(); gehe(8000); L.sim_cam(0,0,0); gehe(9500)
check('Signal weg: stromlos, Fehler',w(0,2)==0 and w(1,2)==0 and w(0,3)&1,'Fehler %d/%d'%(w(0,3),w(1,3)))
start(); gehe(8000); L.sim_vvt_jam(10,1); setze(35,15); gehe(15000)
check('Einlass haengt: Abschaltung nach 5 s',w(0,3)&4 and w(0,2)==0,'Fehler %d'%w(0,3))
check('Auslass laeuft weiter',not w(1,3) and abs(pos(1)-15)<2)
start(dirs=(1,1)); gehe(10000)
check('Richtung falsch eingestellt: Abschaltung',w(0,3)&2 and w(0,2)==0 and w(1,3)==0,'Fehler %d, Lage %.1f'%(w(0,3),pos(0)))
start(learn=1,ref=(1000,3000)); gehe(8000)
check('gelernte Ruhelage passt nicht zur Vorgabe: aus',not w(0,3) and w(1,3)&2 and w(1,2)==0)
start(learn=0,ref=(1000,2600)); gehe(8000)
check('feste Ruhewinkel statt Lernen',abs(pos(0)-20)<1.5 and abs(pos(1)-15)<1.5)
# Ausgaenge
def doppel(c): c.vvt_out[1]=c.vvt_out[0]
start(mod=doppel); gehe(3000); check('doppelt belegter Ausgang wird abgelehnt',L.sim_io(4)&0x20 and not w(1,6))
def kanal(c): c.vvt_ch[1]=10
start(mod=kanal); gehe(3000); check('zwei Wellen auf einem Kanal wird abgelehnt',L.sim_io(4)&0x20)
# Phasengeber auf der verstellten Einlasswelle: sequentiell bleibt bei voller Verstellung
start(soll=(40,25),cam_on=1); gehe(12000)
check('sequentiell bleibt bei 40 Grad Verstellung',L.sim_seq(0) and abs(pos(0)-40)<2,'Flanke bei %.1f Grad'%(L.sim_seq(1)/10))
check('Motor laeuft ohne Sync-Verlust',L.sim_sync_losses()==0)
print('GESAMT:', 'ok' if ok else 'FEHLER')
