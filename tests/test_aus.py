"""E-Thermostat, freie Schaltausgaenge, Wandfilm. Nur Modell, Drehzahl vorgegeben."""
import ctypes as C, test_hw as T, sim, cal, tune, candef
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
L.sim_can_rx.argtypes=[C.c_int,C.c_uint32,C.c_int,C.c_int,C.c_char_p,D]
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-58s %s'%('ok' if cond else 'FEHL',name,text))
class Modell(tune.Ecu): big=False
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def start(pts,mod=None,warte=600,tps=80,mapk=90):
    cfg=sim.config(); cfg.ase_ms=0; cfg.dfco_rpm=9000
    if mod: mod(cfg)
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); start.keep=(t,r,cfg)
    L.sim_reset(t,r,len(pts),0,0,1); T.apply(cfg,tps,mapk,80,20)
    L.sim_begin(C.byref(cfg)); L.sim_go(warte); return cfg,Modell(Draht())
def fest(rpm,**kw): return start([(0,rpm)],**kw)
def zaehle(ms=600):
    """Funken und Einspritzpulse in den naechsten ms, je bezogen auf die Sollzahl."""
    t0=L.sim_time(); L.sim_go(ms); n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    f=sum(1 for e in ev if e.us>=t0 and e.mod==1 and e.ch<4 and e.level==0)
    i=sum(1 for e in ev if e.us>=t0 and e.mod==0 and e.ch<4 and e.level==1)
    return f,i,(L.sim_time()-t0)/60e6
def anteil(cfg,rpm,ms=600):
    f,i,minuten=zaehle(ms); soll=rpm*minuten*cfg.ncyl
    return f/soll,i/soll
def pin(bit,an):   # Kupplungsschalter
    v=L.sim_mios(0x100); L.sim_mios_set(0x100,v|0x800 if an else v&~0x800)
def press(an=True): pin(0x800,an); L.sim_go(40)
def vss(kmh): L.sim_can_rx(0,0x1F0,0,8,bytes([kmh&255,kmh>>8,0,0,0,0,0,0]),2.0)
def mit_vss(c): c.can_on[0]=1; candef.set_frame(c,0,'rx',0x1F0,ms=500); candef.set_sig(c,0,0,0,'u16le','vss')


def rx(i,daten): L.sim_can_rx(0,i,0,8,bytes(daten)+bytes(8-len(daten)),2.0)
def le(*w): return b''.join(int(x).to_bytes(2,'little',signed=True) for x in w)
def can(c,sigs):
    """sigs: (CAN-Kennung, [(Byte, Format, Groesse), ...])"""
    c.can_on[0]=1; n=0
    for f,(i,liste) in enumerate(sigs):
        candef.set_frame(c,f,'rx',i,ms=500)
        for pos,fmt,name in liste: candef.set_sig(c,n,f,pos,fmt,name); n+=1
