"""Breitband (CJ120) und Klopfen gegen Antwortmodelle. Sonde und Klopfsignal sind angenommen."""
import ctypes as C, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-52s %s'%('ok' if cond else 'FEHL',name,text))
STATE,FAULT,LAMBDA,RI,VEFF,CORR,OFS,READY=range(8)
RET,KNOCKS,KFAULT,LEVEL,TRIM,PW,SYNC=range(7)
lam=L.sim_lam
def knk(w,i=0): return L.sim_knk(w,i)
PRE,RAMP,CTRL,LHF=1,2,3,4
CJD=(C.c_uint8*2).in_dll(L,'sim_cj_diag'); CJX=(C.c_uint8*2).in_dll(L,'sim_cj_dead'); CJI=(C.c_uint8*2).in_dll(L,'sim_cj_init')
TX=(C.c_uint8*5).in_dll(L,'sim_knk_tx')
def ri_counts(ohm): return min(range(61,1020),key=lambda c:abs(10000*(4*c-241)/(63426-(4*c-241))-ohm))
def an(cfg,i,name,v): T.set_an(cfg,getattr(cfg,name)[i],v)
def start(rpm=2500,kpa=60,**kw):
    cfg=sim.config(); cfg.ase_ms=0
    for k,v in kw.items(): setattr(cfg,k,v)
    t=(D*1)(0); r=(D*1)(rpm); start.keep=(t,r,cfg)
    for i in range(2): CJD[i]=0xFF; CJX[i]=0; CJI[i]=0
    L.sim_reset(t,r,1,0,0,1); T.apply(cfg,20,kpa,80,20,13.8)
    for i in range(2): an(cfg,i,'ch_lam',307); an(cfg,i,'ch_ri',1000)
    T.set_an(cfg,cfg.ch_knk,0)
    L.sim_begin(C.byref(cfg)); return cfg
def mpio(): return L.sim_mpio(), L.sim_mpio_ddr()

# 1 ausgeschaltet
cfg=start(); L.sim_go(500)
check('Breitband/Klopfen aus: keine Telegramme, kein Fenster',CJI[0]==0 and not (mpio()[1]&0x2200) and C.c_uint32.in_dll(L,'sim_knk_n').value==0)
# 2 Aufheizen
def warm(cfg,banks=2,ri=80):
    for i in range(banks): an(cfg,i,'ch_ri',ri_counts(ri))
cfg=start(lam_on=2,lam_pre_s=5); an(cfg,0,'ch_lam',315); L.sim_go(600)
check('Start: Chip Selects Ausgang und inaktiv, INIT 0x89',mpio()[0]&0x2200==0x2200 and mpio()[1]&0x2200==0x2200 and CJI[0]==CJI[1]==0x89,
      'INIT %02x/%02x, Offset %d/%d'%(CJI[0],CJI[1],lam(0,OFS),lam(1,OFS)))
check('Offsetabgleich: Bank 1 +8 Schritte',lam(0,OFS)==8 and lam(1,OFS)==0)
an(cfg,0,'ch_lam',305)
check('Vorheizen mit 2 V, kein Messwert',lam(0,STATE)==PRE and lam(0,VEFF)==2000 and lam(0,LAMBDA)==0)
L.sim_go(5000); v0=lam(0,VEFF); L.sim_go(2000); v1=lam(0,VEFF)
check('Rampe ab 8,5 V mit 0,4 V/s',lam(0,STATE)==RAMP and 8500<=v0<9500 and abs((v1-v0)-800)<=20,'%.2f V -> %.2f V'%(v0/1000,v1/1000))
warm(cfg); L.sim_go(100)
check('Sonde warm: Regelung, bereit',lam(0,STATE)==CTRL and lam(1,STATE)==CTRL and lam(0,READY),'Ri %d Ohm'%lam(0,RI))
an(cfg,0,'ch_lam',313); an(cfg,1,'ch_lam',351); L.sim_go(100)
check('Lambda 1,006 und 1,112 nach Datenblatt',abs(lam(0,LAMBDA)-1006)<=3 and abs(lam(1,LAMBDA)-1112)<=4,'%.3f / %.3f'%(lam(0,LAMBDA)/1000,lam(1,LAMBDA)/1000))
warm(cfg,ri=117); L.sim_go(2000); hot=lam(0,VEFF); warm(cfg,ri=57); L.sim_go(4000)
check('Heizregler: kalt mehr, heiss weniger Spannung',hot>10500 and lam(0,VEFF)<9500,'%.1f V / %.1f V'%(hot/1000,lam(0,VEFF)/1000))
# 3 Gemischregelung
cfg=start(lam_on=2,lam_pre_s=5,lam_ctl=1,lam_bank2=0x0C); L.sim_go(5600); warm(cfg); an(cfg,0,'ch_lam',351); an(cfg,1,'ch_lam',258); L.sim_go(1000)
base=knk(PW); a,b=lam(0,CORR),lam(1,CORR)
check('mager -> anfetten, fett -> abmagern, je Bank',a>0 and b<0 and all(abs(knk(TRIM,z)-w)<=2 for z,w in ((0,a),(1,a),(2,b),(3,b))),
      'Bank 1 %+.1f %%, Bank 2 %+.1f %%'%(a/10,b/10))
