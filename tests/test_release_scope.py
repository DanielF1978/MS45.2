"""Public hardware scope: no automatic reinterpretation of invalid settings."""
import copy, ctypes as C
import cal, grenzen, params, sim, tuner, nativelib
L=nativelib.load('libfw')
L.kl_plausibel.argtypes=[C.c_void_p]
L.kl_plausibel.restype=C.c_int
schema=params.schema()
p=next(x for x in schema if x['name']=='lam_src')
assert grenzen.VERSION==30
assert grenzen.GRENZEN['lam_src']==[0,3]
basis=sim.config(60,2)
assert L.kl_plausibel(C.byref(basis))
for val in (0,1,2,3,4,255):
    cfg=copy.copy(basis)
    cfg.lam_src=val
    values=tuner.dekodiere(cal.Cfg,bytes(cfg),'little')
    native=bool(L.kl_plausibel(C.byref(cfg)))
    pc=not tuner.verstoesse(values,schema)
    assert native==pc==(val<4),(val,native,pc)
print('Scope: firmware and tuner accept only source values 0–3; 4 and 255 rejected.')
