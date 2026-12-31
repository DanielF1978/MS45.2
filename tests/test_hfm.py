"""Luftmassenmesser als Lastquelle: Luftmasse, Einspritzzeit, Betriebsarten, Fehlerfall, K-Line.
HFM-Signal und Motor sind ein Modell (feste Spannung bei fester Drehzahl), nichts davon ist vermessen."""
import ctypes as C, test_hw as T, sim, cal, tune, hfm_kennlinien as K
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-58s %s'%('ok' if cond else 'FEHL',name,text))
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def kgh(raw,c=K.VORGABE):
    i=raw>>2; q=c[i]
    if i<255: q+=(c[i+1]-q)*(raw&3)//4
    return q/32
def mg_soll(q,rpm,n): return q*1e6/3600/(rpm*n/120)
def start(rpm=2000,raw=420,tps=20,mapk=60,iat=20,mode=2,mod=None,warte=800):
    cfg=sim.config(); cfg.ase_ms=0; cfg.load_mode=mode; cfg.dfco_rpm=9000
    if mod: mod(cfg)
    t=(D*1)(0); r=(D*1)(rpm); start.keep=(t,r,cfg)
    L.sim_reset(t,r,1,0,0,1); T.apply(cfg,tps,mapk,80,iat); T.set_an(cfg,cfg.ch_hfm,raw)
    L.sim_begin(C.byref(cfg)); L.sim_go(warte); return cfg,tune.Ecu(Draht())
# Luftmasse und Einspritzzeit ueber den Bereich
for rpm,raw in ((900,240),(2000,420),(4000,620),(6500,900),(6000,1010)):
    cfg,e=start(rpm,raw); v=e.live(); q=kgh(raw); m=mg_soll(q,v['rpm'],4)
    check('%d/min, Rohwert %d: Luftmasse'%(rpm,raw),abs(v['maf_kgh_01']/10-q)<=max(0.3,q*0.01) and abs(v['maf_mg']-m)<=max(3,m*0.01),
          '%.1f kg/h, %d mg (Soll %.0f), Last %d %%'%(v['maf_kgh_01']/10,v['maf_mg'],m,v['load']))
    f=v['maf_mg']*100//cfg.air_ref_mg
    check('  Last = Fuellung in Prozent von air_ref_mg',v['load']==f,'%d / %d'%(v['load'],f))
cfg,e=start(6000,1015); v=e.live()
check('Grosse Last ohne Saettigung (ueber 1389 mg)',v['maf_mg']>1389 and v['load']>230 and not v['hfm_fail'],'%d mg, %d %%, %.0f kg/h'%(v['maf_mg'],v['load'],v['maf_kgh_01']/10))
# Einspritzzeit: proportional zur Masse, unabhaengig von MAP und Ansaugluft
def pw(**kw):
    cfg,e=start(**kw); v=e.live(); return v['pw_us'],v['maf_mg'],cfg
p,m,cfg=pw(rpm=3000,raw=560)
p2,m2,_=pw(rpm=3000,raw=700)
steig=(p2-p)/(m2-m); soll=cfg.req_fuel_us/cfg.air_ref_mg/2      # ohne Nockengeber: je Umdrehung die halbe Menge
check('Einspritzzeit steigt mit der Masse wie req_fuel/air_ref',abs(steig-soll)/soll<0.02,'%.2f us/mg je Puls (Soll %.2f)'%(steig,soll))
check('MAP ohne Einfluss',pw(rpm=3000,raw=560,mapk=180)[0]==p)
check('Ansauglufttemperatur ohne Einfluss',pw(rpm=3000,raw=560,iat=60)[0]==p)
def c90(k): k.hfm_corr=sim.mkmap(lambda r,l: 90)
p9=pw(rpm=3000,raw=560,mod=c90)[0]; netto=p-882
check('Korrekturkennfeld 90 %',abs((p-p9)-0.1*netto)<0.02*netto,'%d -> %d us'%(p,p9))
def ve0(k): k.ve=sim.mkmap(lambda r,l: 10)
check('VE-Kennfeld ohne Einfluss',pw(rpm=3000,raw=560,mod=ve0)[0]==p)
def n8(k): k.hfm_ncyl=8
check('hfm_ncyl 8 (zwei Zylinder je Ausgang): halbe Masse',abs(pw(rpm=3000,raw=560,mod=n8)[1]-m/2)<=2)
# Andere Betriebsarten unveraendert
a=pw(rpm=3000,raw=560,mode=0); b=pw(rpm=3000,raw=900,mode=0)
check('MAP-Betrieb: HFM-Signal ohne Einfluss',a[0]==b[0])
cfg,e=start(3000,0,mode=0); v=e.live()
check('MAP-Betrieb ohne HFM: kein Fehler, Last = MAP',not v['hfm_fail'] and v['load']==60)
# Zuendung: Last auf der Achse ist die Fuellung
def adv_l(k): k.adv=sim.mkmap(lambda r,l: 30 if l<80 else 12,sim.ZMap); k.adv_clt=sim.curve([(0,0),(100,0)])
cfg,e=start(2000,360,mod=adv_l); v=e.live(); cfg2,e2=start(2000,620,mod=adv_l); v2=e2.live()
check('Zuendkennfeld folgt der HFM-Last',v['load']<80<=v2['load'] and v['adv_01']==300 and v2['adv_01']==120,'%d %% -> %.0f Grad, %d %% -> %.0f Grad'%(v['load'],v['adv_01']/10,v2['load'],v2['adv_01']/10))
# anderer Sensor
ANDERE=K.KURVE['0280218019']
def serie(k): k.hfm_curve[:]=ANDERE
cfg,e=start(3000,560,mod=serie); v=e.live()
check('Kennlinie eines anderen Sensors waehlbar',abs(v['maf_kgh_01']/10-kgh(560,ANDERE))<1,'%.1f kg/h (Vorgabe bei gleichem Signal %.1f)'%(v['maf_kgh_01']/10,kgh(560)))
# Fehlerfaelle
def fehler(name,raw,rpm=2500,tps=20):
    cfg,e=start(rpm,560); T.set_an(cfg,cfg.ch_hfm,raw); L.sim_go(100); a=e.live()
    L.sim_go(700); b=e.live()
    check(name+': Fehler erkannt, Ersatzlast, Motor laeuft',b['hfm_fail']==1 and b['load']>0 and b['pw_us']>1000 and b['sync']==2,'Ersatz %d %%, %d us'%(b['load'],b['pw_us']))
    return cfg,e,a
