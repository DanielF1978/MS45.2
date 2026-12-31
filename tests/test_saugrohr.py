"""Saugrohrmodell (hw/saugrohr.c) gegen eine einfache Strecke: Behaelter mit Drosselklappe, Motor zieht nach dem ve-Kennfeld.
Ohne Fahrzeugdaten, nur Modell. Geprueft: eingeschwungen wie der HFM, bei Gasstoessen naeher am Motor, HFM-Ausfall."""
import ctypes as C, math, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D];
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-62s %s'%('ok' if cond else 'FEHL',name,text))
def psi(q):
    c=.528; r=min(1,max(q,c)); return math.sqrt(max(0,7*(r**(2/1.4)-r**(2.4/1.4))))
FL=lambda tps:0.4+20*(tps/85)**1.6                       # cm2
def fluss(A,p,pa=1013.): return A*1e-4*pa*100/math.sqrt(287*293)*psi(p/pa)*3600
V=9.0; KF=287*293/(V/1000)/3600/100
def ve(n,kpa): return 60+30*min(1,(kpa-20)/60)-10*abs(n-3500)/3500
def lauf(n,g0,g1,sm,aus=False,fehl=1.0):
    c=sim.config(); c.load_mode=2; c.ase_ms=0; c.air_ref_mg=500; c.etc_on=0; c.baro_on=0; c.sm_on=sm; c.sm_vol=int(V*100); c.sm_abgl=8; c.sm_isa=0; c.hfm_ncyl=c.ncyl
    c.ve=sim.mkmap(lambda r,l:0); c.ve.load[:]=[20,25,30,35,40,50,60,70,80,90,100,105]
    for i,k in enumerate(c.ve.load):
        for j,r in enumerate(c.ve.rpm): c.ve.v[i][j]=min(255,round(ve(r,k)*fehl))
    c.sm_area=sim.curve([(round(t/85*1000),round(FL(t)*100)) for t in (0,5,10,18,30,45,65,85)])
    for i in range(256): c.hfm_curve[i]=round(i/255*900*32)
    t=(D*1)(0); r=(D*1)(n); lauf.keep=(t,r,c); L.sim_reset(t,r,1,0,0,1); T.apply(c,g0/85*100,100,80,20); T.set_an(c,c.ch_hfm,100); L.sim_begin(C.byref(c))
    p=500.; hf=0; h=[]; dt=.0005
    for i in range(-2000,700):
        g=g0 if i<50 else min(g1,g0+(g1-g0)*(i-50)/30) if g1>g0 else max(g1,g0+(g1-g0)*(i-50)/30)
        for _ in range(4):
            mt=fluss(FL(g),p); mz=ve(n,p/10)/100*500*(p/1000)              # mg je Zylinder bei p hPa
            mc=mz*1e-6*n*30*c.ncyl; p=min(max(p+dt*KF*(mt-mc),60),1012.9); hf+=(mt-hf)*dt/.008
        T.set_an(c,c.ch_tps,c.tps_adc0+(c.tps_adc100-c.tps_adc0)*g/85); T.set_an(c,c.ch_hfm,0 if aus and i>-500 else hf/900*1020)
        L.sim_go(2.0)
        if i>=0: h.append((float(L.sim_sm(4))/mz-1)*100)
    w=max(1,60000//n); e=[sum(h[i:i+w])/w for i in range(len(h)-w)]
    return e[0],max(e,key=abs),e[-1]
for n,a,b in ((1500,5,60),(2500,40,8),(4500,12,80)):
    o=lauf(n,a,b,1); m=lauf(n,a,b,2)
    check('%d/min, Klappe %d auf %d Grad: Modell unter 10 %%'%(n,a,b),abs(m[1])<10 and abs(m[1])<abs(o[1])/3,'nur HFM %+.0f %%, Modell %+.1f %%'%(o[1],m[1]))
    check('  eingeschwungen vorher und nachher unter 3 %',abs(m[0])<3 and abs(m[2])<3,'%+.1f %+.1f'%(m[0],m[2]))
m=lauf(2500,8,40,2,fehl=1.1); check('Kennfeld 10 % zu gross: Dauerzustand wird vom HFM berichtigt',abs(m[0])<3,'%+.1f, Stoss %+.1f'%(m[0],m[1]))
m=lauf(2500,8,40,2,aus=True); check('HFM faellt aus: Modell traegt allein, unter 15 %',abs(m[1])<15,'%+.1f'%m[1])
# Zweites Kennfeld: der Motor hat in Ruhelage 25 % weniger Fuellung, HFM ausgefallen, damit der Abgleich nichts verdeckt
def fuell_nw(ein,pos,ruhe=1):
    c=sim.config(); c.load_mode=2; c.ase_ms=0; c.air_ref_mg=500; c.etc_on=0; c.baro_on=0; c.sm_on=2; c.sm_ruhe=ruhe
    c.ve=sim.mkmap(lambda r,l:80); c.ve_ruhe=sim.mkmap(lambda r,l:60); c.vvt_map_in=sim.mkmap(lambda r,l:20); c.vvt_map_ex=sim.mkmap(lambda r,l:10)
    t=(D*1)(0); r=(D*1)(3000); fuell_nw.keep=(t,r,c); L.sim_reset(t,r,1,0,0,1); T.apply(c,60,100,80,20); T.set_an(c,c.ch_hfm,0); L.sim_begin(C.byref(c))
    for _ in range(1500): L.sim_nw(0,ein); L.sim_nw(1,pos); L.sim_go(2.0)
    return L.sim_sm(4)/L.sim_sm(0)                                                   # Luftmasse je Druck
z=fuell_nw(200,100,0)
for n,a,s in (('am Soll',(200,100),80),('halb verstellt',(100,50),70),('Ruhelage',(0,0),60),('kein Signal',(-1,-1),60),('nur eine Welle, halber Weg',(150,0),70)):
    v=fuell_nw(*a)/z*80; check('Fuellung Nockenwellen %s: %d %%'%(n,s),abs(v-s)<1,'%.1f'%v)
check('Zweites Kennfeld aus: Lage ohne Einfluss',abs(fuell_nw(0,0,0)/z-1)<.01)
# Luft ueber den Leerlaufsteller bei geschlossener Klappe (bis Version 24 zaehlte sie zehnfach)
for n in (1500,3000):
    c=sim.config(); c.load_mode=2; c.ase_ms=0; c.air_ref_mg=500; c.etc_on=0; c.baro_on=0; c.sm_on=2; c.sm_isa=90; c.hfm_ncyl=c.ncyl; c.dfco_rpm=9000
    c.idle_out=sim.OUT['ISA_A']; c.idle_mode=0; c.idle_duty=sim.curve([(0,30)]); c.ve=sim.mkmap(lambda r,l:75); c.sm_area=sim.curve([(round(t/85*1000),round(FL(t)*100)) for t in (0,5,10,18,30,45,65,85)])
    for i in range(256): c.hfm_curve[i]=round(i/255*900*32)
    t=(D*1)(0); r=(D*1)(n); L.sim_reset(t,r,1,0,0,1); T.apply(c,0,100,80,20); L.sim_begin(C.byref(c)); p=500.; hf=0
    for i in range(1500):
        for _ in range(8):
            mt=fluss(.4+.9*.3,p); mz=.75*500*p/1000; mc=mz*1e-6*n*30*c.ncyl; p=min(max(p+.0005*KF*(mt-mc),60),1012.9); hf+=(mt-hf)*.0005/.008
        T.set_an(c,c.ch_hfm,hf/900*1020); L.sim_go(4.0)
    check('Leerlaufsteller bei %d/min: Luft unter 5 %% genau'%n,abs(L.sim_sm(4)/mz-1)<.05,'wahr %.0f mg, Modell %d mg, Faktor %.2f'%(mz,L.sim_sm(4),L.sim_sm(2)/2**18))
print('GESAMT','ok' if ok else 'FEHLER')
