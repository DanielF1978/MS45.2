"""Frei programmierbare Ausgaenge und Drehzahlmesser: Befehle fuer tune.py. Author: DanielF1978
  tune.py PORT gpo show
  tune.py PORT gpo NR off
  tune.py PORT gpo NR wenn=rpm>4000 [und=tps>80 | oder=clt>95] [out=X4_3] [hys=200] [hys2=5]
                      [pwm=100 duty=50 | pwm=100 kurve=iat:20,40,60,80/0,30,60,100]
                      [zuend=-3] [menge=10] [ein=0.5] [aus=2] [max=15] [invert] [immer]
  tune.py PORT tacho OUT|off [IMPULSE je Umdrehung]
Einheiten wie beim CAN: vbat 0,1 V, lam1 0,001, boost/pedal 0,1 %, sonst 1/min, kPa, %, Grad C.
Zusaetzlich: gang (Gang der Firmware), eingang (Schalter sw_aux). zuend in Grad, menge in %,
ein/aus/max in Sekunden (hoechstens 25,5). Ein Wechsel von out, pwm oder tacho wirkt erst nach 'speichern' und Neustart."""
import re, sim, candef
from types import SimpleNamespace

VAR = {k: v for k, v in candef.GROESSEN.items() if k not in ('none', 'const', 'counter', 'checksum', 'gate', 'gateup', 'tqair', 'nturb', 'nabtr', 'nganz', 'nmax')}
VAR.update(gang=100, eingang=101)
AUS = ('off X4_10 X4_3 X3_6 X3_7 X4_4 X3_21 ISA_A ISA_B VANOS0 VANOS1 X2_1 X2_2 X2_6 X2_12 '
       'X3_40 X3_39 X4_18 X4_19 X4_2 X4_20 X4_30 X4_29 X4_21 X3_12 X4_17').split()
GF = dict(lt1=1, lt2=2, oder=4, invert=8, pwm=16, immer=32)

def _bed(text):
    m = re.fullmatch(r'(\w+)([<>])(-?\d+)', text)
    if not m or m[1] not in VAR: raise SystemExit('Bedingung wie rpm>4000, Groessen: ' + ' '.join(VAR))
    return VAR[m[1]], m[2] == '<', int(m[3])

def eintrag(args):
    """Aus Woertern wie 'wenn=rpm>4000' die Felder eines Eintrags bauen."""
    f = dict(flags=0, hys1=0, hys2=0)
    for a in args:
        k, _, v = a.partition('=')
        if k == 'wenn': f['var1'], lt, f['val1'] = _bed(v); f['flags'] |= GF['lt1'] * lt
        elif k in ('und', 'oder'): f['var2'], lt, f['val2'] = _bed(v); f['flags'] |= GF['lt2'] * lt | GF['oder'] * (k == 'oder')
        elif k == 'out': f['out'] = AUS.index(v)
        elif k in ('invert', 'immer'): f['flags'] |= GF[k]
        elif k == 'pwm': f['freq'] = int(v); f['flags'] |= GF['pwm']
        elif k == 'duty': f['duty'] = int(v)
        elif k == 'hys': f['hys1'] = int(v)
        elif k == 'hys2': f['hys2'] = int(v)
        elif k == 'kurve':
            name, _, werte = v.partition(':'); x, y = werte.split('/')
            f['dvar'] = VAR[name]; x = [int(i) for i in x.split(',')]; y = [int(i) for i in y.split(',')]
            if len(x) != 4 or len(y) != 4: raise SystemExit('kurve braucht je 4 Werte')
            f['dx'] = tuple(x); f['dy'] = tuple(y)
        elif k == 'zuend': f['adv'] = int(round(float(v) * 10))
        elif k == 'menge': f['fuel'] = int(v)
        elif k in ('ein', 'aus', 'max'):
            t = int(round(float(v) * 10))
            if not 0 <= t <= 255: raise SystemExit('%s: 0 bis 25,5 Sekunden' % k)
            f[dict(ein='on_ds', aus='off_ds', max='max_ds')[k]] = t
        else: raise SystemExit('unbekannt: ' + a)
    if 'var1' not in f: raise SystemExit('wenn=... fehlt')
    if f['flags'] & GF['pwm'] and 'duty' not in f and 'dvar' not in f: raise SystemExit('pwm braucht duty= oder kurve=')
    return f

def setzen(ziel, nr, args):
    assert 0 <= nr < 6
    d = {} if args == ['off'] else eintrag(args)
    felder = {n: 0 for n, _ in sim.Gpo._fields_ if n not in ('dx', 'dy')}
    felder.update(dx=(0, 0, 0, 0), dy=(0, 0, 0, 0)); felder.update(d)
    candef._put(ziel, 'gpo', nr, felder)

def cli(ecu, a):
    if a[0] == 'show':
        namen = {v: k for k, v in VAR.items()}
        for i, d in enumerate(ecu.get('gpo')):
            g = SimpleNamespace(**d)
            if not g.var1: continue
            t = '%d: %-6s wenn %s%s%d' % (i, AUS[g.out], namen.get(g.var1), '<' if g.flags & 1 else '>', g.val1)
            if g.var2: t += ' %s %s%s%d' % ('oder' if g.flags & 4 else 'und', namen.get(g.var2), '<' if g.flags & 2 else '>', g.val2)
            if g.flags & 16: t += ' pwm %d Hz %s' % (g.freq, 'Kurve ' + namen.get(g.dvar, '?') if g.dvar else '%d %%' % g.duty)
            if g.adv or g.fuel: t += ' | zuend %.1f menge %d' % (g.adv / 10, g.fuel)
            print(t)
    else:
        setzen(ecu, int(a[0]), a[1:]); print('Ausgang gesetzt (nur RAM)')

def tacho(ecu, a):
    ecu.set('tacho_out', [AUS.index(a[0])]); ecu.set('tacho_ppr', [int(a[1]) if len(a) > 1 else 2])
    print('Drehzahlmesser gesetzt (nur RAM; wirkt nach speichern und Neustart)')
