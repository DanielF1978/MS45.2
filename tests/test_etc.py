"""E-Gas gegen ein Klappenmodell (Feder, Traegheit, Reibung, Anschlaege). Keine echte Klappe."""
import ctypes as C, struct, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_kill.argtypes=[D]; L.sim_go.argtypes=[D]; L.sim_time.restype=D; L.sim_th_pos.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-52s %s'%('ok' if cond else 'FEHL',name,text))
FAULT,TARGET,POS,DUTY,PEDAL,DFCO,LIMIT,ACTIVE=range(8)
e=L.sim_etc
def pedal(cfg,p,p2=None):
    for ch,a0,a1,v in ((cfg.ch_pps1,cfg.pps1_adc0,cfg.pps1_adc100,p),(cfg.ch_pps2,cfg.pps2_adc0,cfg.pps2_adc100,p if p2 is None else p2)):
        T.set_an(cfg,ch,a0+(a1-a0)*v/100)
def brake(on): L.sim_mios_set(0x7E,0x8000 if on else 0)
def start(pts=((0,0),),**kw):
    cfg=sim.config(); cfg.ase_ms=0; cfg.etc_on=1; cfg.idle_mode=0; cfg.idle_duty=sim.curve([(0,0)])   # ohne Leerlaufluft
    for k,v in kw.items(): setattr(cfg,k,v)
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); start.keep=(t,r,cfg)
    L.sim_reset(t,r,len(pts),0,0,1); T.apply(cfg,0,60); pedal(cfg,0)
    T.set_an(cfg,cfg.ch_tps2,cfg.tps2_adc0); L.sim_begin(C.byref(cfg)); return cfg
