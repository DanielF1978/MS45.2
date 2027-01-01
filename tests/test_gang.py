"""Gang, Ladedruck je Gang, Kennfeldumschaltung, Traktionskontrolle, Flex Fuel, Anti-Lag. Nur Modell,
Drehzahl vorgegeben."""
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

# Gang
UE=(1300,780,540,420,340,0)
def gg(c): can(c,[VSS]); c.gear_rpm[:]=UE
cfg,e=fest(3900,mod=gg); lauf(400,(0x1F0,le(30))); v=e.live()
check('Gang aus Drehzahl und Geschwindigkeit (130/kmh: 1.)',v['gang']==1 and v['rpm_je_kmh_01']==1300,'%d, %d'%(v['gang'],v['rpm_je_kmh_01']))
lauf(400,(0x1F0,le(72))); v=e.live(); check('  3. Gang bei 72 km/h',v['gang']==3,str(v['gang']))
lauf(400,(0x1F0,le(60))); v=e.live(); check('  dazwischen (Kupplung): unbekannt',v['gang']==0,str(v['gang']))
cfg,e=fest(3900,mod=lambda c:can(c,[GEAR])); lauf(400,(0x202,[4])); check('Gang direkt ueber CAN',e.live()['gang']==4)
def g78(c): can(c,[VSS]); c.gear_rpm[:]=UE[:5]+(280,); c.gear_rpm78[:]=(220,170)
cfg,e=fest(2200,mod=g78)
for kmh,soll in ((100,7),(129,8)):
    lauf(400,(0x1F0,le(kmh))); check('  %d. Gang aus Drehzahl und Geschwindigkeit'%soll,e.live()['gang']==soll,str(e.live()['gang']))

# Ladedruck je Gang
def ld(c):
    gg(c); c.boost_out=7; c.boost_cut_kpa=240; c.boost_tps_min=50; c.boost_target=sim.curve([(0,200),(9000,200)])
    c.boost_gear[:]=(100,50,75,100,100,100,100); c.boost_gear78[:]=(60,40)
cfg,e=fest(3900,mod=ld,mapk=150)
for kmh,soll in ((30,150),(50,175),(72,200)):
    lauf(500,(0x1F0,le(kmh))); v=e.live()
    check('Ladedruck %d km/h, Gang %d: Soll %d kPa'%(kmh,v['gang'],soll),v['boost_kpa']==soll,str(v['boost_kpa']))
def ld78(c): ld(c); can(c,[GEAR])
cfg,e=fest(3900,mod=ld78,mapk=150)
for gang,soll in ((6,200),(7,160),(8,140),(9,200)):
    lauf(500,(0x202,[gang])); v=e.live()
    check('Ladedruck CAN-Gang %d: Soll %d kPa'%(gang,soll),v['gang']==(gang if gang<9 else 0) and v['boost_kpa']==soll,'Gang %d, %d kPa'%(v['gang'],v['boost_kpa']))

# Kennfeldumschaltung
def km(c):
    c.sw_map.src=sim.SW_CLUTCH; c.adv=sim.mkmap(lambda r,l:25,sim.ZMap); c.adv2=sim.mkmap(lambda r,l:15,sim.ZMap)
    c.map2_rev=5000; c.map2_boost=60; c.boost_out=7; c.boost_cut_kpa=240; c.boost_target=sim.curve([(0,200),(9000,200)])
cfg,e=fest(5500,mod=km); a=e.live(); press(); b=e.live(); f,i=anteil(cfg,5500,300)
check('Kennfeld 2: Zuendwinkel',a['adv_01']-b['adv_01']==100,'%.1f -> %.1f'%(a['adv_01']/10,b['adv_01']/10))
check('  Drehzahlgrenze und Ladedruck',b['modus']==1 and f<0.05 and i<0.05 and b['boost_kpa']==160,'%d kPa, Funken %.2f'%(b['boost_kpa'],f))
press(False); f,i=anteil(cfg,5500,300); check('  zurueck auf Kennfeld 1',f>0.95 and e.live()['adv_01']==a['adv_01'])

# Traktionskontrolle
def tc(c,front=0): can(c,[RAD]); c.tc_on=1; c.tc_front=front
cfg,e=fest(4500,mod=tc); lauf(300,(0x1F3,le(50,50,52,52))); v=e.live(); a0=v['adv_01']
check('TC: 4 % Schlupf, kein Eingriff',v['lim']==0 and v['tc_schlupf_pct']==4)
lauf(300,(0x1F3,le(50,50,58,58))); v=e.live()
check('16 % Schlupf: Winkel zurueck und Schnitt anteilig',v['lim']==16 and a0-v['adv_01']==60 and 28<=v['scut_pct']<=31,'-%.1f Grad, %d %%'%((a0-v['adv_01'])/10,v['scut_pct']))
lauf(300,(0x1F3,le(50,50,90,90))); v=e.live(); check('80 % Schlupf: Begrenzung auf Hoechstwerte',a0-v['adv_01']==150 and 78<=v['scut_pct']<=80)
L.sim_go(800); v=e.live(); check('Ausfall der Raddrehzahlen: kein Eingriff',v['lim']==0 and v['adv_01']==a0)
cfg,e=fest(4500,mod=lambda c:tc(c,1)); lauf(300,(0x1F3,le(60,60,50,50))); check('Frontantrieb',e.live()['lim']==16)
def tcs(c): tc(c); c.sw_tc.src=sim.SW_CLUTCH
cfg,e=fest(4500,mod=tcs); press(); lauf(300,(0x1F3,le(50,50,70,70))); v=e.live()
check('Schalter "TC aus"',v['lim']==0 and v['tc_schlupf_pct']==40)

