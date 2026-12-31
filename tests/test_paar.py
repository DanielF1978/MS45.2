"""8 und 12 Zylinder mit zwei Zylindern je Ausgang (zyl_paar): Winkel, Menge, Moment, Klopffenster, Absturz, Sperren,
Aussetzer. Ganze Firmware gegen das Modell, nicht an Hardware."""
import ctypes as C, random, serie_t as S, test_hw as T, sim, cal
from serie_t import check, L, D
L.sim_pin.argtypes=[C.c_int,C.c_int]
FOLGE={8:(1,5,4,8,6,3,7,2),12:(1,7,5,11,3,9,6,12,2,8,4,10)}
def verluste(): return C.c_uint32.in_dll(L,'sim_losses').value
def lauf(z,pts,dur,osc=0.,noise=0.,seed=1,inv=0,kill=0,mapk=60,mod=None):
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); L.sim_aussetzer(0,1,0.0); L.sim_reset(t,r,len(pts),osc,noise,seed); L.sim_cam(0,0,0)
    c=sim.zylinder(sim.config(60,2),FOLGE[z]); c.ase_ms=0; c.inj_invert=c.ign_invert=inv
    if mod: mod(c)
    T.apply(c,20,mapk)
    if kill: L.sim_kill(kill*1000)
    L.sim_run(C.byref(c),dur); n=C.c_int.in_dll(L,'nev').value; on={}; p={}
    for e in (T.Ev*n).in_dll(L,'ev'):
        if e.ch>5: continue
        q=(e.mod,e.ch)
        if e.level^inv: on[q]=e
        elif q in on: a=on.pop(q); p.setdefault(q,[]).append((a.us,e.us,a.angle,e.angle))
    return c,p
def kern(c,mg=400,rpm=3000):
    E=sim.L; e=sim.Eng(); E.ec_init(C.byref(e),C.byref(c)); s=sim.Sens(60,13800,80,20,30); s.maf_mg=mg; s.load_pct=mg*100//c.air_ref_mg
    e.edges=2; e.rev_ticks=60*2500*1000//rpm; e.per=e.rev_ticks//60; e.t_last=1000; e.run_ms=5000
    for i in range(40): E.ec_1ms(C.byref(e),C.byref(s),1000)
    return e
for z in (8,12):
    k=z//2; m='V%d '%z
    for name,pts,dur,kw,gr in (('Anlassen 220 +-30 %',[(0,220)],3000,dict(osc=.3),1.),('Leerlauf 900',[(0,900)],2000,{},.5),
                               ('900 -> 6500',[(0,900),(800,900),(3800,6500)],4000,dict(mapk=95),1.5),('Stoerimpulse 0,2 %',[(0,3000)],3000,dict(noise=.002),None)):
        c,p=lauf(z,pts,dur,**kw); err=[]; dbl=0; n=[]; ni=[]
        for i in range(k):
            pr=None; x=[a for a in p.get((1,i),[]) if a[1]>=500e3]; n.append(len(x)); ni.append(len([a for a in p.get((0,i),[]) if a[1]>=500e3]))
            for a in x:
                r=T.interp(pts,a[1]/1000); s=c.crank_adv/10 if r<c.crank_rpm else L.zw_get(C.byref(c.adv),int(r),kw.get('mapk',60))/10+L.curve_get(C.byref(c.adv_clt),20)/10
                err.append(abs((c.cyl_tdc[i]/10-a[3]+180)%360-180-s)); dbl+=pr is not None and a[3]-pr<270; pr=a[3]
        err.sort(); v=verluste(); ok=min(n)>0 and min(ni)>0 and max(n)-min(n)<=max(1,v) and max(ni)-min(ni)<=max(1,v) and not dbl and set(p)=={(a,b) for a in (0,1) for b in range(k)}
        check(m+name,ok and (err[-1]<=gr and not v if gr else err[len(err)//2]<.5 and v<=3),'Funken %d..%d Einspritzungen %d..%d, Fehler max %.2f Grad, Verluste %d'%(min(n),max(n),min(ni),max(ni),err[-1],v))
    for inv in (0,1):
        rng=random.Random(5); s=0; ld=0
        for i in range(60):
            c,p=lauf(z,[(0,3000)],400,inv=inv,kill=rng.uniform(50,300),mapk=95,seed=i)
            s+=any(L.sim_pin(a,b)^inv for a in (0,1) for b in range(6)); ld=max([ld]+[(b-a)/1000 for q,v in p.items() if q[0]==1 for a,b,_,_ in v])
        check(m+'Absturz, '+('invertiert' if inv else 'normal'),not s and ld<=6.05,'60 Faelle, Ladung max %.2f ms, haengend %d'%(ld,s))
    for lm in (0,1,2):                                  # gleicher Einzelzylinder wie ein Sechszylinder: gleiche Menge, gleiches Moment
        es=[]
        for folge in ((1,5,3,6,2,4),FOLGE[z]):
            c=sim.zylinder(sim.config(60,2),folge); c.load_mode=lm; c.tq_on=2; c.inj_flow=237; c.disp_ccm=500*len(folge); es.append(kern(c))
        a,b=es; check(m+'Grundmenge und Moment je Zylinder, Lastart %d'%lm,b.zyl==z and a.req_us==b.req_us and b.tqi_nm and abs(b.tqi_nm/z-a.tqi_nm/6)<.3,'%d/%d us, %.1f/%.1f Nm'%(a.req_us,b.req_us,a.tqi_nm/6,b.tqi_nm/z))
    for rpm in (3000,7000):
        def mod(c): sim.zylinder(c,FOLGE[z]); c.knk_on=1; c.knk_len=500; c.knk_min_rpm=1000
        S.start(((0,rpm),),mod,warte=800,tps=80,mapk=90); n=C.c_uint32.in_dll(L,'sim_knk_n'); a=n.value; S.go(1000); q=(n.value-a)/(rpm/60*k)
        check(m+'Klopffenster 50 Grad bei %d/min'%rpm,q>.98,'%.0f %% der Zuendungen'%(100*q))
    def aus(c): sim.zylinder(c,FOLGE[z]); c.teeth=60; c.missing=2; c.aus_on=1; c.aus_rate=20; c.aus_thr=S.k4((0,30),(2000,30),(4000,30),(8000,30))
    for maske,soll in ((0,0),(1,1)):
        S.start(((0,2500),),aus,warte=1,tps=60,mapk=80); L.sim_aussetzer(maske,1,0.12); S.go(13500); f=S.fehler()&set(range(20,27))
        check(m+('Aussetzer: gemeldet als Summe' if soll else 'runder Lauf: kein Aussetzer'),f==({S.DT['AUS']} if soll else set()) and not S.s('zaus'),str(sorted(f)))
    L.sim_aussetzer(0,1,0.0)
    for name,aend in (('Lage ab 360 Grad',lambda c:c.cyl_tdc.__setitem__(1,3600)),('Kanal doppelt',lambda c:c.ch_ign.__setitem__(1,0))):
        c,p=lauf(z,[(0,2000)],800,mod=aend); check(m+'Sperre: '+name,not p,'%d Ausgaenge schalten'%len(p))
c=sim.config(); a=bytes(c); L.kl_plausibel.argtypes=[C.c_void_p]; c.zyl_paar=2
check('zyl_paar 2 wird abgelehnt',L.kl_plausibel(C.create_string_buffer(a,len(a))) and not L.kl_plausibel(C.create_string_buffer(bytes(c),len(a))))
S.ende()
