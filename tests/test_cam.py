"""Nockengeber: Phasenerkennung, sequentieller Betrieb und Rueckfall. Der Geber ist angenommen
(eine Flanke je Arbeitsspiel im Fenster), die echte Geberradform ist nicht vermessen."""
import ctypes as C, test_hw as T, sim
L=T.L; D=C.c_double; L.sim_cam.argtypes=[C.c_int,D,D]; L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-52s %s'%('ok' if cond else 'FEHL',name,text))
MOTOR={m[0]:m for m in (('1 Zylinder',(1,),None,False),('3 Zylinder',(1,2,3),None,False),
    ('4 Zylinder 1-3-4-2',(1,3,4,2),None,False),('5 Zylinder 1-2-4-5-3',(1,2,4,5,3),None,False),
    ('6 Zylinder M54-Pins',(1,5,3,6,2,4),None,True))}
def start(m,pts,deg=90,length=180,cfg_deg=None,cam_on=1,signal=True,teeth=36,missing=1,osc=0.0,noise=0.0,mapk=60,ch=10,rising=1,knk=0,seed=3):
    _,order,abst,bmw=m
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts])
    L.sim_reset(t,r,len(pts),osc,noise,seed)
    cfg=sim.config(teeth,missing); cfg.ase_ms=0; sim.zylinder(cfg,order,abst,bmw)
    cfg.knk_on=knk; cfg.cam_on=cam_on; cfg.cam_ch=ch; cfg.cam_rising=rising
    edge=deg if rising else deg+length
    cfg.cam_angle=int(round((edge if cfg_deg is None else cfg_deg)*10))%7200
    T.apply(cfg,20,mapk,80 if knk else 20); L.sim_cam(ch if signal else 0,deg,length)
    start.keep=(t,r,cfg); L.sim_begin(C.byref(cfg)); return cfg
def events():
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev'); on={}; p={}
    for e in ev:
        if e.ch>5: continue
        k=(e.mod,e.ch)
        if e.level: on[k]=e
        elif k in on: a=on.pop(k); p.setdefault(k,[]).append((a.us,e.us,a.angle,e.angle))
    return p