cfg,e,a=fehler('Kurzschluss Masse',0)
check('  in den ersten 100 ms: letzter Wert gehalten',not a['hfm_fail'] and abs(a['maf_kgh_01']/10-kgh(560))<1)
T.set_an(cfg,cfg.ch_hfm,560); L.sim_go(300)
check('  bleibt gespeichert, auch wenn das Signal wiederkommt',e.live()['hfm_fail']==1)
fehler('Kurzschluss 5 V',1023)
fehler('Signal steht auf 1 V (keine Versorgung)',205)
def bei(rpm,fail):
    cfg,e=start(rpm,0 if fail else 560,warte=900); v=e.live(); return v
g,h=bei(3500,True),bei(3500,False); i=bei(2500,True)
check('Bei Fehler Drehzahlgrenze 3000/min',g['flags']&4 and g['pw_us']==0 and not h['flags']&4 and not i['flags']&4)
def bo(k): k.boost_out=sim.OUT['X4_4']; k.boost_cut_kpa=220; k.boost_tps_min=10
cfg,e=start(2500,560,tps=80,mapk=110,mod=bo); d0=e.live()['boost_pm']; T.set_an(cfg,cfg.ch_hfm,0); L.sim_go(600); d1=e.live()['boost_pm']
check('Bei Fehler Ladedruckventil stromlos',d0>0 and d1==0,'%d -> %d Promille'%(d0,d1))
cfg,e=start(0,205,warte=1500)
check('Motor steht, Ruhesignal: kein Fehler',not e.live()['hfm_fail'])
# Verstellen
def versuch(f):
    try: f(); return ''
    except RuntimeError as x: return str(x)
cfg,e=start(3000,560); e.info()
def w(name,val):
    f=getattr(sim.Cfg,name); e.write(f.offset,int(val).to_bytes(f.size,'little'))
p0=e.live()['pw_us']; w('air_ref_mg',1190); L.sim_go(100); p1=e.live()['pw_us']
check('air_ref_mg im Lauf verstellbar',0.45<(p1-882)/(p0-882)<0.55,'%d -> %d us'%(p0,p1))
alt=bytes(cfg); m=versuch(lambda:w('air_ref_mg',20)); check('Grenze air_ref_mg',bool(m) and bytes(cfg)==alt,m)
alt=bytes(cfg); m=versuch(lambda:e.write(sim.Cfg.hfm_curve.offset,bytes(64))); check('Kennlinie bei laufendem Motor gesperrt',bool(m) and bytes(cfg)==alt,m)
alt=bytes(cfg); m=versuch(lambda:w('ch_hfm',3)); check('Kanal nur mit Flashen',bool(m) and bytes(cfg)==alt,m)
w('load_mode',0); L.sim_go(50); v=e.live(); w('load_mode',2); L.sim_go(50)
check('Umschalten MAP/HFM im Lauf',v['load']==60 and e.live()['load']!=60)
def etc(k): k.etc_on=1
cfg,e=start(3000,560,mod=etc); e.info(); w('air_ref_mg',700)
check('E-Gas ein: HFM-Werte bei laufendem Motor verstellbar',cfg.air_ref_mg==700)
cfg,e=start(0,205); e.info()
e.write(sim.Cfg.hfm_curve.offset,bytes((C.c_uint16*256)(*ANDERE)))
check('Kennlinie bei stehendem Motor schreibbar (512 Byte)',list(cfg.hfm_curve)==ANDERE)
print('GESAMT', 'ok' if ok else 'FEHL')
