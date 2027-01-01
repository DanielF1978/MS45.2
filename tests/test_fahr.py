"""Geschwindigkeitsregelung, momentengefuehrte Laststeuerung, Ueberwachung, Klappe lernen (hw/fahr.c). Nur Modell."""
from serie_t import *
def eg(c): schalter(c); c.etc_on=1; c.idle_mode=0; c.idle_duty=curve([(0,0)]); c.gra_on=1; c.gra_vmin=40; c.gra_vmax=200; c.etc_idle_pct=0
class Auto:
    """Masse mit Luftwiderstand, Beschleunigung folgt der Klappe; Steigung stoert"""
    v=0.0; berg=0.0
def fahren(ms,**kw):
    for k,x in kw.items(): setattr(Bus,k,x)
    spur=[]
    for _ in range(int(ms//50)):
        Auto.v=max(0,Auto.v+0.05*(L.sim_th_pos()*0.25-0.6-Auto.v**2*0.00035-Auto.berg)); Bus.kmh=Auto.v
        rx(0x1F0,round(Auto.v)); rx(0x1F1,Bus.sw or 0); Bus.gang is None or rx(0x1F3,Bus.gang); go(50); spur.append(Auto.v)
    return spur
def tempo(v,p,mod=eg,**kw):
    bus_aus(); Auto.berg=0.0; Auto.v=float(v); cfg=start(((0,2500),),mod,mapk=50); pedal(cfg,p); fahren(3000,sw=HAUPT); Auto.v=float(v); fahren(700); return cfg
cfg=tempo(100,18); fahren(100,sw=HAUPT|PLUS); fahren(100,sw=HAUPT); w=s('gra'); pedal(cfg,0); sp=fahren(20000)
check('Tempomat: setzt die gefahrene Geschwindigkeit, haelt ohne Pedal',abs(w-100)<=3 and abs(sp[-1]-w)<=2 and max(sp)<w+4 and min(sp)>w-5,'Soll %d, Ist %.1f (%.1f..%.1f)'%(w,sp[-1],min(sp),max(sp)))
Auto.berg=1.0; sp=fahren(25000); Auto.berg=0.0; check('  Steigung wird ausgeregelt',abs(sp[-1]-w)<=2 and min(sp)>w-12,'tiefster Wert %.1f'%min(sp)); fahren(15000)
fahren(100,sw=HAUPT|PLUS); fahren(200,sw=HAUPT); a=s('gra'); fahren(1500,sw=HAUPT|PLUS); fahren(200,sw=HAUPT); b=s('gra'); check('  tippen +1, halten zaehlt weiter',a==w+1 and b>=a+3,'%d -> %d -> %d'%(w,a,b))
bremse(1); fahren(200); a=(s('gra'),L.sim_etc(1)); bremse(0); fahren(500); c0=s('gra'); fahren(100,sw=HAUPT|WIEDER); fahren(200,sw=HAUPT); check('  Bremse beendet sofort, Wiederaufnahme nimmt das alte Soll',a==(0,0) and c0==0 and s('gra')==b)
kuppl(1); fahren(200); check('  Kupplung beendet',s('gra')==0); kuppl(0); fahren(200)
fahren(100,sw=HAUPT|WIEDER); fahren(200,sw=HAUPT); a=s('gra'); fahren(200,sw=0); fahren(200,sw=HAUPT); fahren(200,sw=HAUPT|WIEDER); check('  Hauptschalter aus loescht das Soll',a>0 and s('gra')==0)
fahren(100,sw=HAUPT); Bus.kmh=100; fahren(200); fahren(100,sw=HAUPT|PLUS); a=s('gra'); go(1500); check('  Geschwindigkeit faellt aus: Ende',a>0 and s('gra')==0)
cfg=tempo(30,12); fahren(100,sw=HAUPT|PLUS); check('  unter der Mindestgeschwindigkeit nicht',s('gra')==0)
for g in (7,8):
    cfg=tempo(120,22); Bus.gang=g; fahren(300,sw=HAUPT); fahren(100,sw=HAUPT|PLUS); fahren(100,sw=HAUPT); w=s('gra'); pedal(cfg,0); sp=fahren(20000,gang=g)
    check('  Tempomat im %d. Gang'%g,abs(w-120)<=3 and s('gra')==w and abs(sp[-1]-w)<=2,'Soll %d, Ist %.1f'%(w,sp[-1]))
    def grenze(c): eg(c); c.rev_gang78[g-7]=20          # Gegenprobe: der Gang kommt wirklich an, seine Grenze (2000) beendet die Regelung
    cfg=tempo(120,22,grenze); fahren(300,sw=HAUPT); fahren(100,sw=HAUPT|PLUS); fahren(100,sw=HAUPT); a=s('gra'); fahren(500,gang=g)
    check('    Gegenprobe Drehzahlgrenze %d. Gang'%g,a>0 and s('gra')==0,'%d -> %d'%(a,s('gra')))
def vm(c): eg(c); c.vmax=120
cfg=tempo(110,20,vm); pedal(cfg,100); sp=fahren(25000); check('Hoechstgeschwindigkeit ueber das E-Gas',max(sp)<126 and abs(sp[-1]-120)<4,'max %.1f, Ende %.1f'%(max(sp),sp[-1]))

# Moment
def mf(c):
    eg(c); c.gra_on=0; c.tq_on=1; c.mf_on=1; c.mf_pedal=mkkf(lambda r,p:p); c.mf_dk=mkkf(lambda r,m:0.75*m); c.mf_max=95
def fuell(cfg,ms):
    for _ in range(int(ms//20)): setze(cfg,mapk=min(100,20+1.0*L.sim_th_pos())); go(20)
bus_aus(); cfg=start(((0,2500),),mf,mapk=30); r=[]
for p in (20,40,60,30):
    pedal(cfg,p); fuell(cfg,6000); r.append((p,s('mf_soll'),s('tq_pct'),L.sim_th_pos()))
check('Pedal = Momentenwunsch, Klappe stellt sich danach ein',all(abs(m-i)<=3 for _,m,i,_ in r) and not L.sim_etc(0),' '.join('%d%%: %d/%d (Klappe %.0f)'%x for x in r))
pedal(cfg,0); fuell(cfg,1500); check('  Pedal weg: Klappe zu',L.sim_th_pos()<3,'%.1f'%L.sim_th_pos())
# 8HP: langsamer Wert aus 0x0B0 (nur Luft) schliesst die Klappe, ohne die Zuendung zurueckzunehmen
def hp(c): mf(c); c.can_on[0]=1; candef.getriebe(c,'8hp',0); c.tq_max_nm=300
def b0(i,luft):
    l=0xFFF if luft is None else int((luft+1023.5)*2)
    d=bytearray([0,(i%15)|(l&15)<<4,l>>4,0xFF,0x0F,0x80,0 if luft is None else 2,0]); x=0
    for b in d[1:]:
        x^=b
        for _ in range(8): x=((x<<1)^0x1D)&255 if x&128 else (x<<1)&255
    d[0]=x^0x65; return bytes(d)
L.sim_can_rx.argtypes=[C.c_int,C.c_uint32,C.c_int,C.c_int,C.c_char_p,C.c_double]
def hp_fahr(cfg,ms,luft):
    for i in range(int(ms//20)): L.sim_can_rx(0,0x0B0,0,8,b0(i,luft),2.0); setze(cfg,mapk=min(100,20+1.0*L.sim_th_pos())); go(20)
bus_aus(); cfg=start(((0,2500),),hp,mapk=30); pedal(cfg,60); hp_fahr(cfg,6000,None); a=(s('mf_soll'),L.sim_th_pos())
hp_fahr(cfg,3000,90); b=(s('mf_soll'),L.sim_th_pos()); hp_fahr(cfg,6000,None); c=(s('mf_soll'),L.sim_th_pos())
check('8HP Luftpfad: Wunsch 90 Nm von 300 begrenzt auf 30 %, Klappe schliesst und oeffnet wieder',abs(a[0]-60)<=3 and abs(b[0]-30)<=2 and b[1]<a[1]-10 and abs(c[0]-a[0])<=2,'Soll %d/%d/%d %%, Klappe %.0f/%.0f/%.0f'%(a[0],b[0],c[0],a[1],b[1],c[1]))
# Ueberwachung
def mo(c): eg(c); c.gra_on=0; c.mon_on=1; c.mon_tol=15; c.mon_ds=3
bus_aus(); cfg=start(((0,2500),),mo); 
for p in (0,30,80,10,100,0): pedal(cfg,p); go(800)
check('Ueberwachung: normale Fahrt loest nicht aus',not L.sim_etc(0) and DT['WACHE'] not in fehler())
pedal(cfg,5); go(500); L.sim_th(1,0); T.set_an(cfg,cfg.ch_tps,cfg.tps_adc0); pedal(cfg,80); L.sim_th(0,0); go(800); L.sim_th(1,0); pedal(cfg,0); go(900)
check('  Klappe klemmt offen: E-Gas aus, Fehler gemeldet',L.sim_etc(0)!=0 and not L.sim_etc(7),'Fehler %d'%L.sim_etc(0))
def mt(c): mf(c); c.mf_on=0; c.mon_on=1; c.mon_tol=15; c.mon_ds=3
bus_aus(); cfg=start(((0,2500),),mt,mapk=20); pedal(cfg,5); setze(cfg,mapk=20); go(500); a=L.sim_etc(0); setze(cfg,mapk=95); go(1500); check('  Moment ohne Fahrerwunsch: E-Gas aus',not a and L.sim_etc(0)&0x10 and DT['WACHE'] in fehler(),'Fehler 0x%02X'%L.sim_etc(0))
kl15(cfg,0); go(800); kl15(cfg,1); setze(cfg,mapk=20); pedal(cfg,5); go(800); check('  nach Zuendung aus und ein wieder frei',not L.sim_etc(0))
# Klappe lernen
def dk(c): eg(c); c.gra_on=0; c.dk_lern=1; c.tps_adc0+=12
bus_aus(); cfg=start(((0,0),),dk,warte=1)
class Halter: pass
go(1600); n0=s('null'); check('Klappe lernen: Nullpunkt gemessen, Federstellung geprueft',DT['DK'] not in fehler() and not L.sim_etc(0) and abs(n0)<=3,'Versatz %d'%n0)
bus_aus(); L.sim_ee_reset(0xFF); cfg=start(((0,0),),dk,warte=1); L.sim_th(1,0); go(1600); check('  klemmende Klappe wird erkannt',DT['DK'] in fehler() or L.sim_etc(0)!=0)
ende()
