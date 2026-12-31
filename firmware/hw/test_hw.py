"""Firmware (Kern + TPU-Schicht) gegen das TPU-Modell."""
import ctypes as C, sys
sys.path.insert(0,'..'); import sim, nativelib
L=nativelib.load('libfw')
class Ev(C.Structure): _fields_=[('us',C.c_double),('angle',C.c_double),('mod',C.c_int),('ch',C.c_int),('level',C.c_int)]
D=C.c_double
L.sim_reset.argtypes=[C.POINTER(D),C.POINTER(D),C.c_int,D,D,C.c_int]
L.sim_run.argtypes=[C.c_void_p,D]; L.sim_kill.argtypes=[D]
AN=(C.c_uint16*64*2).in_dll(L,'sim_an')
def set_an(cfg,ch,v): AN[ch>>7][ch&0x3F]=max(0,min(1023,int(round(v))))
def adc_for(tab,temp):   # Wandlerwert zu einer Temperatur
    return min(range(10,1021),key=lambda x:abs(interp([(tab.x[i],tab.y[i]) for i in range(16)],x)-temp))
def apply(cfg,tps,mapk,clt=20,iat=20,vbat=13.8):
    set_an(cfg,cfg.ch_kl15,vbat*1000*1023/cfg.vbat_mv1023)
    set_an(cfg,cfg.ch_clt,adc_for(cfg.clt_ntc,clt)); set_an(cfg,cfg.ch_iat,adc_for(cfg.iat_ntc,iat))
    set_an(cfg,cfg.ch_tps,cfg.tps_adc0+(cfg.tps_adc100-cfg.tps_adc0)*tps/100)
    set_an(cfg,cfg.ch_map,(mapk-cfg.map_kpa0)*1023/(cfg.map_kpa1023-cfg.map_kpa0))
    set_an(cfg,cfg.ch_vbat,vbat*1000*1023/cfg.vbat_mv1023)
def run(pts,dur,tps=20,mapk=60,osc=0.0,noise=0.0,seed=1,teeth=36,missing=1,rising=1,inj_inv=0,ign_inv=0,kill=0,raw=None):
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts])
    L.sim_reset(t,r,len(pts),osc,noise,seed)
    cfg=sim.config(teeth,missing); cfg.ase_ms=0; cfg.crank_rising=rising; cfg.inj_invert=inj_inv; cfg.ign_invert=ign_inv
    apply(cfg,tps,mapk)
    for ch,v in (raw or {}).items(): set_an(cfg,getattr(cfg,ch),v)
    if kill: L.sim_kill(kill*1000)
    L.sim_run(C.byref(cfg),dur)
    n=C.c_int.in_dll(L,'nev').value; ev=(Ev*n).in_dll(L,'ev')
    pulses={}; on={}
    for e in ev:
        if e.ch>3: continue                        # Kanal 7 ist die Pumpe (eigener Test)
        k=(e.mod,e.ch); inv=ign_inv if e.mod else inj_inv
        if e.level^inv: on[k]=e
        elif k in on: a=on.pop(k); pulses.setdefault(k,[]).append((a.us,e.us,a.angle,e.angle))
    v=lambda n:C.c_uint32.in_dll(L,n).value
    high=[k for k,a in on.items() if dur*1000-a.us>30000]
    # aktive Ausgaenge nach Pegel am Ende
    L.sim_pin.argtypes=[C.c_int,C.c_int]
    active=[(m,c) for m in (0,1) for c in range(4) if L.sim_pin(m,c)^(ign_inv if m else inj_inv)]
    if kill:
        for k,a in on.items(): pulses.setdefault(k,[]).append((a.us,dur*1000,a.angle,a.angle))
        high=active
    return pulses,high,v('sim_late'),v('sim_losses'),cfg
def check(name,pts,dur,adv_of=None,**kw):
    pulses,high,late,losses,cfg=run(pts,dur,**kw)
    errs=[];dw=[];dbl=0;sparks=0;inj=[]
    for (m,ch),ps in pulses.items():
        if m==1:                                   # Zuendung: Gruppe 0 = OT 0, Gruppe 1 = OT 180
            g=0 if ch in (0,3) else 1
            prev=None
            for on_us,off_us,a_on,a_off in ps:
                sparks+=1; dw.append((off_us-on_us)/1000)
                adv=((g*180-a_off)+180)%360-180     # Grad vor OT
                errs.append(adv)
                if prev is not None and a_off-prev<180: dbl+=1
                prev=a_off
        else: inj+= [(off-on)/1000 for on,off,_,_ in ps if on>500000]
    return pulses,errs,dw,dbl,sparks,inj,high,late,losses
def report(name,pts,dur,**kw):
    p,errs,dw,dbl,n,inj,high,late,losses=check(name,pts,dur,**kw)
    # Soll-Zuendwinkel: das Testkennfeld haengt von Drehzahl und Last ab; Abweichung gegen den Kern
    cfg=sim.config(); load=kw.get('mapk',60)
    soll=[]
    for (m,ch),ps in p.items():
        if m!=1: continue
        g=0 if ch in (0,3) else 1
        for on_us,off_us,a_on,a_off in ps:
            rpm=interp(pts,off_us/1000)
            s=cfg.crank_adv/10 if rpm<cfg.crank_rpm else sim.L.zw_get(C.byref(cfg.adv),int(rpm), load)/10+sim.L.curve_get(C.byref(cfg.adv_clt),20)/10
            soll.append(abs((((g*180-a_off)+180)%360-180)-s))
    soll.sort()
    f=lambda q: soll[min(len(soll)-1,int(len(soll)*q))] if soll else float('nan')
    print(f'{name:30s} funken={n:5d} fehler median/99%/max={f(.5):.2f}/{f(.99):.2f}/{f(1):.2f} Grad  ladezeit={min(dw,default=0):.2f}..{max(dw,default=0):.2f} ms  '
          f'doppelt={dbl} einspr={len(inj)} {min(inj,default=0):.2f}..{max(inj,default=0):.2f} ms  haengt={len(high)} verpasst={late} verluste={losses}')