L.sim_go(30000); check('Korrektur begrenzt auf 15 %',lam(0,CORR)==150 and lam(1,CORR)==-150)
# 4 Fehler
cfg=start(lam_on=2,lam_pre_s=5,lam_ctl=1); L.sim_go(5600); warm(cfg); L.sim_go(200)
CJX[1]=1; L.sim_go(300)
check('Baustein 2 stumm: nur Bank 2 aus',lam(1,STATE)==LHF and lam(1,FAULT)&1 and lam(1,VEFF)==0 and lam(1,CORR)==0 and lam(0,STATE)==CTRL)
CJD[0]=0xFE; L.sim_go(800); check('Leitungsfehler: Heizung aus, kein Messwert',lam(0,FAULT)&2 and lam(0,VEFF)==0 and lam(0,LAMBDA)==0)
cfg=start(lam_on=1,lam_pre_s=5); L.sim_go(47000)
check('wird nicht warm: nach 40 s Rampe aus',lam(0,STATE)==LHF and lam(0,FAULT)&4 and lam(0,VEFF)==0)
cfg=start(lam_on=1,lam_pre_s=5); L.sim_go(5600); warm(cfg,1); L.sim_go(200); warm(cfg,1,30); L.sim_go(3000)
check('Ueberhitzt (Ri sehr klein): aus',lam(0,STATE)==LHF and lam(0,VEFF)==0,'Ri %d Ohm'%lam(0,RI))
cfg=start(0,lam_on=2); L.sim_go(3000); check('Motor steht: Heizung bleibt aus',lam(0,STATE)==0 and lam(0,VEFF)==0)

# 4b CJ125 statt CJ120 (lam_src 4). Kennung und zweites INIT-Register laut Bosch-Datenblatt CJ125
CJT=(C.c_uint8*2).in_dll(L,'sim_cj_typ'); CJ2=(C.c_uint8*2).in_dll(L,'sim_cj_init2')
def typ(a,b=None): CJT[0]=a; CJT[1]=b or a; CJ2[0]=CJ2[1]=0
typ(125); cfg=start(lam_on=2,lam_pre_s=5,lam_src=4); an(cfg,0,'ch_lam',315); L.sim_go(600)
check('CJ125: Start, INIT1 0x89, INIT2 0x10 (kein Referenzstrom)',CJI[0]==CJI[1]==0x89 and CJ2[0]==CJ2[1]==0x10 and lam(0,OFS)==8 and not lam(0,FAULT))
an(cfg,0,'ch_lam',313); an(cfg,1,'ch_lam',351); L.sim_go(5000); warm(cfg); L.sim_go(300)
check('CJ125: Regelung, Lambda 1,006 und 1,112, Ri 80 Ohm',lam(0,STATE)==lam(1,STATE)==CTRL and lam(0,READY) and abs(lam(0,LAMBDA)-1006)<=3 and abs(lam(1,LAMBDA)-1112)<=4 and abs(lam(0,RI)-80)<=2)
CJ2[0]=0; CJI[0]=0x89; L.sim_go(50); check('CJ125: Reset des Bausteins wird bemerkt, INIT2 neu gesetzt',CJ2[0]==0x10 and not lam(0,FAULT) and lam(0,READY))
CJX[1]=1; L.sim_go(300); check('CJ125: Baustein 2 stumm, nur Bank 2 aus',lam(1,FAULT)&1 and lam(1,VEFF)==0 and lam(0,STATE)==CTRL)
for name,src,ist in (('CJ125 gewaehlt, CJ120 bestueckt',4,120),('CJ120 gewaehlt, CJ125 bestueckt',0,125)):
    typ(ist); cfg=start(lam_on=2,lam_pre_s=5,lam_src=src,lam_ctl=1); L.sim_go(9000)
    check(name+': Fehler, Heizung und Pumpstrom aus',all(lam(i,FAULT)&16 and lam(i,STATE)==LHF and lam(i,VEFF)==0 and lam(i,LAMBDA)==0 and lam(i,CORR)==0 and CJI[i]==0xC9 for i in (0,1)),'Fehler %02x'%lam(0,FAULT))
