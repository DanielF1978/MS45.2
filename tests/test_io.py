"""Hauptrelais, Kraftstoffpumpe und Endstufentelegramme gegen das TPU-/Portpin-Modell."""
import ctypes as C, test_hw as T, sim
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D; L.sim_pin.argtypes=[C.c_int,C.c_int]
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-48s %s'%('ok' if cond else 'FEHL',name,text))
def start(pts=((0,0),),**kw):
    cfg=sim.config(); cfg.ase_ms=0
    for k,v in kw.items(): setattr(cfg,k,v)
    t=(D*len(pts))(*[p[0] for p in pts]); r=(D*len(pts))(*[p[1] for p in pts]); start.keep=(t,r,cfg)
    L.sim_reset(t,r,len(pts),0,0,1); T.apply(cfg,20,60); L.sim_begin(C.byref(cfg)); return cfg
def kl15(cfg,v): T.set_an(cfg,cfg.ch_kl15,v*1000*1023/cfg.vbat_mv1023)
now=lambda:L.sim_time()/1000
relay=lambda:not L.sim_mpio()&0x20          # low = ein
pump=lambda:not L.sim_pin(0,7)              # low = ein
def events(ab_ms=0,m=0,ch=7):
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    return [(e.us/1000,e.level) for e in ev if e.mod==m and e.ch==ch and e.us>=ab_ms*1000]
def atic():
    a=(C.c_uint8*4*8).in_dll(L,'sim_atic'); n=C.c_uint32.in_dll(L,'sim_atic_n').value
    return [tuple(a[(n-8+i)&7]) for i in range(8)], n

cfg=start(); kl15(cfg,0); start.cfg=cfg
cfg=start(); 
# Zuendung aus beim Start
L.sim_reset(*start.keep[:2],1,0,0,1); T.apply(cfg,20,60); kl15(cfg,0); L.sim_begin(C.byref(cfg)); L.sim_go(200)
check('Zuendung aus: Relais und Pumpe aus',not relay() and not pump() and L.sim_mpio_ddr()&0x8020==0x8020 and L.sim_mpio()&0x8000,
      'MPIO %04x DDR %04x'%(L.sim_mpio(),L.sim_mpio_ddr()))
t0=now(); kl15(cfg,13.8); L.sim_go(60)
on=[t for t,l in events(t0) if l==0]
check('Zuendung ein: Relais ein, Pumpe laeuft an',relay() and pump() and on, 'nach %.0f ms'%(on[0]-t0 if on else -1))
L.sim_go(2800); a=pump(); L.sim_go(500); b=pump()
off=[t for t,l in events(t0) if l==1]
check('Vorlauf 3 s, danach Pumpe aus (Motor steht)',a and not b and relay(),'Laufzeit %.0f ms'%(off[-1]-on[0]))
kl15(cfg,0); L.sim_go(700); a=relay(); L.sim_go(700)
check('Zuendung aus: Relais mit Nachlauf ab',a and not relay(),'')
fr,n=atic()
check('Endstufe: Telegramme, alle Ausgaenge aus',sorted(fr)==sorted([(0x20,0x20,0,0),(0x30,0x30,0,0),(0x40,0x40,0,0),(0x50,0x50,0,0),(0xA0,0xA0,0,0),(0x60,0x60,0,0),(0x90,0x90,0,0),(0xAA,0xAA,0xA0,0xA0)]) or
      all(f[:2] in [(0x20,0x20),(0x30,0x30),(0x40,0x40),(0x50,0x50),(0xA0,0xA0),(0x60,0x60),(0x90,0x90),(0xAA,0xAA)] for f in fr),'%d Rahmen, %s'%(n,' '.join('%02x%02x'%f[:2] for f in fr)))

# Motor laeuft, stirbt ab
cfg=start(((0,900),(5000,900),(5001,0))); L.sim_go(4500); a=pump(); L.sim_go(1500)
check('Motor laeuft: Pumpe bleibt an, steht: Pumpe aus',a and not pump(),'aus bei %.0f ms (Drehzahl weg ab 5000)'%events()[-1][0])
# Abschaltverlangen der MU
cfg=start(((0,900),)); L.sim_go(1000); L.sim_inhibit(1); L.sim_go(10)
check('Abschaltung (MU): Pumpe sofort aus',not pump() and relay())