def lauf(ms,*botschaften):
    """laufen lassen und dabei die Botschaften alle 100 ms wiederholen"""
    for _ in range(ms//100):
        for i,d in botschaften: rx(i,d)
        L.sim_go(100)
VSS=(0x1F0,[(0,'u16le','vss')]); EGT=(0x200,[(0,'u16le','egt')]); ETH=(0x201,[(0,'u8','eth')]); GEAR=(0x202,[(0,'u8','gear')])
RAD=(0x1F3,[(0,'u16le','wfl'),(2,'u16le','wfr'),(4,'u16le','wrl'),(6,'u16le','wrr')])

# Ausgaenge der Endstufe aus den letzten Telegrammen lesen
def spi():
    a=(C.c_uint8*4*8).in_dll(L,'sim_atic'); o=0
    for f in a:
        for byte,basis in ((0,16),(1,0)):
            h=f[byte]&0xF0
            if h in (0x20,0x30,0x40,0x50): o|=(f[byte]&15)<<(basis+4*((h>>4)-2))
    return o
X3_12=sim.OUT['X3_12']
def th(c): c.th_out=X3_12
def heiz(ms=2000):
    """Einschaltanteil der Thermostatheizung (Kanal 0x13)"""
    an=0; n=ms//20
    for _ in range(n): L.sim_go(20); an+=(spi()>>0x13)&1
    return an/n
cfg,e=fest(3000,mod=th,mapk=40)
v=e.live()
check('Thermostat bei 80 Grad unter Soll 105: aus',v['thermo_pct']==0 and v['cfg_err']==0,'%d %%'%v['thermo_pct'])
def th2(c): th(c); c.th_target=sim.curve([(0,75),(300,75)]); c.th_gain=8
cfg,e=fest(3000,mod=th2,mapk=40); v=e.live(); a=heiz()
check('5 Grad ueber Soll, 8 %/Grad: 40 %',v['thermo_pct']==40 and 0.3<a<0.5,'%d %%, gemessen %.2f'%(v['thermo_pct'],a))
def th3(c): th2(c); c.th_max=30
cfg,e=fest(3000,mod=th3); check('Begrenzung th_max',e.live()['thermo_pct']==30)
cfg,e=fest(0,mod=th2); check('Motor steht: aus',e.live()['thermo_pct']==0 and heiz(1200)==0)

# Freie Schaltausgaenge
DISA,KLAPPE=15,17
def auxa(c):
    a=c.aux[0]; a.out=DISA; a.rpm_on=2500; a.rpm_off=4500; a.hyst=200
    b=c.aux[1]; b.out=KLAPPE; b.mode=1; b.rpm_on=4000; b.tps_min=60; b.hyst=200
for rpm,tps,soll in ((2000,20,0),(3000,20,1),(3000,80,3),(5000,20,2),(2000,80,2)):
    cfg,e=fest(rpm,mod=auxa,tps=tps); v=e.live(); bits=((spi()>>0x0A)&1)|((spi()>>0x0E)&1)<<1
    check('DISA 2500..4500, Klappe ab 4000 oder 60 %% Gas: %d/min %d %%'%(rpm,tps),v['aux']==soll and bits==soll,'Anzeige %d, Ausgaenge %d'%(v['aux'],bits))
def auxs(c): auxa(c); c.aux[1].sw=1; c.sw_aux.src=sim.SW_CLUTCH
cfg,e=fest(2000,mod=auxs,tps=20); a=e.live()['aux']; press(); check('Schalter erzwingt die Klappe',a==0 and e.live()['aux']==2)
def auxi(c): auxa(c); c.aux[0].inv=1
cfg,e=fest(2000,mod=auxi,tps=20); check('Invertiert: ruhend bestromt',(spi()>>0x0A)&1)
def doppelt(c): auxa(c); c.aux[1].out=DISA
cfg,e=fest(3000,mod=doppelt); check('Doppelbelegung wird abgelehnt',e.live()['cfg_err']&0x40)

# Wandfilm
def wf(c): c.wf_on=1; c.wf_x=sim.curve([(0,30),(100,30)]); c.wf_tau=sim.curve([(0,40),(100,40)])
def stat(mapk): T.apply(cfg,40,mapk,80,20)
cfg,e=fest(3000,mod=wf,tps=40,mapk=50); L.sim_go(1500); a=e.live()
check('Stationaer: keine Korrektur',abs(a['wandfilm_pct'])<=1,'%d %%, %d us'%(a['wandfilm_pct'],a['pw_us']))
stat(90); L.sim_go(30); b=e.live(); L.sim_go(3000); c_=e.live()
check('Last 50 -> 90 kPa: sofort mehr',b['wandfilm_pct']>=15 and b['pw_us']>c_['pw_us'],'+%d %%, %d us, danach %d us'%(b['wandfilm_pct'],b['pw_us'],c_['pw_us']))
check('  klingt ab',abs(c_['wandfilm_pct'])<=1)
stat(50); L.sim_go(30); d=e.live(); check('Last zurueck: weniger',d['wandfilm_pct']<=-20,'%d %%'%d['wandfilm_pct'])
def wf0(c): pass
cfg,e=fest(3000,mod=wf0,tps=40,mapk=90); L.sim_go(500)
check('Ab Werk aus',e.live()['wandfilm_pct']==0)

# K-Line
cfg,e=fest(3000)
def nein(name,b):
    try: e.write(cal.field(name)[0],b); return False
    except RuntimeError: return True
e.write(cal.field('th_gain')[0],b'\x07')
check('Neue Werte schreibbar, Unsinn abgewiesen',nein('th_max',b'\xc8') and nein('wf_on',b'\x09'))
print('GESAMT:','ok' if ok else 'FEHLER')
