"""Einspritzberechnung, Momentenreduzierung, Nachkatsonden. Nur Modell; Geber vorgegeben."""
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

lam=L.sim_lam
CJD=(C.c_uint8*2).in_dll(L,'sim_cj_diag'); CJX=(C.c_uint8*2).in_dll(L,'sim_cj_dead')
def ri_counts(ohm): return min(range(61,1020),key=lambda c:abs(10000*(4*c-241)/(63426-(4*c-241))-ohm))
def an(ch,v): T.set_an(cfg,ch,v)
L.sim_ee_reset(0xFF)
def pulse(ms=300): return zaehle(ms)[1]

# Ansaugluft-Zuendkorrektur
def iat(c): c.iat_adv=sim.curve([(30,0),(60,-60),(90,-120)])
cfg,e=fest(3000,mod=iat); a0=e.live()['adv_01']; T.apply(cfg,80,90,80,60); L.sim_go(500); a1=e.live()['adv_01']
L.sim_ee_reset(0xFF)
def pulse(ms=300): return zaehle(ms)[1]

# Einspritzberechnung
def pw(mod=None,**kw):
    global cfg
    cfg,e=fest(3000,mod=mod,**kw); L.sim_go(200); return e.live()
def duese(c): c.inj_flow=440; c.sys_kpa=300; c.stoich=1440; c.fuel_dens=745; c.disp_ccm=1998
luft=1998*1189/4000; soll=luft/14.4/(440*745/60e6)
v=pw(duese); check('Einspritzzeit aus Duese, Stoechiometrie, Hubraum',abs(v['req_us']-soll)<=soll*.005,'%d us, Soll %.0f'%(v['req_us'],soll))
p0=v['pw_us']
def e85(c): duese(c); c.stoich=980; c.fuel_dens=780
v=pw(e85); s=soll*14.4/9.8*745/780; check('E85: mehr Menge nach Stoechiometrie und Dichte',abs(v['req_us']-s)<=s*.005,'%d us, Soll %.0f'%(v['req_us'],s))
def druck(c): duese(c); c.sys_kpa=350
v=pw(druck); s=soll*(300/350)**.5; check('3,5 statt 3,0 bar: kuerzer (Wurzel)',abs(v['req_us']-s)<=s*.015,'%d us, Soll %.0f'%(v['req_us'],s))
def leiste(c): duese(c); c.sys_fix=1
v=pw(leiste,mapk=200); s=soll*(300/200)**.5; check('Fester Leistendruck, 1 bar Ladedruck: laenger',abs(v['req_us']-s)<=s*.015,'%d us, Soll %.0f'%(v['req_us'],s))
v=pw(None); check('Ohne Duesenwert: req_fuel_us wie bisher',v['req_us']==16200,'%d'%v['req_us'])
def lf(c): duese(c); c.lam_fuel=1; sim.lam_konstant(c,850)
v=pw(lf); d=sim.config().dead_vbat; tot=1100 if False else None
T0=pw(duese); totzeit=900-200*0.6/1.5
r=(v['pw_us']-totzeit)/(T0['pw_us']-totzeit); check('lam_fuel: Lambda 0,85 gibt 1/0,85 Menge',abs(r-1/0.85)<0.03,'Faktor %.3f'%r)

# Momentenreduzierung
def mom(mode,extra=None):
    def m(c):
        can(c,[(0x220,[(0,'u16le','tqred')])]); c.tq_on=1; c.tq_req=mode; c.tq_max_ms=1500
        if extra: extra(c)
    return m
def stand(mode,wert,extra=None,ms=400):
    global cfg
    cfg,e=fest(3000,mod=mom(mode,extra),warte=1); lauf(400,(0x220,le(0))) if mode==1 else lauf(400,(0x220,le(2000)))
    a=e.live(); lauf(ms,(0x220,le(wert))); return a,e.live(),e