def auswerten(cfg,ab_ms,bis_ms=1e9,mapk=60,period=720):
    """je Zylinder: Winkelfehler Funke (bezogen auf period), groesste und kleinste Luecke"""
    p=events(); err=[]; gap=[]; igap=[]; ierr=[]; dur=[]; n=[]
    for z in range(cfg.ncyl):
        ps=[x for x in p.get((1,cfg.ch_ign[z]),[]) if ab_ms*1000<=x[1]<bis_ms*1000]
        js=[x for x in p.get((0,cfg.ch_inj[z]),[]) if ab_ms*1000<=x[0]<bis_ms*1000]
        for on,off,a,b in ps:
            rpm=T.interp(start.pts,off/1000)
            soll=cfg.crank_adv/10 if rpm<cfg.crank_rpm else sim.L.zw_get(C.byref(cfg.adv),int(rpm), mapk)/10+sim.L.curve_get(C.byref(cfg.adv_clt),20)/10
            err.append(abs((cfg.cyl_tdc[z]/10-soll-b+period/2)%period-period/2))
        for on,off,a,b in js:
            ierr.append(abs((a-(cfg.cyl_tdc[z]+cfg.inj_seq_angle)/10+360)%720-360)); dur.append((off-on)/1000)
        gap+=[y[3]-x[3] for x,y in zip(ps,ps[1:])]; igap+=[y[2]-x[2] for x,y in zip(js,js[1:])]
        n.append((len(ps),len(js)))
    f=lambda l,g,d=-1: g(l) if l else d
    return dict(err=f(err,max),ierr=f(ierr,max),gmin=f(gap,min),gmax=f(gap,max),imin=f(igap,min),imax=f(igap,max),
                dur=sorted(dur)[len(dur)//2] if dur else -1,n=n)
def lauf(m,pts,dur,**kw):
    start.pts=pts; cfg=start(m,pts,**kw); L.sim_go(dur); return cfg
def zeig(r): return 'Funkenabstand %.0f..%.0f, Einspr. %.0f..%.0f Grad, Fehler %.2f Grad, %.2f ms'%(r['gmin'],r['gmax'],r['imin'],r['imax'],r['err'],r['dur'])
def seq(): return L.sim_seq(0)

# Vergleichswert ohne Geber
cfg=lauf(MOTOR['4 Zylinder 1-3-4-2'],[(0,3000)],1000,cam_on=0,signal=False); w=auswerten(cfg,300,period=360)
check('ohne Geber: je Umdrehung (Wasted Spark)',not seq() and 355<w['gmin'] and w['gmax']<365 and w['err']<1.1,zeig(w))
# sequentiell, verschiedene Motoren und Geberlagen
for name,deg,length,kw in (('4 Zylinder 1-3-4-2',90,180,{}),('4 Zylinder 1-3-4-2',450,180,{}),
                           ('4 Zylinder 1-3-4-2',7,360,{}),('4 Zylinder 1-3-4-2',713,30,{}),
                           ('4 Zylinder 1-3-4-2',250,100,dict(rising=0,ch=12)),
                           ('1 Zylinder',123,180,{}),('3 Zylinder',333,60,{}),
                           ('5 Zylinder 1-2-4-5-3',200,180,{}),('6 Zylinder M54-Pins',90,30,dict(teeth=60,missing=2))):
    cfg=lauf(MOTOR[name],[(0,3000)],1500,deg=deg,length=length,**kw); r=auswerten(cfg,400)
    check('%s, Flanke %d/%d'%(name,deg,length),seq() and 715<r['gmin'] and r['gmax']<725 and r['err']<1.1 and 700<r['imin'] and r['imax']<740
          and r['ierr']<15 and min(a for a,b in r['n'])>=15,zeig(r))
cfg=lauf(MOTOR['4 Zylinder 1-3-4-2'],[(0,3000)],1500); r=auswerten(cfg,400)
tot=w['dur']-r['dur']/2
check('Menge je Arbeitsspiel: eine Oeffnung statt zwei',0.2<tot*2<2.0,'ohne %.2f ms x2, sequentiell %.2f ms (Totzeit einmal gespart: %.2f ms)'%(w['dur'],r['dur'],2*tot))
cfg=lauf(MOTOR['4 Zylinder 1-3-4-2'],[(0,900),(800,900),(3800,6500)],4500,mapk=95); r=auswerten(cfg,500,mapk=95)
check('900 -> 6500/min sequentiell',seq() and 700<r['gmin'] and r['gmax']<740 and r['err']<2.5,zeig(r))
cfg=lauf(MOTOR['4 Zylinder 1-3-4-2'],[(0,220)],4000,osc=.3); r=auswerten(cfg,1500)
check('Anlassen 220/min +-30 %',seq() and 690<r['gmin'] and r['gmax']<750 and r['err']<2.0,zeig(r))
# Ein einzelner Zufallslauf sagt wenig, deshalb 40 Laeufe zu je 3 s. Ueber 120 weitere Zufallsfolgen: Version 24 3 grobe Fehler, Version 25 2
err=[]; weg=0
for seed in range(1,41):
    cfg=lauf(MOTOR['4 Zylinder 1-3-4-2'],[(0,3000)],3000,noise=.002,seed=seed); r=auswerten(cfg,500,period=360)
    err.append(r['err']); weg+=r['gmin']<700 or r['gmax']>725
grob=sum(e>=15 for e in err); err.sort()
check('Stoerimpulse am Kurbelgeber 0,2 %, 40 Laeufe',err[20]<1.1 and grob<=6 and weg<=14,
      'Fehler median %.2f Grad, max %.1f; ueber 15 Grad: %d Laeufe; Phase kurz verloren: %d Laeufe'%(err[20],err[-1],grob,weg))
# Rueckfall und Wiederkehr
m=MOTOR['4 Zylinder 1-3-4-2']
cfg=lauf(m,[(0,3000)],600); vor=seq(); L.sim_cam(0,0,0); L.sim_go(600); ohne=seq(); L.sim_cam(10,90,180); L.sim_go(600)
r=auswerten(cfg,200,period=360)
check('Signal faellt aus und kommt wieder',vor and not ohne and seq(),'sequentiell vorher %d, ohne %d, nachher %d'%(vor,ohne,L.sim_seq(0)))
check('  dabei kein Funke und keine Einspritzung fehlt',r['gmax']<=725 and r['imax']<=740 and r['err']<1.1,zeig(r))
cfg=lauf(m,[(0,3000)],1200,signal=False); r=auswerten(cfg,400,period=360)
check('Geber eingestellt, aber nie ein Signal: Wasted Spark',not seq() and 355<r['gmin'] and r['gmax']<365,zeig(r))
cfg=lauf(m,[(0,3000)],1200,cfg_deg=290); r=auswerten(cfg,400,period=360)
check('Fenster passt nicht: bleibt Wasted, zeigt Messwert',not seq() and 355<r['gmin'] and r['gmax']<365 and L.sim_seq(2)>5,
      'gemessene Flanke %.1f Grad (mod 360), eingestellt 290'%(L.sim_seq(1)/10))
# Doppelbelegung darf nicht sequentiell werden
cfg=lauf(('2 Zyl gleiche Lage',(1,2),(360,360),False),[(0,3000)],50)
start.pts=[(0,3000)]; tt=(D*1)(0); rr=(D*1)(3000); L.sim_reset(tt,rr,1,0,0,3); cfg=sim.config(); cfg.cam_on=1
cfg.cyl_tdc[:4]=(0,1800,900,2700); T.apply(cfg,20,60); L.sim_cam(10,90,180); L.sim_begin(C.byref(cfg)); L.sim_go(800)
check('OT-Lagen nur bis 360 Grad (Doppelbelegung): nie sequentiell',not seq() and L.sim_seq(2)>0)
# Klopfregelung: mit Phase je Zylinder, ohne je Paar
def klopfen(cfg,ms,loud):
    t_end=L.sim_time()+ms*1000
    while L.sim_time()<t_end:
        n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev'); i=n-1
        while i>=0 and not (ev[i].mod==0 and ev[i].ch==15): i-=1
        if i>=0 and ev[i].level==1:
            d=abs((ev[i].angle-cfg.knk_start/10-loud+360)%720-360)
            T.set_an(cfg,cfg.ch_knk,(200 if d<40 else 60)*4)
        L.sim_go(0.3)
for loud,soll,cam in ((0,[0],1),(360,[3],1),(180,[2],1),(0,[0,3],0)):
    start.pts=[(0,3000)]; cfg=start(MOTOR['4 Zylinder 1-3-4-2'],start.pts,cam_on=cam,signal=bool(cam),mapk=80,knk=1)
    T.set_an(cfg,cfg.ch_knk,240); klopfen(cfg,600,9999); klopfen(cfg,600,loud)
    r=[L.sim_knk(0,i) for i in range(4)]
    check('Klopfen bei %d Grad %s: nur Zylinder %s'%(loud,'mit Geber' if cam else 'ohne Geber','+'.join(str(z+1) for z in soll)),
          [i for i in range(4) if r[i]]==soll,'Ruecknahme %s'%r)
L.sim_cam(0,0,0)
print('GESAMT', 'ok' if ok else 'FEHL')