typ(120,125); cfg=start(lam_on=2,lam_pre_s=5); L.sim_go(6000); warm(cfg); L.sim_go(300)
check('Gemischt bestueckt: nur die falsche Bank aus',lam(0,READY) and not lam(0,FAULT) and lam(1,FAULT)==16 and lam(1,VEFF)==0)
for src in (0,4):
    typ(120); cfg=start(lam_on=2,lam_pre_s=5,lam_src=src); CJX[0]=CJX[1]=1; L.sim_go(3000)
    check('Nichts bestueckt (MS45.0 ab Werk), lam_src %d: Heizung aus'%src,all(lam(i,FAULT)&1 and lam(i,VEFF)==0 for i in (0,1)))
typ(125); cfg=start(lam_on=1,lam_pre_s=5,lam_src=4); CJX[0]=1; L.sim_go(60); CJX[0]=0; L.sim_go(300)
check('CJ125: Kennung wird nachgeholt, wenn der erste Zugriff scheitert',not lam(0,FAULT) and CJ2[0]==0x10)
for ist,soll in ((120,16),(125,0)):
    typ(ist); cfg=start(0,lam_on=2,lam_src=4); L.sim_go(1500)
    check('Zuendung an, Motor steht, %d bestueckt: Kennung schon geprueft'%ist,all(lam(i,FAULT)&16==soll and lam(i,VEFF)==0 for i in (0,1)) and (soll or not lam(0,FAULT)))
typ(120)

# 5 Klopfen. Signal je Fenster: Grundpegel, auf Wunsch an einer OT-Lage lauter
def windows():
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    return [(e.us,e.angle,e.level) for e in ev if e.mod==0 and e.ch==15]
def drive(cfg,ms,loud=None,quiet=60,high=200):
    """loud = OT-Lage in Grad, deren Fenster klopfen"""
    t_end=L.sim_time()+ms*1000
    while L.sim_time()<t_end:
        n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
        i=n-1
        while i>=0 and not (ev[i].mod==0 and ev[i].ch==15): i-=1
        if i>=0 and ev[i].level==1:
            pos=(ev[i].angle-cfg.knk_start/10)%360
            d=min(abs(pos-loud),360-abs(pos-loud)) if loud is not None else 999
            T.set_an(cfg,cfg.ch_knk,(high if d<40 else quiet)*4)
        L.sim_go(0.3)
# Modellwinkel = Kurbelwinkel, OT Zyl 1 bei 0: Fensterbeginn minus knk_start = OT-Lage
cfg=start(3000,80,knk_on=1); L.sim_go(600)
w=windows(); up=[x for _,x,l in w if l==1]
lens=[w[i+1][1]-w[i][1] for i in range(len(w)-1) if w[i][2]==1 and w[i+1][2]==0][-20:]
gaps=[up[i+1]-up[i] for i in range(len(up)-9,len(up)-1)]
start_at=sorted(set(round(x%360) for x in up[-8:]))
check('Fenster: ab 12 Grad nach OT, 42 Grad lang, alle 180 Grad',len(lens)==20 and all(abs(x-42)<3 for x in lens) and all(abs(g-180)<3 for g in gaps)
      and all(min(abs(x-12),abs(x-192))<=2 for x in start_at),'Beginn %s, Laenge %.1f..%.1f Grad'%(start_at,min(lens),max(lens)))
check('SPI je Fenster: 40, Frequenz, Verstaerkung, Zeit, Kanal',TX[0]==0x40 and TX[1]==42 and TX[2]==0x80|34 and TX[3]&0xE0==0xC0 and TX[4]&0xFE==0xE0,
      ' '.join('%02x'%x for x in TX))
