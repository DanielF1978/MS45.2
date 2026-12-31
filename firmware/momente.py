"""Vorlagen fuer das Momentenmodell (tq_on 2).

  moment generisch                allgemeine Werte, Verluste nach Hubraum (disp_ccm)
"""
import struct, sys, ctypes as C

# ---- allgemeine Werte ----
def eta(rpm, rl):   return int((0.30 + 0.09 * min(rl, 80) / 80) * 500 + .5)
def mbt(rpm, rl):   return int((min(40, 12 + min(rpm, 5000) / 500 + max(0, 100 - rl) * 0.2) + 16) * 4 + .5)
def verlust(rpm, rl, ccm):
    n = rpm / 1000
    fmep = 0.7 + 0.1 * n + 0.03 * n * n + 0.6 * max(0, 100 - rl) / 100      # bar
    return min(255, int(fmep * 1e5 * ccm * 1e-6 / 12.566 * 2 + .5))
def kalt(ccm):      return [(t, round(v * ccm / 3000)) for t, v in ((-30,60),(-20,40),(0,22),(20,12),(40,7),(60,4),(80,0),(120,0))]
LAMBDA = [(700,101),(850,104),(900,103),(1000,100),(1100,93),(1200,86),(1300,79),(1400,72)]
ZW = [(0,100),(60,98),(120,94),(180,86),(240,73),(300,56),(360,40),(420,25)]   # 0,1 Grad vom Optimum -> %

def generisch_in(c, mkmap, curve):
    ccm = c.disp_ccm or 2000
    c.tq_eta = mkmap(eta); c.tq_mbt = mkmap(mbt); c.tq_loss = mkmap(lambda r, l: verlust(r, l, ccm))
    c.tq_loss_t = curve(kalt(ccm)); c.tq_lam = curve(LAMBDA)

# ---- in ein sim.Cfg oder ueber die K-Line eintragen ----
RPM  = [600,900,1200,1600,2200,2800,3500,4200,5000,5500,6000,6500]
FUELL = [8,12,18,25,33,42,55,65,75,85,100,115]          # Fuellung % von air_ref_mg

def _feld(ziel, name, fmt, werte):
    """fmt je Teil: z. B. ('12H','12H','144B') fuer ein Kennfeld, ('8h','8h') fuer eine Kennlinie."""
    import cal                                                   # erst hier: cal braucht sim
    if hasattr(ziel, 'write'):
        e = '>' if getattr(ziel, 'big', True) else '<'
        b = b''.join(struct.pack(e + f, *w) for f, w in zip(fmt, werte))
        off = cal.field(name)[0]
        for k in range(0, len(b), 64): ziel.write(off + k, b[k:k+64])
    else:
        o = getattr(ziel, name)
        b = b''.join(struct.pack('=' + f, *w) for f, w in zip(fmt, werte))
        C.memmove(C.addressof(o), b, len(b))

def _karte(ziel, name, f):
    v = [max(0, min(255, int(f(r, l) + .5))) for l in FUELL for r in RPM]
    _feld(ziel, name, ('12H','12H','144B'), (RPM, FUELL, v))
def _linie(ziel, name, pts):
    pts = list(pts) + [pts[-1]] * (8 - len(pts))
    _feld(ziel, name, ('8h','8h'), ([p[0] for p in pts], [p[1] for p in pts]))

def _zahl(ziel, name):
    if not hasattr(ziel, 'write'): return getattr(ziel, name)
    import cal
    off, t = cal.field(name)                                     # nur 8- und 16-Bit-Werte ohne Vorzeichen
    e = '>' if getattr(ziel, 'big', True) else '<'
    return struct.unpack(e + ('B' if C.sizeof(t) == 1 else 'H'), ziel.read(off, C.sizeof(t)))[0]

def _setze(ziel, name, v):
    if not hasattr(ziel, 'write'): setattr(ziel, name, v); return
    import cal
    off, t = cal.field(name)
    ziel.write(off, struct.pack(('>' if getattr(ziel, 'big', True) else '<') + ('B' if C.sizeof(t) == 1 else 'H'), v))

def generisch(ziel):
    ccm = _zahl(ziel, 'disp_ccm')
    if not 100 <= ccm <= 8000: raise SystemExit('erst disp_ccm (Hubraum) setzen')
    _karte(ziel, 'tq_eta', eta); _karte(ziel, 'tq_mbt', mbt)
    _karte(ziel, 'tq_loss', lambda r, l: verlust(r, l, ccm))
    _linie(ziel, 'tq_loss_t', kalt(ccm)); _linie(ziel, 'tq_lam', LAMBDA); _linie(ziel, 'tq_eff', ZW)
    _setze(ziel, 'tq_on', 2)

def cli(ecu, a):
    if a[:1] == ['generisch']: generisch(ecu)
    else: raise SystemExit('moment generisch')
    print('Momentenmodell gesetzt (tq_on 2, nur RAM)')