def kl15(cfg,v): T.set_an(cfg,cfg.ch_kl15,v*1000*1023/cfg.vbat_mv1023)
enable=lambda:bool(L.sim_mpio()&0x1000)
duty=lambda:0 if not L.sim_mios(0x10) else 1-L.sim_mios(0x12)/L.sim_mios(0x10)
def step(cfg,p,ms=600):
    pedal(cfg,p); trace=[]
    for i in range(ms//2): L.sim_go(2); trace.append(L.sim_th_pos())
    return trace
def want(cfg,p):
    c=cfg.etc_pedal
    return T.interp([(c.x[i],c.y[i]) for i in range(8)],p)
def settle(tr,w):
    t=len(tr)
    while t and abs(tr[t-1]-w)<=2: t-=1
    return t*2

# 1 Gaszug
cfg=start(etc_on=0); pedal(cfg,80); L.sim_go(500)
check('Gaszug: Endstufe gesperrt, kein Tastgrad',not enable() and duty()<0.001 and not e(FAULT))
# 2 Sprungantworten
def sprung(name,**kw):
    cfg=start(**kw)
    if kw.get('etc_dir_inv'): L.sim_th(0,1)
    L.sim_go(500); last=L.sim_th_pos()
    for p in (25,50,100,40,10,0,60,0):
        w=want(cfg,p); tr=step(cfg,p)
        over=max(0,max(tr)-w) if w>last else max(0,w-min(tr))
        check('%sPedal %3d %% -> Klappe %3.0f %%'%(name,p,w),abs(tr[-1]-w)<2.5 and settle(tr,w)<=450 and over<8 and not e(FAULT),
              'ist %5.1f, eingeschwungen %3d ms, Ueberschwinger %.1f, Fehler %d'%(tr[-1],settle(tr,w),over,e(FAULT)))
        last=tr[-1]
    return cfg
sprung('')
sprung('Motor verpolt + etc_dir_inv: ',etc_dir_inv=1)
for v in (9.0,15.5):
    cfg=start(); T.set_an(cfg,cfg.ch_vbat,v*1000*1023/cfg.vbat_mv1023); L.sim_go(500); tr=step(cfg,60,800); w=want(cfg,60)
    check('%.1f V: Pedal 60 %%'%v,abs(tr[-1]-w)<2.5 and not e(FAULT),'ist %.1f, %d ms'%(tr[-1],settle(tr,w)))
# 3 Fehler
cfg=start(); L.sim_go(500); step(cfg,50)
pedal(cfg,50,90); L.sim_go(300)
check('Pedalgeber uneins: Gas = 0, Klappe zu, Endstufe an',e(FAULT)==1 and e(PEDAL)==0 and L.sim_th_pos()<3,'Fehler %d, Klappe %.1f'%(e(FAULT),L.sim_th_pos()))
pedal(cfg,50); L.sim_go(200); check('... bleibt bis Zuendung aus',e(FAULT)==1 and e(PEDAL)==0)
kl15(cfg,0); L.sim_go(400); kl15(cfg,13.8); L.sim_go(500)
check('... nach Zuendung aus/ein wieder frei',e(FAULT)==0 and abs(L.sim_th_pos()-want(cfg,50))<2.5,'Klappe %.1f'%L.sim_th_pos())
for name,ch,v in (('Pedalgeber 1 Kurzschluss 5 V','ch_pps1',1023),('Pedalgeber 2 offen','ch_pps2',0)):
    cfg=start(); L.sim_go(500); step(cfg,70); T.set_an(cfg,getattr(cfg,ch),v); L.sim_go(300)
    check(name+': Gas = 0',e(FAULT)&1 and L.sim_th_pos()<3,'Klappe %.1f'%L.sim_th_pos())
for name,v in (('Klappenpoti 2 offen',0),('Klappenpoti 2 haengt bei 30 %',None)):
    cfg=start(); L.sim_go(500); step(cfg,70)
    val=0 if v is not None else int(cfg.tps2_adc0+(cfg.tps2_adc100-cfg.tps2_adc0)*0.30)
    L.sim_th_pot2(val); L.sim_go(900)
    check(name+': Endstufe aus, Feder -> Notlauf',e(FAULT)&2 and not enable() and duty()<0.001 and abs(L.sim_th_pos()-7)<2,'Fehler %d, Klappe %.1f'%(e(FAULT),L.sim_th_pos()))
cfg=start(); L.sim_go(500); step(cfg,30); L.sim_th(1,0); pedal(cfg,80); t0=L.sim_time()
while enable() and L.sim_time()-t0<3e6: L.sim_go(5)
check('Klappe klemmt: Endstufe aus',e(FAULT)&4 and not enable(),'nach %.0f ms'%((L.sim_time()-t0)/1000))
cfg=start(); L.sim_th(0,1); L.sim_go(2000); step(cfg,40)
check('Motor verpolt ohne etc_dir_inv: Endstufe aus',e(FAULT)&4 and not enable(),'Klappe %.1f'%L.sim_th_pos())
cfg=start(tps_adc0=500,tps_adc100=520); L.sim_go(100)
check('Unbrauchbare Poti-Endwerte: Endstufe bleibt aus',e(FAULT)&8 and not enable())
# 4 Bremse, MU, Zuendung
cfg=start(); L.sim_go(500); step(cfg,60); brake(1); L.sim_go(400)
check('Bremse + Gas: Klappe zu',L.sim_th_pos()<3 and not e(FAULT),'Klappe %.1f'%L.sim_th_pos())
brake(0); L.sim_go(400); check('Bremse los: Klappe wieder da',abs(L.sim_th_pos()-want(cfg,60))<2.5)
L.sim_inhibit(1); L.sim_go(5); check('MU sperrt: Freigabe sofort weg',not enable() and duty()<0.001)
L.sim_inhibit(0); L.sim_go(500); check('MU frei: regelt wieder',enable() and abs(L.sim_th_pos()-want(cfg,60))<2.5 and not e(FAULT))
kl15(cfg,0); L.sim_go(900); check('Zuendung aus: Freigabe weg, Feder',not enable() and abs(L.sim_th_pos()-7)<2)
# 5 Zusammenspiel Motorkern (Gaspedal statt Klappenwinkel)
cfg=start(((0,3000),)); L.sim_go(800)
check('3000/min, Pedal 0: Schubabschaltung',e(DFCO)==1)
step(cfg,30,300); check('3000/min, Pedal 30 %: keine Schubabschaltung, keine Grenze',e(DFCO)==0 and e(LIMIT)==0)
pedal(cfg,30,80); L.sim_go(300); check('E-Gas-Fehler bei 3000/min: Grenze %d/min'%cfg.etc_limp_rpm,e(LIMIT)==1)
# 6 Leerlauf
cfg=start(((0,700),),idle_mode=1,idle_duty=sim.curve([(0,40)])); L.sim_go(3000)
idle=L.sim_io(7)/1000
check('Leerlaufregler oeffnet die Klappe (700 statt Soll)',e(TARGET)>0 and abs(L.sim_th_pos()-e(TARGET)/10)<2 and not e(FAULT),
      'Regler %.0f %%, Klappe %.1f %%'%(idle*100,L.sim_th_pos()))
# 7 K-Line: Messwerte und Schreibsperre
import tune
L.sim_sci_send.argtypes=[C.c_void_p,C.c_int]
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def versuch(k,feld,val):
    f=getattr(sim.Cfg,feld)
    try: k.write(f.offset,int(val).to_bytes(f.size,'little')); return 'angenommen'
    except RuntimeError as ex: return str(ex)
for rpm in (0,900):
    cfg=start(((0,rpm),)); L.sim_go(500); step(cfg,50); k=tune.Ecu(Draht()); v=k.live()
    if not rpm:
        check('Messwerte: Pedal, Soll, Ist, Rohwerte',abs(v['pedal_pm']-500)<=5 and abs(v['etc_pos_pm']-v['etc_target_pm'])<25 and v['etc_fault']==0 and v['etc_state']&2 and v['pps1_raw']==525,
              'Pedal %.1f %%, Soll %.1f, Ist %.1f, roh %d/%d/%d/%d'%(v['pedal_pm']/10,v['etc_target_pm']/10,v['etc_pos_pm']/10,v['tps1_raw'],v['tps2_raw'],v['pps1_raw'],v['pps2_raw']))
        m=versuch(k,'tps2_adc0',915); check('Motor steht: Poti-Endwert verstellbar',m=='angenommen',m)
        m=versuch(k,'etc_hold_duty',90); check('Grenze: Haltetastgrad 90 %','abgelehnt' in m,m)
        m=versuch(k,'etc_on',0); check('E-Gas/Gaszug nur mit Flashen','nicht im Lauf' in m,m)
    else:
        for feld in ('tps2_adc0','pps1_adc100','tps_adc0','etc_max_tps'):
            m=versuch(k,feld,500 if feld!='etc_max_tps' else 90); check('Motor laeuft: %s gesperrt'%feld,'nicht im Lauf' in m,m)
# 8 Software haengt
cfg=start(); L.sim_go(500); step(cfg,60); d0=duty(); L.sim_kill(L.sim_time()+10); L.sim_go(100)
print('Hinweis: Software steht -> Freigabe %s, Tastgrad bleibt %.0f %% bis zum Watchdog-Reset'%('an' if enable() else 'aus',duty()*100))
print('GESAMT','ok' if ok else 'FEHLER')