drive(cfg,800)
check('Ruhiger Lauf: keine Ruecknahme',knk(KNOCKS)==0 and all(knk(RET,i)==0 for i in range(6)) and knk(LEVEL)==60,'Pegel %d'%knk(LEVEL))
drive(cfg,300,loud=0)
r=[knk(RET,i) for i in range(6)]
hit=[i for i in range(6) if r[i]]
paar=hit==[0,3]
check('Klopfen an einer Lage: nur dieses Zylinderpaar',paar and max(r)<=cfg.knk_max and knk(KNOCKS)>0,'Ruecknahme je Zylinder %s (0,1 Grad)'%r)
drive(cfg,2000,loud=0)
check('Ruecknahme begrenzt auf 10 Grad',max(knk(RET,i) for i in range(6))==100)
drive(cfg,6000)
r2=max(knk(RET,i) for i in range(6)); check('Ruhe: Zuendwinkel kommt langsam zurueck',70<=r2<=90,'noch %d'%r2)
cfg=start(1000,80,knk_on=1); L.sim_go(600); drive(cfg,600,loud=0)
check('Unter 1500/min wird nicht gewertet',knk(KNOCKS)==0)
cfg=start(3000,80,knk_on=1); L.sim_go(600); drive(cfg,3500,quiet=0,high=0)
check('Kein Signal: Sensorfehler, pauschal 5 Grad zurueck',knk(KFAULT)==1 and all(knk(RET,i)==50 for i in range(4)))
# 6 Wirkung auf Zuendung und Einspritzung
def events(ch,t0):
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev'); on=None; out=[]
    for e in ev:
        if (e.mod,e.ch)!=ch or e.us<t0: continue
        if e.level: on=e
        elif on: out.append((on,e)); on=None
    return out
def spark(cfg,z):                      # Grad vor OT
    return [(cfg.cyl_tdc[z]/10-b.angle+180)%360-180 for a,b in events((1,cfg.ch_ign[z]),L.sim_time()-200000)]
cfg=start(3000,80,knk_on=1); L.sim_go(600); drive(cfg,300); a=[spark(cfg,z) for z in range(4)]
drive(cfg,500,loud=0); b=[spark(cfg,z) for z in range(4)]; r=[knk(RET,z)/10 for z in range(4)]
d=[sum(a[z])/len(a[z])-sum(b[z][-3:])/3 for z in range(4)]
check('Zuendwinkel folgt der Ruecknahme je Zylinder',all(abs(d[z]-r[z])<1.2 for z in range(4)) and r[0]>=4,
      'verstellt %s, Soll %s Grad'%([round(x,1) for x in d],r))
def inj(cfg,z):
    l=[b.us-a.us for a,b in events((0,cfg.ch_inj[z]),L.sim_time()-200000)]; return sum(l)/len(l)
cfg=start(lam_on=2,lam_pre_s=5,lam_ctl=1,lam_bank2=0x0C); L.sim_go(5600); warm(cfg); L.sim_go(300)
an(cfg,0,'ch_lam',247); an(cfg,1,'ch_lam',247); L.sim_go(500); a=[inj(cfg,z) for z in range(4)]; k0=(lam(0,CORR),lam(1,CORR),lam(0,LAMBDA),lam(1,LAMBDA),lam(1,STATE))
an(cfg,0,'ch_lam',351); L.sim_go(3000); b=[inj(cfg,z) for z in range(4)]; k=lam(0,CORR)
check('Einspritzzeit je Bank: mager laenger, fett kuerzer',b[0]-a[0]>100 and b[1]-a[1]>100 and b[2]-a[2]<-100 and b[3]-a[3]<-100
      and abs(b[0]-b[1])<15 and abs(b[2]-b[3])<15,'Korrektur %+.1f / %+.1f %%, Aenderung %s us'%(k/10,lam(1,CORR)/10,[round(y-x) for x,y in zip(a,b)]))
# 7 K-Line
import tune
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): x=(C.c_uint8*len(d))(*d); L.sim_sci_send(x,len(d))
    def _hole(self): x=(C.c_uint8*4096)(); n=L.sim_sci_recv(x); self.buf+=bytes(x[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
cfg=start(3000,80,knk_on=1,lam_on=2,lam_pre_s=5); T.set_an(cfg,cfg.ch_knk,240); L.sim_go(5600); warm(cfg); an(cfg,0,'ch_lam',351); T.set_an(cfg,cfg.ch_knk,240); drive(cfg,300); drive(cfg,400,loud=0); T.set_an(cfg,cfg.ch_knk,240); L.sim_go(100)
v=tune.Ecu(Draht()).live()
check('K-Line zeigt Lambda, Ri, Zustand, Ruecknahme',abs(v['lambda1_pm']-1112)<=4 and abs(v['ri1_ohm']-80)<=2 and v['lh1_state']==CTRL
      and v['kr1']==knk(RET,0) and v['knk_count']==knk(KNOCKS) and v['knk_fault']==0,
      'lambda %d, Ri %d, kr1 %d, Klopfen %d'%(v['lambda1_pm'],v['ri1_ohm'],v['kr1'],v['knk_count']))
print('GESAMT','ok' if ok else 'FEHLER')
