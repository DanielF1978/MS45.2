"""Rev-Match (hw/revmatch.c): Abnahmetests aus dem Uebergabedokument am Kern, danach das Zusammenspiel in der ganzen Firmware
und Schaltvorgaenge mit einem Fahrzeug- und Motormodell. Alles nur Modell, nichts am Fahrzeug."""
import math, random, sys
from serie_t import *
import momente
u8,u16,i16,i32=C.c_uint8,C.c_uint16,C.c_int16,C.c_int32
class In(C.Structure): _fields_=[('n',u16),('v',u16),('acc',i16)]+[(k,u8) for k in 'pedal clutch brake warm enable inhibit busy'.split()]
class Out(C.Structure): _fields_=[('active',u8),('release',u8),('torque_add',u8),('target',u16)]
class Cal(C.Structure): _fields_=[(k,u8) for k in 'trig shift_en pedal_released pedal_tap'.split()]+[(k,u16) for k in 't_tap t_clutch t_max t_brake_dly t_fail t_tail t_lead t_delay v_min v_max n_min n_max band over n_fail'.split()]+[('tq_rise',u8),('tq_hold',u8),('tol',u8),('acc_max',i16),('ratio',u16*6)]
class St(C.Structure): _fields_=[(k,u8) for k in 'state block cs_old gear cand stable age armed done tap trig count'.split()]+[(k,u16) for k in 'n_old n_start t_clutch t_act t_tap'.split()]+[('v',i32),('acc',i16),('rate',i16)]
CAL=dict(trig=3,shift_en=30,pedal_released=8,pedal_tap=26,t_tap=40,t_clutch=200,t_max=150,t_brake_dly=10,t_fail=40,t_tail=20,t_lead=25,t_delay=2,v_min=30,v_max=250,n_min=800,n_max=5984,band=192,over=160,n_fail=120,tq_rise=40,tq_hold=5,tol=8,acc_max=64)
RATIO=(1110,640,430,320,260,220)
OK,OFF,INHIBIT,CLUTCH,TIME,COND,BUSY,GEAR,TARGET,TRIG,NORISE,DONE,EGAS,TEMPO,MODELL,AUTOMATIK=range(16)
class Kern:
    def __init__(k,**kw):
        k.c=Cal(**dict(CAL,**kw)); k.c.ratio[:]=RATIO; k.s=St(); L.rm_pruef_init(C.byref(k.s),3200); k.i=In(n=3200,v=12800,warm=1,enable=1)
    def __call__(k,m=1,**kw):
        for a,b in kw.items(): setattr(k.i,a,b)
        for _ in range(m): o=Out(); L.rm_pruef(C.byref(k.s),C.byref(k.c),C.byref(k.i),C.byref(o))
        return o
def an(**kw):                                   # bis zum Gasstoss wie Test A
    k=Kern(**kw); k(60); k(10,n=3150,clutch=1,brake=1); return k
# ---- Test A und B
k=Kern(); k(60); g=k.s.gear; o9=k(9,n=3150,clutch=1,brake=1); o10=k(1)
check('Test A: Gang 4, Schritt 9 noch nichts, ab Schritt 10 Gasstoss',g==4 and not o9.active and (o10.active,o10.torque_add,o10.target)==(1,40,4300),'Gang %d, %d Nm, Ziel %d'%(g,o10.torque_add,o10.target))
o49=k(39); o50=k(1); check('  Drehzahl steigt nicht: Abbruch in Schritt 50, Nachlauf',o49.active and not o50.active and o50.release and k.s.state==2 and k.s.block==NORISE)
k=Kern(); k(60); v=12800; z={}
for i in range(1,50): v-=45; o=k(1,n=3150,clutch=1,brake=1,v=v,acc=-45); z[i]=o.target
check('Test B: Ziel laeuft mit der Bremsung mit',[z[i] for i in (10,20,30,49)]==[4119,3968,3816,3529],str([z[i] for i in (10,20,30,49)]))
# ---- Ende
for name,kw in (('Einkuppeln',dict(clutch=0)),('Pedal ueber 10,2 %',dict(pedal=27)),('Sperre',dict(inhibit=1)),('unter 30 km/h',dict(v=29*128)),('Funktion aus',dict(enable=0))):
    k=an(); k(5,n=3200); a=k(1).active; o=k(1,**kw); check('Ende im selben Schritt: '+name,a and not o.active and not o.torque_add)
