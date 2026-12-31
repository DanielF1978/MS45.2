"""Speicherbild der Kalibrierung (cfg_t, big-endian wie im Steuergeraet)."""
import ctypes as C, sim

def _conv(t):
    if issubclass(t, C.Structure): return _big(t)
    if issubclass(t, C.Array): return _conv(t._type_) * t._length_
    return t
_cache = {}
def _big(cls):
    if cls not in _cache:
        _cache[cls] = type('B' + cls.__name__, (C.BigEndianStructure,), {'_fields_': [(n, _conv(t)) for n, t in cls._fields_]})
    return _cache[cls]
Cfg = _big(sim.Cfg)
SIZE = C.sizeof(Cfg)

def _copy(src, dst):
    if isinstance(src, C.Structure):
        for n, _ in src._fields_:
            v = getattr(src, n)
            if isinstance(v, (C.Structure, C.Array)): _copy(v, getattr(dst, n))
            else: setattr(dst, n, v)
    else:
        for i in range(len(src)):
            if isinstance(src[i], (C.Structure, C.Array)): _copy(src[i], dst[i])
            else: dst[i] = src[i]

def to_bytes(cfg):
    b = Cfg(); _copy(cfg, b); return bytes(b)
def from_bytes(data):
    assert len(data) == SIZE, 'Datei hat %d Byte, erwartet %d (andere Firmwareversion?)' % (len(data), SIZE)
    c = sim.Cfg(); _copy(Cfg.from_buffer_copy(data), c); return c
def load(path):
    with open(path, 'rb') as f: return from_bytes(f.read())

def field(name):
    """(Offset, Typ) eines Feldes, auch verschachtelt: 've.v', 'boost_base.y'."""
    off, typ = 0, Cfg
    for part in name.split('.'):
        t = dict(typ._fields_)[part]
        off += getattr(typ, part).offset
        typ = t
    return off, typ