def interp(pts,t):
    if t<=pts[0][0]: return pts[0][1]
    for (a,x),(b,y) in zip(pts,pts[1:]):
        if t<=b: return x+(y-x)*(t-a)/(b-a)
    return pts[-1][1]
sim.L=nativelib.load('libengine'); sim.L.map_get.restype=C.c_uint16; sim.L.curve_get.restype=C.c_int16
if __name__=='__main__':
    report('Anlassen 220/min +-30%',[(0,220)],3000,osc=.3,tps=3,mapk=95)
    report('Anlassen -> Leerlauf',[(0,220),(1000,220),(1500,900)],3000,osc=.3,tps=3,mapk=35)
    report('Leerlauf 900',[(0,900)],3000,tps=3,mapk=35)
    report('900 -> 6500 in 3 s',[(0,900),(1000,900),(4000,6500)],4500,tps=60,mapk=95)
    report('6500 konstant',[(0,6500)],3000,tps=100,mapk=98)
    report('6000 -> 1200 Schub',[(0,6000),(1000,6000),(2400,1200)],3000,tps=0,mapk=25)
    report('Abwuergen 900 -> 0',[(0,900),(1500,900),(1700,0)],3000,tps=3,mapk=35)
    report('Stoerimpulse 0,2 %',[(0,3000)],4000,noise=.002,mapk=60)
    report('Stoerimpulse 2 %',[(0,3000)],4000,noise=.02,mapk=60)
    # Vollstaendigkeit: 4 Ausgaenge x 1 Funke je Umdrehung (Sync-Zeit abgezogen)
    for noise in (0,.002,.02):
        anteil=[]
        for seed in range(1,11):
            p,*_=run([(0,3000)],4000,noise=noise,mapk=60,seed=seed)
            anteil.append(sum(len(v) for (m,c),v in p.items() if m==1)/(4*50*4.0))
        print(f'Funken von Soll bei {noise*100:4.1f} % Stoerung je Zahn: min {min(anteil)*100:.1f} %  mittel {sum(anteil)/10*100:.1f} %')
    for s in range(2,8):
        report(f'Zufallsstart {s}',[(0,150+40*s)],1500,osc=.35,seed=s,tps=3,mapk=95)

    print('--- Geberraeder und Flanken')
    for N,M in ((36,1),(60,2),(36,2),(24,1),(12,1)):
        for rising in (1,0):
            report(f'{N}-{M} {"steigend" if rising else "fallend"} 900->4000',[(0,900),(500,900),(2000,4000)],2500,teeth=N,missing=M,rising=rising,mapk=60)
        report(f'{N}-{M} Anlassen 220/min',[(0,220)],2000,teeth=N,missing=M,osc=.3,tps=3,mapk=95)
    print('--- Invertierte Ausgaenge')
    for ii,gi in ((1,0),(0,1),(1,1)):
        report(f'inj_invert={ii} ign_invert={gi}',[(0,3000)],2000,inj_inv=ii,ign_inv=gi)
    print('--- Software stuerzt an zufaelliger Stelle ab: wie lange bleibt ein Ausgang noch aktiv?')
    import random
    rng=random.Random(5)
    for name,kw,rpm in (('Anlassen',dict(osc=.3,tps=3,mapk=95),220),('Teillast',dict(),3000),('Volllast 120 kPa',dict(tps=100,mapk=120),5000),
                        ('invertiert',dict(inj_inv=1,ign_inv=1,mapk=120),5000)):
        worst=[0,0]; left=0; hit=[0,0]
        for i in range(150):
            kill=rng.uniform(800,900)
            p,high,*_=run([(0,rpm)],1000,kill=kill,**kw)
            left+=len(high)
            for (m,ch),ps in p.items():
                for on_us,off_us,*_a in ps:
                    if off_us>kill*1000:
                        worst[m]=max(worst[m],(off_us-kill*1000)/1000); hit[m]+=1
        print(f'{name:18s} 150 Abstuerze: Zuendung max {worst[1]:.2f} ms ({hit[1]} laufende Ladungen), Einspritzung max {worst[0]:.2f} ms ({hit[0]}), am Ende noch aktiv: {left}')
    print('--- Sensoren (Soll: 80 C, 35 C, 42 %, 73 kPa, 13,8 V)')
    def sensors(raw=None):
        L.sim_reset((D*1)(0),(D*1)(900),1,0,0,1); cfg=sim.config(); apply(cfg,42,73,80,35,13.8)
        for ch,v in (raw or {}).items(): set_an(cfg,getattr(cfg,ch),v)
        L.sim_run(C.byref(cfg),200)
        s=sim.Sens.in_dll(L,'sim_sens'); f=C.c_uint32.in_dll(L,'sim_fault').value
        return f'clt={s.clt_c} iat={s.iat_c} tps={s.tps_pct} map={s.map_kpa} vbat={s.vbat_mv} fault={f:05b}'
    print('normal         ',sensors())
    print('CLT offen      ',sensors({'ch_clt':1023}))
    print('TPS/MAP kurz   ',sensors({'ch_tps':0,'ch_map':0}))
