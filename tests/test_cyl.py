"""1 bis 6 Zylinder: ganze Firmware gegen das Modell. Geprueft je Zylinder Winkel, Funkenzahl,
Einspritzungen, haengende Ausgaenge, Absturz und die Ruhelage der unbenutzten Ausgaenge."""
import ctypes as C, random, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_pin.argtypes=[C.c_int,C.c_int]
MOTOR=(('1 Zylinder',(1,),None,False),
       ('2 Zyl 360 Grad',(1,2),(360,360),False),
       ('2 Zyl 180 Grad',(1,2),(180,540),False),
       ('2 Zyl V 45 Grad',(1,2),(315,405),False),
       ('3 Zylinder',(1,2,3),None,False),
       ('4 Zylinder 1-3-4-2',(1,3,4,2),None,False),
       ('5 Zylinder 1-2-4-5-3',(1,2,4,5,3),None,False),
       ('6 Zylinder M54-Pins',(1,5,3,6,2,4),None,True))
def lauf(m,pts,dur,osc=0.0,noise=0.0,seed=1,inv=0,kill=0,teeth=36,missing=1,tps=20,mapk=60):
    _,order,abst,bmw=m
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts])
    L.sim_reset(t,r,len(pts),osc,noise,seed)
    cfg=sim.config(teeth,missing); cfg.ase_ms=0; cfg.inj_invert=inv; cfg.ign_invert=inv
    sim.zylinder(cfg,order,abst,bmw); T.apply(cfg,tps,mapk)
    if kill: L.sim_kill(kill*1000)
    L.sim_run(C.byref(cfg),dur)
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    on={}; p={}
    for e in ev:
        if e.ch>5: continue
        k=(e.mod,e.ch)
        if e.level^inv: on[k]=e
        elif k in on: a=on.pop(k); p.setdefault(k,[]).append((a.us,e.us,a.angle,e.angle))
    aktiv=[(mm,c) for mm in (0,1) for c in range(6) if L.sim_pin(mm,c)^inv]
    return cfg,p,on,aktiv,C.c_uint32.in_dll(L,'sim_losses').value,C.c_uint32.in_dll(L,'sim_late').value
def pruefe(m,pts,dur,ab=500,**kw):
    cfg,p,on,aktiv,verl,late=lauf(m,pts,dur,**kw)
    n=cfg.ncyl; err=[]; dw=[]; dbl=0; fremd=[k for k in p if k[1] not in [cfg.ch_ign[z] if k[0] else cfg.ch_inj[z] for z in range(n)]]
    zahl=[]; inj=[]
    mapk=kw.get('mapk',60)
    for z in range(n):
        ps=p.get((1,cfg.ch_ign[z]),[]); prev=None
        for on_us,off_us,a_on,a_off in ps:
            if off_us<ab*1000: continue
            rpm=T.interp(pts,off_us/1000)
            soll=cfg.crank_adv/10 if rpm<cfg.crank_rpm else sim.L.zw_get(C.byref(cfg.adv),int(rpm), mapk)/10+sim.L.curve_get(C.byref(cfg.adv_clt),20)/10
            err.append(abs(((cfg.cyl_tdc[z]/10-a_off+180)%360-180)-soll)); dw.append((off_us-on_us)/1000)
            if prev is not None and a_off-prev<270: dbl+=1
            prev=a_off
        zahl.append(sum(1 for x in ps if x[1]>=ab*1000))
        inj.append(sum(1 for x in p.get((0,cfg.ch_inj[z]),[]) if x[1]>=ab*1000))
    err.sort()
    return dict(cfg=cfg,err=err,dw=dw,dbl=dbl,zahl=zahl,inj=inj,aktiv=aktiv,fremd=fremd,verl=verl,late=late,on=on)
gut=True
def check(name,cond,text):
    global gut; gut&=bool(cond); print('%-4s %-44s %s'%('ok' if cond else 'FEHL',name,text))
for m in MOTOR:
    for fall,pts,dur,kw,grenze in (('Anlassen 220 +-30 %',[(0,220)],3000,dict(osc=.3),1.5),
                                  ('Anlassen 150..250 +-45 %',[(0,150),(3000,250)],3000,dict(osc=.45,seed=3),3.0),
                                  ('Leerlauf 900',[(0,900)],2000,{},1.05),
                                  ('900 -> 6500',[(0,900),(800,900),(3800,6500)],4000,dict(mapk=95),2.5),
                                  ('Stoerimpulse 0,2 %',[(0,3000)],3000,dict(noise=.002),None)):
        if len(m[1])>4 and kw.get('osc')==.45:          # ab 5 Zylindern bis +-30 % zugesagt
            fall,kw='Anlassen 150..250 +-30 %',dict(osc=.3,seed=3); grenze=1.5
        r=pruefe(m,pts,dur,**kw); e=r['err']
        spiel=1 if grenze else max(1,min(r['verl'],3))   # mit Stoerimpulsen kostet jeder Synchronverlust bis zu ein Ereignis
        ok=(e and min(r['zahl'])>0 and not r['fremd'] and not r['dbl'] and max(r['zahl'])-min(r['zahl'])<=spiel
            and min(r['inj'])>0 and max(r['inj'])-min(r['inj'])<=spiel and max(r['dw'])<=6.05)
        if grenze: ok=ok and e[-1]<=grenze and r['verl']==0 and r['late']==0
        else: ok=ok and e[len(e)//2]<0.5
        check(m[0]+', '+fall,ok,'Funken %d..%d  Fehler median %.2f max %.2f Grad  Ladung %.2f..%.2f ms  Einspr %d..%d  Verluste %d'%(
              min(r['zahl']),max(r['zahl']),e[len(e)//2] if e else -1,e[-1] if e else -1,min(r['dw'],default=0),max(r['dw'],default=0),min(r['inj']),max(r['inj']),r['verl']))
    for inv in (0,1):
        rng=random.Random(5); schlimm=0; z=0
        for i in range(60):
            cfg,p,on,aktiv,*_=lauf(m,[(0,3000)],400,inv=inv,kill=rng.uniform(50,300),mapk=95,seed=i)
            z=max([z]+[(b-a)/1000 for k,v in p.items() if k[0]==1 for a,b,_,_ in v]); schlimm+=bool(aktiv)
        check(m[0]+', Absturz, '+('invertiert' if inv else 'normal'),schlimm==0 and z<=6.05,'60 Faelle, Zuendung max %.2f ms, am Ende aktiv: %d'%(z,schlimm))
# Unzulaessige Angaben: nichts darf schalten
for name,aend in (('ncyl = 0',lambda c:setattr(c,'ncyl',0)),('ncyl = 7',lambda c:setattr(c,'ncyl',7)),
                  ('OT 360 Grad',lambda c:c.cyl_tdc.__setitem__(1,7200)),('Kanal doppelt',lambda c:c.ch_ign.__setitem__(1,0))):
    t=(D*1)(0); r=(D*1)(2000); L.sim_reset(t,r,1,0,0,1); cfg=sim.config(); aend(cfg); T.apply(cfg,20,60); L.sim_run(C.byref(cfg),800)
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    z=sum(1 for e in ev if e.ch<6 and e.level); check('Sperre: '+name,z==0,'%d Schaltvorgaenge'%z)
print('GESAMT','ok' if gut else 'FEHLER')
