"""Gemeinsame Hilfen fuer test_serie.py, test_fahr.py und test_diag.py. Nur Modell."""
import ctypes as C, test_hw as T, sim, cal, tune, candef
from sim import OUT, curve, k4, mkkf
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D; L.sim_th_pos.restype=D; L.sim_sci_baud.restype=D
L.sim_can_rx.argtypes=[C.c_int,C.c_uint32,C.c_int,C.c_int,C.c_char_p,D]; L.sim_aussetzer.argtypes=[C.c_int,C.c_int,D]
L.sim_cam_add.argtypes=[C.c_int,D,D]; L.sim_cam.argtypes=[C.c_int,D,D]; L.sim_kill.argtypes=[D]
class Ergebnis: ok=True
def check(name,cond,text=''):
    Ergebnis.ok&=bool(cond); print('%-4s %-64s %s'%('ok' if cond else 'FEHL',name,text),flush=True)
def ende(): print('GESAMT:','ok' if Ergebnis.ok else 'FEHLER')
class Modell(tune.Ecu): big=False
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
go=L.sim_go; out=lambda n:L.sim_out(OUT[n]); sf=L.sim_sf
SF={n:i for i,n in enumerate('tev sl kh ac eb kk anl sperre mil gra n_plus luft adv_ll sf_adv sf_fuel teg unruhe aus_sum kat_mv kat_fertig mul add ll null zaus '
    'rev_kap mf_soll wunsch mf tq_pct hz lam_soll bereit akt0 akt1 ll_soll ar ls eth vss st_pos nachlauf fan kal sl_v rpm adv bt segz nv fremd load mz fwgr pmax lt_st lt_dir lt_d1 lt_d2 halt lt_vers'.split())}
def s(n): return sf(SF[n])
def fehler(): a=(s('akt0')&0xFFFFFFFF)|(s('akt1')&0xFFFFFFFF)<<32; return {i for i in range(64) if a>>i&1}
DT={n:20+i for i,n in enumerate('AUS1 AUS2 AUS3 AUS4 AUS5 AUS6 AUS KAT1 KAT2 SL TEV THERMO CLTSPR BREMSE KUPPL VSS CAN GEM1 GEM2 LL WACHE DK NOCKE KURBEL LAST WFS GEN ENDST TAUSCH'.split())}
def start(pts=((0,3000),),mod=None,warte=600,tps=20,mapk=60,clt=80,iat=20,ncyl=4,osc=0.0):
    """pts: ((ms, 1/min), ...)"""
    if ncyl==6: cfg=sim.config(60,2); sim.zylinder(cfg,(1,5,3,6,2,4))
    else: cfg=sim.config()
    cfg.ase_ms=0; cfg.dfco_rpm=9000; cfg.rev_limit=8000
    if mod: mod(cfg)
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); start.keep=(t,r,cfg)
    L.sim_aussetzer(0,1,0.0); L.sim_reset(t,r,len(pts),osc,0,1); L.sim_mios_set(0x100,0x8020); L.sim_mios_set(0x7E,0); L.sim_mios_set(0x66,0); L.sim_cam(0,0,0)
    T.apply(cfg,tps,mapk,clt,iat); start.w=dict(tps=tps,mapk=mapk,clt=clt,iat=iat,vbat=13.8)
    if cfg.etc_on: pedal(cfg,0); T.set_an(cfg,cfg.ch_tps2,cfg.tps2_adc0)
    L.sim_begin(C.byref(cfg)); go(warte); return cfg
def setze(cfg,**kw): start.w.update(kw); w=start.w; T.apply(cfg,w['tps'],w['mapk'],w['clt'],w['iat'],w['vbat'])
def pedal(cfg,p):
    for ch,a0,a1 in ((cfg.ch_pps1,cfg.pps1_adc0,cfg.pps1_adc100),(cfg.ch_pps2,cfg.pps2_adc0,cfg.pps2_adc100)): T.set_an(cfg,ch,a0+(a1-a0)*p/100)
def kl15(cfg,an): T.set_an(cfg,cfg.ch_kl15,(13.8 if an else 0)*1000*1023/cfg.vbat_mv1023)
def pin(reg,bit,an): v=L.sim_mios(reg); L.sim_mios_set(reg,v|bit if an else v&~bit)
kuppl=lambda an:pin(0x100,0x800,an); bremse=lambda an:(pin(0x7E,0x8000,an)); bremstest=lambda an:pin(0x66,0x8000,an)
anlasser=lambda:not L.sim_mpio()&0x8000
relais=lambda:not L.sim_mpio()&0x20
# Schalter und Groessen ueber den CAN: 0x1F1 = Schalterwort, 0x1F0 = km/h, 0x1F2 = Lambda * 1000 je Bank
def can(c):
    c.can_on[0]=1
    for f,i in ((0,0x1F0),(1,0x1F1),(2,0x1F2),(3,0x1F3)): candef.set_frame(c,f,'rx',i,ms=500)
    candef.set_sig(c,0,0,0,'u16le','vss'); candef.set_sig(c,1,1,0,'u16le','switch')
    candef.set_sig(c,2,2,0,'u16le','aux2'); candef.set_sig(c,3,2,2,'u16le','aux3'); candef.set_sig(c,4,3,0,'u8','gear')
def schalter(c):
    """alle neuen Schalter auf Bit 0..6 des CAN-Schalterworts"""
    can(c)
    for i in range(7): c.sw_neu[i].src=6; c.sw_neu[i].arg=i
AC,START,FREI,PLUS,MINUS,WIEDER,HAUPT=(1<<i for i in range(7))
class Bus: kmh=None; sw=None; lam=None; gang=None
def rx(i,*w): L.sim_can_rx(0,i,0,8,b''.join(int(x).to_bytes(2,'little') for x in w)+bytes(8-2*len(w)),2.0)
def lauf(ms,**kw):
    """laufen lassen, die gesetzten Groessen alle 100 ms senden"""
    for k,v in kw.items(): setattr(Bus,k,v)
    t=ms
    while t>0:
        if Bus.kmh is not None: rx(0x1F0,round(Bus.kmh))
        if Bus.sw is not None: rx(0x1F1,Bus.sw)
        if Bus.lam is not None: rx(0x1F2,*Bus.lam)
        if Bus.gang is not None: rx(0x1F3,Bus.gang)
        go(min(t,100)); t-=100
def bus_aus(): Bus.kmh=Bus.sw=Bus.lam=Bus.gang=None
def pulse(ms=500):
    """(Funken, Einspritzungen) in den naechsten ms, je Zylinderkanal"""
    t0=L.sim_time(); go(ms); n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev'); f={}; i={}
    for e in ev:
        if e.us<t0 or e.ch>5: continue
        if e.mod==1 and not e.level: f[e.ch]=f.get(e.ch,0)+1
        if e.mod==0 and e.level: i[e.ch]=i.get(e.ch,0)+1
    return f,i
