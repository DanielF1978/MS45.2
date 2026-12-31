"""Erholt sich der Kern nach Stoerungen? Stoerphase 1 s, danach muss er wieder voll arbeiten."""
import random, ctypes as C, sim
def run(rpm, seed, rate, burst, N=36, M=1):
    random.seed(seed)
    c=sim.config(N,M); e=sim.Eng(); sim.L.ec_init(C.byref(e),C.byref(c))
    s=sim.Sens(95,13800,80,30,20); T=60*2500*1000//(rpm*N)      # Ticks je Zahn
    now=1000; nxt=1000; k=0; good=[]
    while now < 1000+2500*3000:
        now+=T; k+=1
        t=(now-1000)/2500
        while nxt<now: sim.L.ec_1ms(C.byref(e),C.byref(s),nxt); nxt+=2500
        if 1000<t<2000 and burst=='weg' and random.random()<rate: continue
        if 1000<t<2000 and burst=='stoer' and random.random()<rate:
            sim.L.ec_tooth(C.byref(e),now-random.randint(1,T-1))
        if k%N<N-M: sim.L.ec_tooth(C.byref(e),now)
        if t>2500: good.append(e.sync==2 and abs(e.rpm-rpm)<=rpm*0.02 and abs(int(e.per)-T)<=T*0.02)
    return all(good)
for N,M in ((36,1),(60,2),(36,2),(24,1),(12,1)):
    bad=[]; n=0
    for rpm in (220,900,3000,6500):
        for rate in (0.002,0.02,0.1,0.3):
            for art in ('stoer','weg'):
                for seed in range(25):
                    n+=1
                    if not run(rpm,seed,rate,art,N,M): bad.append((rpm,rate,art,seed))
    print(f'{N}-{M}: {n} Laeufe, davon 0,5 s nach der Stoerung NICHT wieder in Ordnung: {len(bad)}', bad[:4])