a,b,e=stand(1,0); check('Keine Anforderung: kein Eingriff',a['tq_ret_01']==0 and a['moment_nm']>100,'%d Nm, %d %%'%(a['moment_nm'],a['moment_pct']))
a,b,e=stand(1,20); r=b['moment_nm']/a['moment_nm']
check('20 % Reduzierung: Zuendung zurueck, Moment etwa 80 %',b['tq_ret_01']>0 and a['adv_01']-b['adv_01']==b['tq_ret_01'] and .72<r<=.81 and pulse()>0,'%.1f Grad, %.0f %%'%(b['tq_ret_01']/10,100*r))
a,b,e=stand(1,80); check('80 % ohne Funkenschnitt: Zuendung am Anschlag',b['tq_ret_01']==250 and b['scut_pct']==0,'%.0f Grad, Rest %d %%'%(b['tq_ret_01']/10,b['moment_pct']))
def cut(c): c.tq_cut=1
a,b,e=stand(1,80,cut); r=b['moment_nm']/a['moment_nm']; check('  mit Funkenschnitt: etwa 20 % Rest',b['scut_pct']>40 and r<.25,'Schnitt %d %%, Rest %.0f %%'%(b['scut_pct'],100*r))
a,b,e=stand(2,130); check('Obergrenze 130 Nm',b['moment_nm']<=130 and b['moment_nm']>=115,'%d -> %d Nm'%(a['moment_nm'],b['moment_nm']))
a,b,e=stand(1,30,ms=2200); check('Haengende Anforderung endet nach tq_max_ms',b['tq_ret_01']==0,'%d'%b['tq_ret_01'])
lauf(300,(0x220,le(0))); lauf(300,(0x220,le(30))); check('  neue Anforderung wirkt wieder',e.live()['tq_ret_01']>0)
L.sim_go(900); check('CAN-Ausfall: kein Eingriff',e.live()['tq_ret_01']==0)

# Nachkatsonden
def nk(c): c.lam_on=1; c.lam_ctl=1; c.lam_pre_s=5; c.lam_min_clt=40; c.nk_on=1; c.nk_ctl=1; c.nk_pre_s=5
def v2a(mv): return mv*1023/5000
def nkstart(mv,ms=30000):
    global cfg
    for i in range(2): CJD[i]=0xFF; CJX[i]=0
    cfg,e=fest(3000,mod=nk,mapk=60,warte=1); an(cfg.ch_lam[0],307); an(cfg.ch_ri[0],1000); an(56,v2a(450)); L.sim_go(2000); global vor; vor=e.live(); L.sim_go(3600)
    an(cfg.ch_ri[0],ri_counts(80)); an(cfg.ch_lam[0],305); L.sim_go(2000); a=e.live(); an(56,v2a(mv)); L.sim_go(ms); return a,e
a,e=nkstart(200); v=e.live()
check('Vorheizen, dann Heizen',vor['nk1_status']&3==1 and v['nk1_status']&3==2,'%d -> %d'%(vor['nk1_status'],v['nk1_status']))
check('Spannung und betriebsbereit',abs(v['nk1_mv']-200)<=5 and v['nk1_status']&8,'%d mV'%v['nk1_mv'])
check('Hinten mager: Sollwert fetter, begrenzt',v['nk1_trim_pm']==-30 and v['lam1_corr_pm']>0,'Trim %d, Korrektur %d'%(v['nk1_trim_pm'],v['lam1_corr_pm']))
a,e=nkstart(850); v=e.live(); check('Hinten fett: Sollwert magerer',v['nk1_trim_pm']==30 and v['lam1_corr_pm']<0,'Trim %d'%v['nk1_trim_pm'])
a,e=nkstart(450); v=e.live(); check('Ruhespannung: nicht bereit, kein Trim',not v['nk1_status']&8 and v['nk1_trim_pm']==0)
a,e=nkstart(1500,6000); v=e.live(); check('Ueber 1,2 V: Fehler, kein Trim',v['nk1_status']>>4==1 and v['nk1_trim_pm']==0 and v['fehler_bits']&(1<<18),'%d'%v['nk1_status'])
def nix(c): pass
cfg,e=fest(3000,warte=1); L.sim_go(600); v=e.live(); check('Ab Werk kein Eingriff',v['tq_ret_01']==0 and v['nk1_status']==0 and v['moment_nm']==0)

# K-Line
cfg,e=fest(3000,warte=600)
def geht(n,v):            # das Modell ist little-endian, das Geraet nicht
    off,t=cal.field(n)
    try: e.write(off,int(v).to_bytes(C.sizeof(t),'little')); return True
    except Exception: return False
check('Neue Werte schreibbar, Unsinn abgewiesen',geht('inj_flow',550) and geht('stoich',980) and not geht('stoich',100) and geht('tq_req',1) and geht('nk_target_mv',600) and not geht('nk_on',2))
print('GESAMT:', 'ok' if ok else 'FEHLER')
