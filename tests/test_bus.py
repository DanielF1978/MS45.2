"""Lichtmaschine, Lenkradtasten, Geber (hw/bus.c, Endstufendiagnose in io.c). Lichtmaschine, Lenkrad und Geber
sind nachgebildet: prueft die Logik, nicht die echten Teile. Author: DanielF1978"""
from serie_t import *
I=C.c_int; U8=C.c_uint8
def glob(n,v,t=I): t.in_dll(L,n).value=v
def les(n,t=I): return t.in_dll(L,n).value
b=lambda i:L.sim_bus(i)
ST,IST,LAST,TAST,HAUPTS,OEL,FEHL,SPI,BARO=range(9)
# Umgebungsdruck
cfg=start(mod=lambda c:setattr(c,'baro_on',1),warte=1); T.set_an(cfg,cfg.ch_baro,624); go(700); a=b(BARO); T.set_an(cfg,cfg.ch_baro,379); go(300)
check('Umgebungsdruck vom eigenen Sensor, auch bei laufendem Motor',a==78 and b(BARO)==51,'%d, %d kPa'%(a,b(BARO)))
T.set_an(cfg,cfg.ch_baro,0); go(300); check('  Sensor fehlt: letzter Wert bleibt',b(BARO)==51)
cfg=start(((0,0),),mapk=95,warte=1500); check('  ohne Sensor wie bisher aus dem Saugrohr bei stehendem Motor',b(BARO) in (94,95),'%d kPa'%b(BARO))
# Geschwindigkeit
def v(c): c.fq_use=2; c.fq_ch=22; c.fq_ppkm=24992
for kmh in (5,50,180):
    cfg=start(mod=v,warte=1); glob('sim_vss_hz',kmh*24992/3600,D); go(2500); check('Wegimpulse X60004-22: %d km/h'%kmh,abs(s('vss')-kmh)<=1,'%d'%s('vss'))
glob('sim_vss_hz',0.0,D); go(1500); check('  Stillstand',s('vss')==0)
# Oelstand
for ms,art in ((254,2),(698,2),(400,1)):
    cfg=start(mod=lambda c:setattr(c,'ol_on',art),warte=1); glob('sim_oel_low',float(ms if art==2 else 900),D); glob('sim_oel_high',float(ms if art==1 else 1000),D); go(5000)
    check('Oelstandsgeber %d ms %s'%(ms,'low' if art==2 else 'high'),abs(b(OEL)-ms)<=2,'%d ms'%b(OEL))
glob('sim_oel_low',60.0,D); glob('sim_oel_high',60.0,D); a=b(OEL); go(1000); check('  zu kurze Impulse werden verworfen',b(OEL)==a)
# Lichtmaschine
def gen(c): c.bsd_on=1; c.bsd_lr=2; c.bsd_ug=k4((-20,148),(0,144),(20,141),(60,136)); c.diag=DG_GEN
import re
DG_GEN=int(re.search(r'#define DG_GEN\s+(\w+)',open('../firmware/engine.h').read())[1],0); DG_ENDST=0x1000
cfg=start(mod=gen,warte=1); glob('sim_gen_da',1); go(3000); u=les('sim_gen_soll',U8)
check('BSD: Lichtmaschine bekommt Spannung und Lastaufnahme',u==2<<6|(141-106),'%.1f V, Stufe %d, %d Telegramme'%(10.6+(u&63)/10,u>>6,les('sim_gen_n')))
check('  Rueckmeldung: gleicher Sollwert, Auslastung, kein Fehler',b(ST)&0x1D==1 and b(IST)==u and b(LAST)==12,'Auslastung %d/32'%b(LAST))
setze(cfg,iat=0); go(1200); check('  Spannung folgt der Ansaugluft',les('sim_gen_soll',U8)&63==144-106)
glob('sim_gen_last',31,U8); glob('sim_gen_fehl',2,U8); go(1200); check('  Auslastung und Fehlerbit kommen an',b(LAST)==31 and b(ST)>>2&7==2); 
go(12000); check('  Fehlerbit fuehrt zum Fehlereintrag',DT['GEN'] in fehler())
cfg=start(mod=gen,warte=1); glob('sim_gen_da',1); go(2000); a=b(ST)&1; glob('sim_gen_da',0); go(6000); check('  Leitung unterbrochen wird erkannt',a==1 and not b(ST)&1)
for w0,w1 in ((290,560),(400,740)):
    cfg=start(((0,6000),),mod=gen,warte=1); glob('sim_gen_da',1); glob('sim_gen_kurz',float(w0),D); glob('sim_gen_lang',float(w1),D); go(2500); check('  Impulse %d/%d us bei 6000/min gelesen'%(w0,w1),b(ST)&1 and b(IST)==les('sim_gen_soll',U8))
