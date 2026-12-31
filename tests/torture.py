"""Stoerfaelle gegen engine.c: Invarianten ueber viele Zufallslaeufe."""
import random, math, sim
def check(r, tag, out):
    bad=[abs(sim.err(x)) for x in r['sparks']]
    out['funken']+=len(r['sparks'])
    out['max_ladezeit']=max(out['max_ladezeit'],r['maxdwell'])
    out['>5grad']+=sum(b>5 for b in bad); out['>20grad']+=sum(b>20 for b in bad)
    out['max_fehler']=max([out['max_fehler']]+bad)
    out['haengt_high']+=bool(r['stuck'])
    # zwei Funken derselben Gruppe innerhalb einer halben Umdrehung
    for ch in (0,1):
        an=[x[2] for x in r['sparks'] if x[1]==ch]
        out['doppelt']+=sum(q-p<180 for p,q in zip(an,an[1:]))
    out['verluste']+=r['e'].sync_losses
def neu(): return dict(funken=0,max_ladezeit=0,max_fehler=0,doppelt=0,haengt_high=0,verluste=0,**{'>5grad':0,'>20grad':0})
def szen(name, make, n, dur, **kw):
    out=neu()
    for seed in range(n):
        rng=random.Random(seed); prof,extra=make(rng)
        k=dict(kw); k.update(extra)
        check(sim.run(prof,dur,seed=seed,**k),name,out)
    print(f'{name:34s}', ' '.join(f'{k}={v:.2f}' if isinstance(v,float) else f'{k}={v}' for k,v in out.items()))
def start(rng):
    base=rng.uniform(150,300)
    return (lambda t:(base if t<900 else sim.lin(t,900,1500,base,1200) if t<1500 else 1200,3,60,rng.choice([8000,10000,12000]))),{'osc':rng.uniform(0.2,0.45)}
def abwuergen(rng):
    t0=rng.uniform(600,900); rpm=rng.uniform(600,2000)
    return (lambda t:(rpm if t<t0 else max(0,rpm-(t-t0)*rng_rate),20,50,13800)),{}
rng_rate=25.0
def ruettel(rng):
    pts=[rng.uniform(700,6500) for _ in range(12)]
    def p(t):
        i=int(t//150)%11; return (sim.lin(t%150,0,150,pts[i],pts[i+1]),rng_tps(i),70,13800)
    return p,{'osc':0.3}
def rng_tps(i): return 0 if i%4==3 else 40+i
def stoer(rng): return (lambda t:(2500,30,60,13800)),{'noise':0.002}
def aussetzer(rng):
    drop=set(rng.sample(range(100,900),3))
    return (lambda t:(2500,30,60,13800)),{'drop':drop}
if __name__=='__main__':
    szen('Anlassen, 40 Zufallsstarts',start,40,2000)
    szen('Abwuergen, 40 Faelle',abwuergen,40,1600)
    szen('wilde Drehzahlspruenge, 20 Faelle',ruettel,20,1500)
    szen('Stoerimpulse (0,2 % je Zahn), 20',stoer,20,1500)
    szen('fehlende Zahnflanken, 20',aussetzer,20,1500)