k=an(t_fail=0); m=0
while k(1).active: m+=1
check('Gasstoss endet nach 1,5 s',m==149,'%d Schritte'%m); r=sum(k(1).release for _ in range(40)); check('  Freigabe laeuft 200 ms nach',r==19,'%d + 1'%r)
k=an(t_max=20); k(100); a=k.s.count; k(100); k(30,pedal=0); k(3,pedal=40); k(5,pedal=0); check('Kein zweites Mal ohne neuen Kupplungstritt',a==1 and k.s.count==1 and k.s.block==DONE)
k(60,clutch=0,brake=0,n=3200); k(12,clutch=1,brake=1,n=3150); check('  nach neuem Kupplungstritt wieder',k.s.count==2)
# ---- Pedaltipp, Gangauswahl
def tipp(k,m): k(5,clutch=1,brake=0,n=3150); k(m,pedal=60); return k(1,pedal=0)
k=Kern(); k(60); o=tipp(k,20); check('Pedaltipp loest aus',o.active and k.s.trig==2)
k=Kern(); k(60); o=tipp(k,60); check('  zu langes Gasgeben nicht',not o.active and k.s.block==TRIG)
k=Kern(trig=1); k(60); o=tipp(k,20); check('  Pedaltipp abgeschaltet',not o.active)
k=Kern(shift_en=31); k(60,n=3200,v=50*128); g=k.s.gear; o=k(30,clutch=1,brake=1,n=3150); check('Von 2 nach 1 nie mit der Bremse',g==2 and not o.active)
k=Kern(); k(60,n=3200,v=int(3200/22*128)); g=k.s.gear; o=k(12,clutch=1,brake=1,n=3150); check('Gang 6 nach 5',g==6 and o.active and abs(o.target-3782)<8,'Ziel %d'%o.target)
k=Kern(); k(60,n=2000); o=k(30,clutch=1,brake=1); check('Kein passender Gang: nichts',k.s.gear==0 and k.s.block==GEAR and not o.active)
k=Kern(); k(60); k(9,clutch=1,brake=1); v=12800; o=k(3,v=5000,acc=-3000); check('Blockierendes Rad: Ziel springt nicht',o.target>4000,'%d'%o.target)
# ---- Zufallsfahrten: nie Moment ohne getretene Kupplung, nie ueber n_max + 500, nie laenger als t_max
random.seed(5); k=Kern(shift_en=31); schlecht=[]; stoesse=0; lang=0; n,v=3200.,100.
for i in range(200000):
    if random.random()<(.01 if k.i.clutch else .003): k.i.clutch^=1
    if random.random()<.02: k.i.brake^=1
    if random.random()<.03: k.i.pedal=random.choice((0,0,0,5,20,60,255))
    k.i.inhibit=random.random()<.002; k.i.busy=random.random()<.01
    v=min(200,max(25,v+random.uniform(-.6,.6))); k.i.v=int(v*128); k.i.acc=random.randrange(-90,90)
    if not k.i.clutch: g=RATIO[i//4000%6]; n=v*g/10
    else: n+=random.uniform(-20,30)
    k.i.n=int(min(7500,max(0,n))); a=k.s.state; o=k(1); stoesse+=a==0 and k.s.state==1; lang=lang+1 if o.active else 0
    if o.active and (not k.i.clutch or k.i.inhibit or k.i.n>6484 or k.i.pedal>26 or lang>150 or o.target>5984 or o.torque_add>40): schlecht.append(i)
check('200000 Zufallsschritte: jede Sperre haelt',not schlecht and stoesse>100,'%d Gasstoesse, %d Verstoesse'%(stoesse,len(schlecht)))

# ==== Ganze Firmware
RM={n:i for i,n in enumerate('state block gear ziel dnm dk v acc kup bre frei tqi tql blip dfco ll count mon trig integ limit p tqpct size'.split())}
def rm(n): return L.sim_rm(RM[n])
L.sim_rm.restype=C.c_int
def glob(n,x,t=C.c_int): t.in_dll(L,n).value=x
def psi(q):
    r=min(1,max(q,.528)); return math.sqrt(max(0,7*(r**(2/1.4)-r**(2.4/1.4))))
def fluss(A,p): return A*1e-4*101300/math.sqrt(287*293)*psi(p/1013)*3600        # kg/h, cm2, hPa
def interp(k,x):
    a,b=list(k.x),list(k.y)
    for i in range(1,8):
        if x<=a[i]: return b[i-1]+(b[i]-b[i-1])*(max(x,a[0])-a[i-1])/max(1,a[i]-a[i-1])
    return b[7]
class Wagen:
    """Handschalter mit 1500 kg. Eingekuppelt folgt die Drehzahl dem Rad, sonst dem Motormoment (0,2 kg m2). Der Motor atmet ueber
    ein Saugrohr, der HFM misst mit 8 ms Verzug. Kraftstoff und Zuendung wie von der Firmware ausgegeben."""
    J=.2
    def __init__(w,mod=None,gang=4,kmh=100,cfg=None,ratio=RATIO,verlust=1.0,puls=True):
        w.r=ratio; w.gang=gang; w.kmh=float(kmh); w.kup=0; w.br=0; w.verz=0.; w.puls=puls; w.verlust=verlust; w.t=0; w.pedal=0
        if cfg is None:
            c=sim.config(60,2); sim.zylinder(c,(1,5,3,6,2,4)); c.ase_ms=0; c.air_ref_mg=600; c.hfm_ncyl=6; c.idle_mode=1; c.sm_isa=90
            c.idle_duty=curve([(0,20)]); c.sm_area=curve([(0,18),(50,60),(100,140),(180,330),(300,800),(450,1700),(650,3000),(850,4200)])
            c.ve=sim.mkmap(lambda r,l:75); c.dfco_rpm=1200; c.dfco_tps=2; c.schub_ms10=5; c.rev_limit=6500; c.tq_max_nm=300
            c.wue_kf=mkkf(lambda l,t:50,c.wue_kf.load)
            for i in range(256): c.hfm_curve[i]=round(i/255*900*32)
        else: c=cfg
        c.load_mode=2; c.sm_on=2; c.tq_on=2; c.etc_on=1; c.baro_on=0; c.mon_on=1; c.rm_on=1; c.fq_use,c.fq_ch,c.fq_ppkm=2,22,24992; c.gear_rpm[:]=ratio; c.gear_tol=8; c.gra_on=0
        c.sm_ruhe=0
        if mod: mod(c)
        w.c=c; N=6000; w.T=(D*N)(*[10.*i for i in range(N)]); n=w.kmh*ratio[gang-1]/10; w.N=(D*N)(*[n]*N); w.n=n; w.p=400.; w.hf=0.; w.k=0
        L.sim_reset(w.T,w.N,N,0.0,0,1); L.sim_mios_set(0x100,0x8020); L.sim_mios_set(0x7E,0); L.sim_mios_set(0x66,0)
        T.apply(c,0,50,85,20); T.set_an(c,c.ch_hfm,100); pedal(c,0); w._vss(); L.sim_begin(C.byref(c)); w.spur=[]
    def _vss(w): glob('sim_vss_hz',w.kmh*24992/3600 if w.puls else 0.,D)
    def schritt(w):
        """10 ms"""
        c=w.c; A=interp(c.sm_area,L.sim_th_pos()*10)/100+c.sm_isa/100*L.sim_io(7)/1000
        for _ in range(20):
            dt=.0005; mt=fluss(A,w.p); ve=float(sim.C and w.ve(w.n,w.p/10)); mz=ve/100*c.air_ref_mg*(w.p/1000); mc=mz*1e-6*w.n*30*6
            w.p=min(max(w.p+dt*287*293/.009/3600/100*(mt-mc),80),1012.9); w.hf+=(mt-w.hf)*dt/.008
        T.set_an(c,c.ch_hfm,min(1015,w.hfm(w.hf)))
        zuend=L.sim_knk(5,0)>0 and not rm('dfco') and not rm('limit')
        # wahres Moment: gleiche Kennfelder wie das Modell der Firmware, aber mit der wahren Luft
        back=max(0,w.kf(c.tq_mbt,w.n,mz*100/c.air_ref_mg)*2.5-160-s('adv')); eff=interp(c.tq_eff,back)/100
        ind=mz*6*w.kf(c.tq_eta,w.n,mz*100/c.air_ref_mg)/2137*eff if zuend else 0
        w.ind,w.los=ind,w.verlust*(w.kf(c.tq_loss,w.n,mz*100/c.air_ref_mg)/2+interp(c.tq_loss_t,85))
        w.kmh=max(0,w.kmh+w.verz*.01*3.6)
        if w.kup: w.n=max(700,w.n+(ind-w.los)/w.J*.01*30/math.pi)
        else: w.n=w.kmh*w.r[w.gang-1]/10
        w.k+=1
        for i in range(w.k+1,w.k+3): w.N[i]=w.n
        w._vss(); go(10.0); w.spur.append((w.k,w.n,w.kmh,rm('state'),rm('ziel'),rm('dk'),rm('dnm'),ind,L.sim_th_pos()))
    def kf(w,m,n,l): return L.map_get(C.byref(m),int(n),int(max(0,l)))
    def ve(w,n,kpa): return L.map_get16(C.byref(w.c.ve),int(n),int(kpa))/16
    def hfm(w,kgh):
        h=w.c.hfm_curve; x=kgh*32
        for i in range(1,256):
            if h[i]>=x and h[i]>h[i-1]: return (i-1+(x-h[i-1])/(h[i]-h[i-1]))*4
        return 1015
    def lauf(w,ms,**kw):
        for a,b in kw.items():
            setattr(w,a,b)
            if a=='kup': kuppl(b)
            if a=='br': bremse(b); bremstest(b)
            if a=='pedal': pedal(w.c,b)
        for _ in range(ms//10): w.schritt()
        return w
    def soll(w): return w.kmh*w.r[w.gang-2]/10
def E(): return L.sim_etc(0)
w=Wagen(verlust=1.0); w.lauf(4000)
check('Geschwindigkeit aus Wegimpulsen alle 10 ms, Gang erkannt',abs(rm('v')/128-100)<.3 and rm('gear')==4 and s('vss')==100 and not E(),'%.2f km/h, Gang %d, E-Gas-Fehler %d'%(rm('v')/128,rm('gear'),E()))
check('  Schub: Einspritzung aus, Grund "Kupplung nicht getreten"',rm('dfco') and rm('block')==CLUTCH)
w.lauf(100,verz=-6.,br=1); a=[]
for _ in range(20): w.lauf(10); a.append(rm('acc'))
a=sum(a)/20; check('  Bremsung mit 6 m/s2: Steigung stimmt',abs(a+6*3.6*1.28)<3,'%.1f je 10 ms'%a)
i0=len(w.spur); w.lauf(600,kup=1); sp=w.spur[i0:]; fehl=w.n-w.soll()
akt=[x for x in sp if x[3]==1]
check('Bremsen und kuppeln: Gasstoss, Schubabschaltung aufgehoben',akt and rm('count')==1 and rm('trig')==1 and max(x[7] for x in akt)>20 and not E(),'Klappe bis %.1f %%, %d Nm indiziert'%(max(x[5] for x in sp)/10,max(x[7] for x in sp)))
check('  nach 0,6 s am mitlaufenden Ziel',abs(fehl)<250,'Fehler %+.0f 1/min'%fehl)
w.lauf(20,kup=0,gang=3); w.lauf(30); check('Einkuppeln beendet den Gasstoss',rm('dk')==0 and rm('state')!=1); w.lauf(500); check('  danach wieder Schub, kein E-Gas-Fehler, neuer Gang',rm('dfco') and not E() and rm('gear')==3,'Gang %d'%rm('gear'))
# ---- Moment und Klappe
def halt(nm,add,kmh=100,gang=4,verlust=1.0,n=None):
    w=Wagen(lambda c:(setattr(c,'rm_nm',nm),setattr(c,'rm_halt',min(20,nm)),setattr(c,'rm_t_vor',0)),gang,kmh); w.lauf(3000); w.J=1e6; w.lauf(400,kup=1,br=1); return w
for nm in (20,40,60):
    w=halt(nm,0); x=w.ind-w.los; check('Verlangt %d Nm ueber Verlust: Motor gibt sie ab'%nm,abs(x-nm)<max(8,.25*nm),'%.0f Nm bei %d 1/min, Klappe %.1f %%'%(x,w.n,rm('dk')/10))
# ---- Sperren
def soll_nicht(name,grund,mod=None,vor=None,**kw):
    bus_aus(); w=Wagen(mod,**kw); w.lauf(3000)
    if vor: vor(w)
    w.lauf(250,kup=1,br=1); check(name,rm('count')==0 and rm('dk')==0 and not rm('blip') and (grund is None or rm('block')==grund),'Grund %d'%rm('block'))
    return w
soll_nicht('Aus: nichts',OFF,lambda c:setattr(c,'rm_on',0))
soll_nicht('E-Gas aus: gesperrt',EGAS,lambda c:setattr(c,'etc_on',0))
soll_nicht('Momentenmodell aus: gesperrt',MODELL,lambda c:setattr(c,'tq_on',1))
soll_nicht('Saugrohrmodell aus: gesperrt',MODELL,lambda c:setattr(c,'sm_on',0))
soll_nicht('Kein Impulseingang: gesperrt',TEMPO,lambda c:setattr(c,'fq_use',0))
soll_nicht('Impulse fehlen: kein Gang, nichts',None,puls=False)
soll_nicht('Automatik (Zwischengas vom Getriebe): gesperrt',AUTOMATIK,lambda c:setattr(c,'tq_up_on',1))
soll_nicht('Automatik (Waehlhebel fuer den Start): gesperrt',AUTOMATIK,lambda c:setattr(c,'st_kuppl',3))
soll_nicht('Nur mit Tempomat-Hauptschalter, der ist aus',OFF,lambda c:setattr(c,'rm_on',2))
soll_nicht('Motor kalt',COND,lambda c:setattr(c,'rm_clt',90))
bus_aus(); w=Wagen(); w.lauf(3000); bremse(1); w.lauf(250,kup=1); check('Nur ein Bremskontakt: wartet weiter',rm('count')==0 and rm('block')==TRIG)
pedal(w.c,0); w.lauf(50,pedal=30); w.lauf(100,pedal=0); check('  Pedaltipp loest dann aus',rm('count')==1 and rm('trig')==2)
w.lauf(30,pedal=20); check('Gasgeben beendet sofort',rm('dk')==0 and rm('state')!=1)
# Schalter prellt
bus_aus(); w=Wagen(); w.lauf(3000,br=1)
for i in range(30): kuppl(i&1); w.lauf(10)
check('Prellender Kupplungsschalter loest nicht aus',rm('count')==0)
# mitloggen
bus_aus(); w=Wagen(lambda c:(setattr(c,'rm_on',3),setattr(c,'etc_on',0),setattr(c,'tq_on',0),setattr(c,'sm_on',0),setattr(c,'mon_on',0))); w.lauf(3000); w.lauf(300,kup=1,br=1)
check('Nur mitloggen: Gang, Ziel und Zuschlag ohne E-Gas und Momentenmodell',rm('gear')==4 and abs(rm('ziel')-4300)<15 and rm('dnm')==40 and rm('state')==1,'Ziel %d'%rm('ziel'))
check('  aber kein Eingriff',rm('dk')==0 and rm('blip')==0 and rm('frei')==0 and rm('dfco'))
bus_aus(); w=Wagen(lambda c:(can(c),setattr(c,'rm_on',3),setattr(c,'fq_use',0)))
for _ in range(30): rx(0x1F0,100); w.lauf(100)
w.lauf(0,kup=1,br=1)
for _ in range(3): rx(0x1F0,100); w.lauf(100)
check('Nur mitloggen mit CAN-Tempo',rm('gear')==4 and abs(rm('ziel')-4300)<15,'Gang %d, Ziel %d'%(rm('gear'),rm('ziel')))
# Kupplung haengt
bus_aus(); w=Wagen(); w.lauf(3000); w.J=1e6; w.lauf(700,kup=1,br=1); m=sum(x[3]==1 for x in w.spur); check('Kupplung trennt nicht: Abbruch nach 400 ms',39<=m<=41 and rm('dk')==0 and rm('block') in (NORISE,DONE),'%d x 10 ms, Grund %d'%(m,rm('block')))
# Drehzahlgrenze
bus_aus(); w=Wagen(lambda c:(setattr(c,'rev_limit',4200)),4,100); w.lauf(3000); w.lauf(400,kup=1,br=1); check('Ziel bleibt 300 1/min unter der Drehzahlgrenze',rm('ziel')<=3900 and rm('count')==1,'Ziel %d'%rm('ziel'))
bus_aus(); w=Wagen(); w.lauf(3000); w.lauf(150,kup=1,br=1); a=rm('dk'); w.c.rev_limit=3000; w.lauf(50); check('Drehzahlgrenze hat Vorrang',a and rm('limit'))
# Momentenruecknahme der Fahrdynamikregelung
def dsc(c): can(c); c.tq_req=2; candef.set_sig(c,5,3,2,'u16le','tqred')
bus_aus(); w=Wagen(dsc); w.lauf(3000); w.lauf(150,kup=1,br=1); a=rm('dk')
for _ in range(5): rx(0x1F3,0,0); w.lauf(20)
check('Momentenruecknahme gewinnt',a and rm('dk')==0,'Grund %d'%rm('block'))
# Ueberwachung
bus_aus(); w=Wagen(lambda c:(setattr(c,'mon_tol',5),setattr(c,'mon_ds',1))); w.lauf(3000); w.lauf(900,kup=1,br=1); check('Ueberwachung mit engster Grenze (5 %, 0,1 s) laesst den Gasstoss zu',rm('count')==1 and not E(),'E-Gas-Fehler %d'%E())
bus_aus(); w=Wagen(lambda c:(setattr(c,'mon_tol',5),setattr(c,'mon_ds',1),setattr(c,'rm_nm',0),setattr(c,'rm_reserve',0),setattr(c,'rm_halt',20))); w.lauf(3000); w.lauf(300,kup=1,br=1)
check('  mehr als freigegeben verlangt: hoechstens abgebrochen, nie dauerhaft',rm('state')!=1 or rm('tqpct')<=6,'%d %%'%rm('tqpct'))
def zuviel(frei,ms):
    """dauerhaft zu viel Moment, waehrend die Freigabe auf einem Wert haengt"""
    def m(c): schalter(c); c.etc_on=1; c.idle_mode=0; c.idle_duty=curve([(0,0)]); c.etc_idle_pct=0; c.tq_on=1; c.tq_max_nm=300; c.mf_pedal=mkkf(lambda r,p:p); c.mon_on=1; c.mon_tol=15; c.mon_ds=3
    bus_aus(); cfg=start(((0,2500),),m,mapk=20); pedal(cfg,5); setze(cfg,mapk=20); go(500); setze(cfg,mapk=95)
    for _ in range(ms): L.sim_rm_frei(frei); go(1)
    return E()
a,b,c0,d=zuviel(0,500),zuviel(50,600),zuviel(250,1400),zuviel(250,2600)
check('Ueberwachung greift trotz Freigabe, wenn das Moment darueber liegt',a&16 and b&16,'%d %d'%(a,b))
check('  haengende Freigabe gilt hoechstens Gasstoss plus Nachlauf (1,7 s)',not c0 and d&16,'%d %d'%(c0,d))
# Leerlaufregler
bus_aus(); w=Wagen(lambda c:(setattr(c,'rm_nmin',50),setattr(c,'rm_vmin',10),setattr(c,'idle_target',curve([(0,1400)]))),4,45); w.lauf(3000); i0=rm('integ'); w.lauf(200,kup=1,br=1); a=(rm('state'),rm('ll'),rm('integ')-i0)
check('Leerlaufregler haelt still waehrend des Gasstosses',a[0]==1 and a[1]==0 and abs(a[2])<abs(20000),'Zustand %d, Regler %d, I-Anteil %+d'%a)
# ---- Schaltvorgaenge
print('Schaltvorgaenge bei 1 g, Kupplung 0,6 s:')
for g,v in ((5,150),(4,110),(3,75)):
    for vl in (.8,1.0,1.2):
        bus_aus(); w=Wagen(None,g,v,verlust=vl); w.lauf(3000); w.lauf(200,verz=-9.81,br=1); w.lauf(600,kup=1); z=w.soll(); e=w.n-z; zf=rm('ziel')-z; ein=max(x[1]-x[2]*w.r[g-2]/10 for x in w.spur[-60:])
        check('  %d nach %d, Verluste x %.1f'%(g,g-1,vl),not E() and rm('count')==1 and abs(zf)<60 and ein<450,'Ziel %+.0f, Motor %+.0f 1/min am Ende'%(zf,e))
ende()