# PWM
def pwm_mess(freq,duty,kpa=60,dur=2000):
    cfg=start(((0,900),),fp_pwm=1,fp_freq_hz=freq,fp_prime_ms=300)
    cfg.fp_duty=sim.curve([(30,duty),(260,duty)])
    L.sim_go(600); t0=now(); L.sim_go(dur)
    ev=events(t0); falls=[t for t,l in ev if l==0]
    per=[b-a for a,b in zip(falls,falls[1:])]
    ein=0; last=None
    for t,l in ev:
        if l==0: last=t
        elif last is not None and last<falls[-1]: ein+=t-last
    d=ein/(falls[-1]-falls[0])*100 if len(falls)>1 else None
    return per,d,falls
for f,d in ((20,50),(100,30),(200,75),(1,40),(500,90),(20,3)):
    per,m,_=pwm_mess(f,d,dur=max(2000,4000//f+1000))
    check('PWM %3d Hz %2d %%'%(f,d),per and abs(m-d)<1 and max(abs(p-1000/f) for p in per)<0.05*1000/f,
          'Periode %.3f..%.3f ms, gemessen %.2f %%'%(min(per,default=0),max(per,default=0),m or -1))
per,m,falls=pwm_mess(20,100); check('PWM 100 %: Dauerpegel ein',pump() and not falls)
per,m,falls=pwm_mess(20,0);   check('PWM   0 %: Dauerpegel aus',not pump() and not falls)
# Kennlinie ueber den Saugrohrdruck, Wechsel im Lauf
cfg=start(((0,900),),fp_pwm=1,fp_prime_ms=300); cfg.fp_duty=sim.curve([(40,40),(200,100)])
L.sim_go(600); d1=L.sim_io(3); T.apply(cfg,20,120); L.sim_go(500); d2=L.sim_io(3); T.apply(cfg,20,230); L.sim_go(500); d3=L.sim_io(3); p=pump()
T.apply(cfg,20,40); t0=now(); L.sim_go(500)
check('Kennlinie 60/120/230/40 kPa',55>=d1>=45 and 72>=d2>=67 and d3==100 and p and L.sim_io(3)<=42 and len(events(t0))>15,'%d/%d/%d/%d %%'%(d1,d2,d3,L.sim_io(3)))
kl15(cfg,0); L.sim_go(400); n0=len(events()); L.sim_go(400)
check('PWM endet mit Zuendung aus',not pump() and len(events())==n0)

# Pumpe an einem Schaltausgang, PWM-Ausgang bleibt frei
O=sim.OUT
for name,ch,byte,frame,bit in (('X4_20',0x1A,0,0x40,4),('X4_2',0x19,0,0x40,2),('X3_40',0x0A,1,0x40,4)):
    cfg=start(((0,900),),fp_out=O[name],fp_pwm=0); L.sim_go(100); fr,_=atic()
    on=[f for f in fr if f[0]&0xF0==0x40 and f[1]&0xF0==0x40]
    a=on and on[0][byte]==frame|bit and on[0][1-byte]==frame and not pump() and not events(5)
    L.sim_inhibit(1); L.sim_go(20); fr,_=atic(); off=[f for f in fr if f[0]==0x40 and f[1]==0x40]
    check('Pumpe an Schaltausgang 0x%02X ein/aus'%ch,a and off,'%02x%02x'%on[0][:2])

# Freie Ausgaenge: MIOS-Register. PULR = P*(1-Tastgrad), Takte wie im Treiber
def mios(o): return L.sim_mios(o)&0xFFFF
MPWM={'X4_4':0x88,'X3_21':0x90,'ISA_A':0x80,'ISA_B':0x98}
MDA={'VANOS0':(0xF8,1),'VANOS1':(0x70,1),'X2_1':(0xE8,1),'X2_2':(0xF0,1),'X2_6':(0xD8,0),'X2_12':(0xE0,0)}
def boost_cfg(out,freq=30,**kw):
    cfg=start(((0,3500),),boost_out=O[out],boost_freq_hz=freq,boost_cut_kpa=200,boost_tps_min=0,boost_kp=0,boost_ki=0,**kw)
    cfg.boost_target=sim.curve([(1000,160),(7000,160)]); cfg.boost_base=sim.curve([(1000,25),(7000,25)])
    T.apply(cfg,20,120); L.sim_go(500); return cfg
def freq_mpwm(o):
    cp=mios(o+6)&0xFF; return VT/(256-cp)/mios(o)
def vt():                                      # MCPSM: Teiler 0 heisst 16 (Freescale AN1778), Serie 0x8002
    r=mios(0x816); return 40e6/((r&15) or 16) if r&0x8000 else 0
start(((0,900),)); VT=vt(); check('MIOS-Grundtakt 20 MHz wie Serie',VT==20e6,'%.1f MHz'%(VT/1e6))
for name,o in MPWM.items():
    for f in (10,30,500):
        boost_cfg(name,f); P=mios(o); pl=mios(o+2); d=(P-pl)/P; scr=mios(o+6)
        check('MPWM %-6s %3d Hz 25 %%'%(name,f),abs(freq_mpwm(o)/f-1)<0.01 and abs(d-0.25)<0.002 and scr&0x0400 and bool(scr&0x0800)==(name=='ISA_A') and L.sim_io(4)==0,
              '%.2f Hz, %.1f %%, SCR %04x'%(freq_mpwm(o),d*100,scr))
for name,(o,inv) in MDA.items():
    for f,per in ((8,0x3FFF),(244,0x1FF)):
        boost_cfg(name,f); b=mios(o+2); scr=mios(o+6); d=b/per if inv else 1-b/per
        real=VT/(256-(mios(0xB6)&0xFF))/(per+1)
        check('MDASM %-6s %3.0f Hz 25 %%'%(name,f),abs(d-0.25)<0.01 and abs(real/f-1)<0.05 and bool(scr&0x0800)==bool(inv) and L.sim_io(4)==0,
              '%.2f Hz, B=%04x, SCR %04x'%(real,b,scr))
# Software-PWM ueber TPU (A3, A4 = X3_6, X3_7; A8 = X4_3)
for name,ch,low in (('X4_3',8,1),('X3_6',4,0),('X3_7',5,0),('X4_10',7,1)):
    extra={'fp_out':0} if name=='X4_10' else {}
    boost_cfg(name,30,**extra); t0=now(); L.sim_go(1000); ev=events(t0,0,ch)
    act=0 if low else 1; rise=[t for t,l in ev if l==act]
    ein=sum(min(b,rise[-1])-a for (a,l),(b,_) in zip(ev,ev[1:]) if l==act and a<rise[-1])
    per=[b-a for a,b in zip(rise,rise[1:])]; d=ein/(rise[-1]-rise[0]) if per else -1
    check('TPU  %-6s  30 Hz 25 %%'%name,per and abs(d-0.25)<0.01 and abs(max(per)-33.33)<1 and abs(min(per)-33.33)<1,
          'Periode %.2f ms, %.1f %%'%(sum(per)/len(per) if per else 0,d*100))
# Zylinderzuordnung: getauschte Kanaele laufen auf den gewaehlten TPU-Ausgaengen
cfg=start(((0,1500),),ch_inj=(C.c_uint8*6)(2,3,4,5),ch_ign=(C.c_uint8*6)(1,0,3,2)); L.sim_go(1500)
used_i=[c for c in range(6) if len(events(500,0,c))>4]; used_z=[c for c in range(6) if len(events(500,1,c))>4]
check('Zylinderzuordnung: Einspritzung 2..5, Zuendung 0..3',used_i==[2,3,4,5] and used_z==[0,1,2,3] and L.sim_io(4)==0,'%s %s'%(used_i,used_z))
# Zuordnungsfehler
def err(**kw):
    start(((0,900),),**kw); L.sim_go(100); return L.sim_io(4),L.sim_io(5)
e,_=err(boost_out=O['X4_4'],boost_cut_kpa=200,fan_out=O['X4_4']); check('Ausgang doppelt belegt wird abgelehnt',e==4,'Fehler %02x'%e)
e,d=err(boost_out=O['X4_29'],boost_cut_kpa=200); check('Ladedruck an Schaltausgang wird abgelehnt',e==2 and d==0,'Fehler %02x'%e)
e,d=err(boost_out=O['X4_4'],boost_cut_kpa=0); check('Ladedruck ohne Abschaltdruck wird abgelehnt',e==2 and d==0,'Fehler %02x'%e)
e,d=err(boost_out=O['X4_4'],boost_cut_kpa=300); check('Abschaltdruck ueber Sensorbereich wird abgelehnt',e==2 and d==0,'Fehler %02x'%e)
e,_=err(ch_inj=(C.c_uint8*6)(0,1,2,2)); check('Einspritzkanal doppelt: Motorausgaenge gesperrt',e&0x80,'Fehler %02x'%e)
e,_=err(ch_inj=(C.c_uint8*6)(0,1,2,4),fan_out=O['X3_6']); check('Belegte Einspritzendstufe nicht frei vergebbar',e==4,'Fehler %02x'%e)

# Regler
def reg(kpa,**kw):
    T.apply(cfg,20,kpa); L.sim_go(kw.get('ms',200)); return L.sim_io(5)/10
cfg=boost_cfg('X4_4'); cfg.boost_kp=5; cfg.boost_ki=0
a,b,c=reg(160),reg(130),reg(180)
check('P-Anteil: 160/130/180 kPa',abs(a-25)<1 and abs(b-40)<1 and abs(c-15)<1,'%.1f/%.1f/%.1f %%'%(a,b,c))
cfg.boost_kp=0; cfg.boost_ki=10; a=reg(145,ms=1000); b=reg(145,ms=1000)
check('I-Anteil: 15 kPa zu wenig, 10 Promille je kPa und s',abs((b-a)-15)<2,'%.1f -> %.1f %%'%(a,b))
a=reg(100,ms=1000); c=reg(100,ms=3000); check('I-Anteil wird ausserhalb 30 kPa nicht aufgezogen',abs(c-a)<0.2,'%.1f -> %.1f %%'%(a,c))
cfg.boost_ki=200; a=reg(150,ms=20000); check('Begrenzung auf Maximaltastgrad',a==90,'%.1f %%'%a)
a=reg(210); o1=L.sim_io(6); fr=L.sim_io(5); b=reg(195); o2=L.sim_io(6); c=reg(150); o3=L.sim_io(6)
check('Ueberdruck: Tastgrad 0, Einspritzung aus mit Hysterese',a==0 and o1==1 and o2==1 and o3==0,'Abschaltung %d/%d/%d'%(o1,o2,o3))
L.sim_inhibit(1); L.sim_go(5); check('Abschaltung (MU): Ventil stromlos',L.sim_io(5)==0 and mios(0x8A)==mios(0x88),'PULR=%04x'%mios(0x8A))
# Leerlaufsteller, Luefter, Schaltlampe
cfg=start(((0,3000),),idle_out=O['ISA_A'],idle_out2=O['ISA_B'],fan_out=O['X4_29'],shift_out=O['X4_21'],shift_rpm=2500)
T.apply(cfg,20,60,clt=100); L.sim_go(500); fr,_=atic()
a,b=mios(0x82),mios(0x9A); s1=(mios(0x86)>>11)&1,(mios(0x9E)>>11)&1
on=[f for f in fr if f[0]&0xF0==0x50 and f[1]&0xF0==0x50]
check('Leerlaufsteller: 2 Spulen gleicher Tastgrad, gegenpolig',a==b and s1==(1,0),'PULR %04x/%04x'%(a,b))
check('Luefter und Schaltlampe (Kanal 0x1D, 0x1E) ein',on and on[0][:2]==(0x56,0x50),' '.join('%02x%02x'%f[:2] for f in fr))
# Leerlaufregelung: Drehzahl wird vorgegeben (kein Streckenmodell), geprueft wird die Reglerantwort
def idle_cfg(rpm,mode=1,tps=0,**kw):
    cfg=start(((0,rpm),),idle_out=O['ISA_A'],idle_mode=mode,**kw)
    cfg.idle_duty=sim.curve([(-30,40),(110,40)]); cfg.idle_target=sim.curve([(-30,900),(110,900)])
    T.apply(cfg,tps,35,clt=80); L.sim_go(600); return cfg
stell=lambda: L.sim_io(7)/10
idle_cfg(700,mode=0); a=stell(); L.sim_go(2000); check('Leerlauf gesteuert: fester Tastgrad',a==40 and stell()==40,'%.1f %%'%stell())
idle_cfg(700,idle_ki=0); check('Geregelt, 200/min zu tief, nur P',abs(stell()-44)<0.6,'%.1f %% (40 + 2x2)'%stell())
idle_cfg(1100,idle_ki=0); check('Geregelt, 200/min zu hoch, nur P',abs(stell()-36)<0.6,'%.1f %% (40 - 2x2)'%stell())
cfg=idle_cfg(800,idle_kp=0); a=stell(); L.sim_go(5000); b=stell()
check('I-Anteil: 2 %/s bei 100/min Abweichung',abs((b-a)-10)<0.6,'%.1f -> %.1f %% in 5 s'%(a,b))
T.apply(cfg,30,35,clt=80); L.sim_go(1000); c=stell(); T.apply(cfg,0,35,clt=80); L.sim_go(100); d=stell()
check('Gas offen: Vorsteuerung, I-Anteil bleibt gemerkt',c==40 and abs(d-b)<1,'%.1f %%, danach %.1f %%'%(c,d))
L.sim_go(60000); check('Obergrenze wird gehalten',stell()==80,'%.1f %%'%stell())
idle_cfg(2500); check('Schub ueber Soll+500: nur Vorsteuerung',stell()==40,'%.1f %%'%stell())
idle_cfg(250); check('Anlassen: nur Vorsteuerung',stell()==40,'%.1f %%'%stell())
# Luefter: Relais oder PWM
def fan_at(cfg,clt):
    T.apply(cfg,20,35,clt=clt); L.sim_go(400); return L.sim_io(8)/10
cfg=start(((0,900),),fan_out=O['X4_4'],fan_mode=1); L.sim_go(100)
a,b,c,d,e=[fan_at(cfg,t) for t in (80,100,110,92,85)]
P=mios(0x88); hz=20e6/(256-(mios(0x8E)&0xFF))/P
check('Luefter PWM 80/100/110/92/85 Grad',a==0 and abs(b-60)<=3 and abs(c-90)<=3 and 28<=d<=38 and e==0,'%.0f/%.0f/%.0f/%.0f/%.0f %%'%(a,b,c,d,e))
fan_at(cfg,100); r=(P-mios(0x8A))/P
check('Luefter PWM am Ausgang: 10 Hz, Tastgrad wie Regler',abs(hz-10)<0.1 and abs(r-L.sim_io(8)/1000)<0.002,'%.2f Hz, %.1f %%'%(hz,r*100))
T.set_an(cfg,cfg.ch_clt,1023); L.sim_go(400); check('Luefter PWM, Fuehler defekt: Ersatztastgrad',L.sim_io(8)==900,'%.0f %%'%(L.sim_io(8)/10))
cfg=start(((0,900),),fan_out=O['X4_29']); L.sim_go(100); a,b=fan_at(cfg,100),fan_at(cfg,85)
check('Luefter als Relais ein/aus',a==100 and b==0,'%.0f/%.0f %%'%(a,b))
start(((0,900),),fan_out=O['X4_29'],fan_mode=1); L.sim_go(100); check('Luefter-PWM auf Schaltausgang wird abgelehnt',L.sim_io(4)==4,'Fehler %02x'%L.sim_io(4))
print('GESAMT','ok' if ok else 'FEHLER')
