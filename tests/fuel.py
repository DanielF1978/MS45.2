"""Kommt die berechnete Menge an? Konstante Drehzahl/Last, offene Zeit der Duese A je Umdrehung
(ohne Totzeit) gegen Soll."""
import sim, math
_cfg=sim.config
def ohne_ase(*a):
    c=_cfg(*a); c.ase_ms=0; return c
sim.config=ohne_ase        # Nachstartanreicherung aus, sonst wandert der Sollwert
print(' 1/min  MAP  Puls ms  Umdr. ms  Tastgrad  Soll ms/U  Ist ms/U')
for rpm,mapk in ((900,35),(3000,60),(5000,95),(5000,100),(5200,100),(5300,100),(5000,112),(5000,115),(5000,118),(5000,121),(5800,100),(6300,100),(6500,100),(6500,160),(6500,200)):
    r=sim.run(lambda t:(rpm,50,mapk,13800),6000)
    e=r['e']; rev=60000/rpm; dead=e.dead_us/1000
    ij=[x for x in r['injs'] if x[1]==0 and 1000<x[0]<5000]
    soll=e.pw_us/1000-dead
    if e.duty<100:
        revs=(ij[-1][0]-ij[0][0])/rev
        ist=sum(x[3]-dead for x in ij[:-1])/revs
        text=f'{ist:8.2f}  ({(ist/soll-1)*100:+.1f} %)'
    else:
        text=f'dauerhaft offen = Duese zu klein'
    print(f'{rpm:6d} {mapk:4d} {e.pw_us/1000:8.2f} {rev:9.2f} {e.duty:8d}%  {soll:9.2f}  {text}')
