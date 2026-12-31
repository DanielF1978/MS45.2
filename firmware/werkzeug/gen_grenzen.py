"""Erzeugt grenzen.py: erlaubte Wertebereiche und Startwerte je Feld, gemessen an der gebauten Firmware (libfw).
Nach jeder Aenderung an grenzen[]/writable[] in hw/kline.c im Ordner firmware/ aufrufen:
  PYTHONPATH=.:hw python3 werkzeug/gen_grenzen.py. Author: DanielF1978"""
import ctypes as C, re, sys
import demo_sim, sim, cal, tune, nativelib

L = nativelib.load('libfw')
P = C.POINTER(C.c_int32)
L.kl_erste_verletzung.restype = C.c_int; L.kl_erste_verletzung.argtypes = [C.c_void_p, P, P, P]
cfg = sim.config(60, 2); basis = bytes(cfg)

def verletzt(d):
    w, lo, hi = C.c_int32(), C.c_int32(), C.c_int32()
    return L.kl_erste_verletzung(C.create_string_buffer(d, len(d)), w, lo, hi), lo.value, hi.value
assert verletzt(basis)[0] == -1, 'Werksstand verletzt selbst eine Grenze'

def blatt(t, letzte):
    """(Versatz, Typ) des ersten bzw. letzten Werts in einem Feld."""
    off = 0
    while hasattr(t, '_length_'):
        off += (t._length_ - 1) * C.sizeof(t._type_) if letzte else 0; t = t._type_
    return off, t

def grenze(off, t):
    o, z = blatt(t, 0); o2, _ = blatt(t, 1); r = []
    if hasattr(z, '_fields_'): return None
    for k in (o, o2):
        g = None; s = z(-1).value < 0; b = 8 * C.sizeof(z)
        for v in ((1 << b - 1) - 1, -(1 << b - 1)) if s else ((1 << b) - 1, 0):
            d = bytearray(basis); d[off + k:off + k + C.sizeof(z)] = z(v)
            p, lo, hi = verletzt(bytes(d))
            if p != -1: g = [lo, hi]           # nur dieser eine Wert ist verstellt; die gemeldete Lage stimmt bei Kennlinien mit Vorzeichen nicht
        r.append(g)
    return r[0] if r[0] == r[1] else None

GR = {}
for n, t in sim.Cfg._fields_:
    o = getattr(sim.Cfg, n).offset
    if hasattr(t, '_fields_'):
        sub = 'y' if hasattr(t, 'y') else 'v' if hasattr(t, 'v') else None
        if not sub: continue
        o += getattr(t, sub).offset; t = dict(t._fields_)[sub]
    g = grenze(o, t)
    if g: GR[n] = g

s = demo_sim.SimEcu(cfg=cfg); e = tune.Ecu(s); e.big = False
s.stehen(True); START = []
for n, t in cal.Cfg._fields_:
    o, _ = cal.field(n); d = e.read(o, min(C.sizeof(t), 32))
    try: e.write(o, d)
    except RuntimeError as x:
        if 'verstellbar' not in str(x): raise
        START.append(n)
ver = int(re.search(r'KL_VERSION (\d+)', open('hw/kline.h', encoding='utf-8').read()).group(1))
with open('grenzen.py', 'w', encoding='utf-8') as f:
    f.write('"""Aus der Firmware erzeugt (werkzeug/gen_grenzen.py), nicht von Hand aendern.\nGRENZEN: Rohwerte. START: gilt erst nach einem Neustart, nur mit der ganzen Konfiguration zu aendern."""\n')
    f.write('VERSION = %d\nGRENZEN = {\n%s}\nSTART = {\n%s}\n' % (ver, ''.join(' %r: %r,\n' % x for x in GR.items()), ''.join(' %r,\n' % n for n in START)))
print(len(GR), 'Grenzen,', len(START), 'Startwerte, Version', ver)