# Flex Fuel
def ff(c,src=1):
    can(c,[ETH]); c.ff_src=src; c.ff_adv=sim.curve([(0,50),(300,50)])
def pw(v): return v['pw_us']
cfg,e=fest(3000,mod=lambda c:can(c,[ETH])); lauf(300,(0x201,[85])); v0=e.live()
check('Ab Werk aus: Ethanol ohne Wirkung',v0['ethanol_pct']==0 and v0['boost_pct']==100)
tot=900
cfg,e=fest(3000,mod=ff); v=e.live()
check('Ohne Messwert: Ersatzanteil 30 %, kein Gewinn',v['ethanol_pct']==30 and v['eth_gewinn_pct']==0 and v['adv_01']==v0['adv_01'])
lauf(300,(0x201,[0])); a=e.live(); lauf(300,(0x201,[85])); b=e.live()
check('E85: Menge x1,52 sofort',1.40<(b['pw_us']-tot)/(a['pw_us']-tot)<1.62,'%d -> %d us'%(a['pw_us'],b['pw_us']))
check('  Zuendung steigt nur langsam',b['eth_gewinn_pct']<5 and b['adv_01']-a['adv_01']<=3,'nach 0,3 s: %d %%'%b['eth_gewinn_pct'])
lauf(18000,(0x201,[85])); c_=e.live()
check('  nach 18 s voll',c_['eth_gewinn_pct']==85 and c_['adv_01']-a['adv_01']==42,'%d %%, +%.1f Grad'%(c_['eth_gewinn_pct'],(c_['adv_01']-a['adv_01'])/10))
L.sim_go(800); d=e.live()
check('Sensorausfall: Menge bleibt, Gewinn sofort weg',d['ethanol_pct']==85 and d['eth_gewinn_pct']==0 and d['adv_01']==a['adv_01'])
def ffa(c): ff(c,2); c.ch_sw[0]=0x80+59
cfg,e=fest(3000,mod=ffa); T.set_an(cfg,cfg.ch_sw[0],512); L.sim_go(100); v=e.live()
check('Analogsensor 2,5 V = 50 %',49<=v['ethanol_pct']<=51,str(v['ethanol_pct']))
T.set_an(cfg,cfg.ch_sw[0],0); L.sim_go(100); w=e.live()
check('  Leitung ab: letzter Wert, kein Gewinn',w['ethanol_pct']==v['ethanol_pct'] and w['eth_gewinn_pct']==0)

# Anti-Lag
def al(c): can(c,[EGT]); c.sw_als.src=sim.SW_CLUTCH; c.dfco_rpm=1500; c.dfco_tps=3; c.idle_out=7; c.als_max_ms=1500; c.als_pause_ms=2000
cfg,e=fest(4000,mod=al,tps=0); lauf(200,(0x200,le(600))); a=e.live()
check('Ohne Schalter: Schubabschaltung',a['pw_us']==0 and a['modus']==0)
pin(0x800,True); lauf(300,(0x200,le(600))); b=e.live()
check('Anti-Lag: Menge, spaeter Winkel, Luft, Schnitt',b['modus']==2 and b['pw_us']>1000 and b['adv_01']==-150 and b['idle_pm']==600 and 28<=b['scut_pct']<=30,
      '%d us, %.0f Grad, Luft %d, Schnitt %d %%'%(b['pw_us'],b['adv_01']/10,b['idle_pm'],b['scut_pct']))
rx(0x200,le(600)); f,i=anteil(cfg,4000,300); check('  etwa 70 % Funken, alle Pulse',0.6<f<0.8 and i>0.95,'%.2f / %.2f'%(f,i))
lauf(1000,(0x200,le(600))); c_=e.live(); check('Nach als_max_ms: Pause',c_['modus']==0 and c_['pw_us']==0)
lauf(2100,(0x200,le(600))); check('  danach wieder',e.live()['modus']==2)
lauf(200,(0x200,le(950))); check('Abgas 950 Grad: aus',e.live()['modus']==0)
lauf(200,(0x200,le(600))); L.sim_go(700); check('Ohne Abgastemperatur: aus',e.live()['modus']==0)
def al2(c): al(c); c.als_egt_max=0
cfg,e=fest(4000,mod=al2,tps=0); press(); check('als_egt_max = 0: ohne EGT erlaubt',e.live()['modus']==2)
cfg,e=fest(4000,mod=al2,tps=40); press(); check('Gas offen: aus',e.live()['modus']==0)
cfg,e=fest(2000,mod=al2,tps=0); press(); check('Unter als_rpm_min: aus',e.live()['modus']==0)

# K-Line
cfg,e=fest(3000)
def nein(name,b):
    try: e.write(cal.field(name)[0],b); return False
    except RuntimeError: return True
e.write(cal.field('tc_slip')[0],b'\x0c')
check('Neue Werte schreibbar, Unsinn abgewiesen',nein('als_cut',b'\x64') and nein('ff_src',b'\x09') and nein('gear_tol',b'\x32'))
print('GESAMT:','ok' if ok else 'FEHLER')
