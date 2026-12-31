"""Erzeugt calibration.c aus sim.config() (Platzhalterwerte, keine Abstimmung)."""
import ctypes as C, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sim, cal
def emit(v):
    if isinstance(v, C.Structure): return '{%s}' % ','.join(emit(getattr(v, f[0])) for f in v._fields_)
    if isinstance(v, C.Array):     return '{%s}' % ','.join(emit(x) for x in v)
    return str(v)
cfg = cal.load(sys.argv[1]) if len(sys.argv) > 1 else sim.config()      # Datei aus tune.py save
open('calibration.c', 'w').write('#include "../engine.h"\ncfg_t calibration = %s;\n' % emit(cfg))
