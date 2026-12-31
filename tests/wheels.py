"""Alle Geberraeder: Anlassen mit ungleichfoermiger Drehung, Fahrprofil, Stoerimpulse."""
import sim, torture
for N,M in ((36,1),(60,2),(36,2),(24,1),(12,1)):
    for name,prof,kw in (('Anlassen 220/min +-30%',lambda t:(220,3,95,10500),dict(osc=.3)),
                         ('Fahrprofil',sim.drive,dict(osc=.3)),
                         ('Stoerimpulse 0,2 %',lambda t:(2500,30,60,13800),dict(noise=.002))):
        out=torture.neu(); torture.check(sim.run(prof,10000 if name=='Fahrprofil' else 2500,teeth=N,missing=M,**kw),name,out)
        print(f'{N:3d}-{M} {name:26s}',' '.join(f'{k}={v:.2f}' if isinstance(v,float) else f'{k}={v}' for k,v in out.items()))