glob('sim_gen_kurz',364.0,D); glob('sim_gen_lang',676.0,D)
cfg=start(mod=gen,warte=1); glob('sim_gen_da',1); glob('sim_gen_stoer',1); go(4000); check('  gestoerte Bits werden nie uebernommen',not b(ST)&1 and b(LAST)==0)
cfg=start(((0,200),),mod=gen,warte=1); glob('sim_gen_da',1); go(3000); check('  beim Anlassen niedrigste Spannung',les('sim_gen_soll',U8)&63==0 and les('sim_gen_n')>2)
# Lenkradtasten: Rohbyte r, ausgewertet wird ~r
def taste(v): return ~v&0xFF
NIX,EIN,PLUST,MINUST,WIEDERT=(taste(x) for x in (0,0x24,0x48,0x02,0x90))
def lenk(c):
    can(c); c.mfl_on=1; c.etc_on=1; c.idle_mode=0; c.idle_duty=curve([(0,0)]); c.gra_on=1; c.gra_vmin=40; c.gra_vmax=200
    for i,arg in ((3,1),(4,2),(5,3),(6,0)): c.sw_neu[i].src=sim.SW_MFL; c.sw_neu[i].arg=arg
def druck(x,ms=150): glob('sim_mfl',x); lauf(ms); glob('sim_mfl',NIX); lauf(150)
bus_aus(); cfg=start(((0,2500),),lenk,mapk=50); pedal(cfg,20); glob('sim_mfl',NIX); lauf(1000,kmh=100); a=b(ST)&2,b(TAST),b(HAUPTS)
check('Lenkrad: Telegramm erkannt, nichts gedrueckt',a==(2,0,0))
for x,t in ((EIN,1),(PLUST,2),(MINUST,4),(WIEDERT,8)): glob('sim_mfl',x); lauf(60); check('  Taste %d'%t,b(TAST)==t); glob('sim_mfl',NIX); lauf(60)
a=b(HAUPTS); druck(PLUST); g1=s('gra'); druck(PLUST); g2=s('gra'); druck(MINUST); g3=s('gra')
check('Tempomat vom Lenkrad: ein, setzen, +1, -1',a==1 and g1==100 and g2==101 and g3==100,'%d %d %d'%(g1,g2,g3))
druck(WIEDERT); a=s('gra'); druck(WIEDERT); c=s('gra'); druck(EIN); check('  Wiederaufnahme-Taste beendet und nimmt wieder auf, ein/aus schaltet ab',a==0 and c==100 and s('gra')==0 and b(HAUPTS)==0)
druck(EIN); druck(PLUST); a=s('gra'); glob('sim_mfl',-1); lauf(1500); check('  Lenkrad verstummt: Tempomat aus',a==100 and s('gra')==0 and b(ST)&2==0)
glob('sim_mfl',taste(0x4A)); lauf(300); check('  Fehlermuster zaehlt als keine Taste',b(TAST)==0)
# freie Eingaenge
def frei(c):
    for i in (0,1): c.sw_neu[i].src=sim.SW_PIN; c.sw_neu[i].arg=i
cfg=start(mod=frei); a=b(ST)&0xC0; pin(0x100,0x4000,1); go(100); c=b(ST)&0xC0; pin(0x100,0x4000,0); pin(0x0E,0x8000,1); go(100); check('Freie Eingaenge MPIO14 und MPWMSM1 sind sichtbar',a==0 and c==0x40 and b(ST)&0xC0==0x80); pin(0x0E,0x8000,0)
# Endstufen
def es(c): c.ac_out=OUT['X4_29']; c.mil_out=OUT['X4_18']; c.diag=DG_ENDST
U32=C.c_uint32
cfg=start(mod=es); go(4000); check('Endstufen in Ordnung: keine Meldung',b(SPI)==1 and b(FEHL)==0 and 47 not in fehler())
glob('sim_es_offen',1<<0x03,U32); go(4500); check('  gestoerter Kanal ohne Ausgang: nur angezeigt',b(FEHL)==8 and 47 not in fehler(),'0x%08X'%(b(FEHL)&0xFFFFFFFF))
for k in range(32):
    glob('sim_es_kurz',1<<k,U32); glob('sim_es_offen',0,U32); go(600)
    if b(FEHL)&0xFFFFFFFF!=1<<k: check('  Kanal %d'%k,False,'0x%08X'%(b(FEHL)&0xFFFFFFFF)); break
else: check('  alle 32 Kanaele richtig zugeordnet',True)
glob('sim_es_kurz',0,U32); glob('sim_es_offen',1<<0x1D,U32); go(4500); check('  X60004-29 offen: Fehlereintrag',47 in fehler())
cfg=start(mod=es); glob('sim_es_tot',1); go(4500); check('  Bausteine stumm: keine falschen Meldungen, aber erkennbar',b(SPI)==0 and b(FEHL)==0 and 47 not in fehler())
# Drehzahlsignal
def td(c): c.tacho_out=OUT['X4_17']; c.tacho_ppr=3
for rpm in (900,6000):
    cfg=start(((0,rpm),),td,warte=1500); t0=L.sim_time(); go(1000); n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev'); f=[e.us for e in ev if e.us>=t0 and e.mod==1 and e.ch==9 and e.level]; q=[e.us for e in ev if e.us>=t0 and e.mod==1 and e.ch==9 and not e.level]
    hz=(len(f)-1)*1e6/(f[-1]-f[0]) if len(f)>2 else 0; h=[min((y for y in q if y>x),default=0)-x for x in f[:-1]]
    check('Drehzahlsignal X60004-17 bei %d/min'%rpm,abs(hz-rpm/20)<rpm/20*0.01+0.3 and h and all(abs(x*hz/1e6-0.5)<0.03 for x in h),'%.1f Hz'%hz)
ende()
