"""Adaptionen, Aussetzer, Katalysator, Plausibilitaet, Fahrzyklen, Leuchte, EEPROM und OBD (hw/diag.c, obd.c, serie_nv). Nur Modell."""
from serie_t import *
import time
def zuendung(cfg,an,ms): kl15(cfg,an); go(ms)
def ecu(): return Modell(Draht())
def neu(): L.sim_ee_reset(0xFF)

# ---- Aussetzer
def sa(*a,**k):
    cfg=start(*a,**k); L.sim_cam(10,90.0,180.0); return cfg
EDGE=90.0
def au(c): c.cam_on=1; c.cam_ch=10; c.cam_rising=1; c.cam_angle=900; c.aus_on=1; c.aus_rate=30; c.aus_thr=k4((700,40),(2000,30),(4000,20),(6000,14)); c.mil_out=OUT['X4_18']
neu(); cfg=sa(((0,2500),),au,ncyl=6,tps=60,mapk=80,warte=1); go(13500); check('Aussetzer: runder Lauf, kein Fehler',not fehler()&set(range(20,27)) and s('aus_sum')<=1,'%d gezaehlt'%s('aus_sum'))
for z in (0,2,5):
    neu(); cfg=sa(((0,2500),),au,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(1<<z,5,0.12); go(13500); f=fehler()&set(range(20,27))
    check('  Zylinder %d setzt in jedem 5. Spiel aus: erkannt und zugeordnet'%(z+1),f=={DT['AUS'],DT['AUS1']+z},'%s, %d gezaehlt'%(sorted(f),s('aus_sum')))
def ac_(c): au(c); c.aus_cut=1
neu(); cfg=sa(((0,2500),),ac_,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(2,1,0.12); go(13500); L.sim_aussetzer(0,1,0.0); f,i=pulse(1000)
check('  katschaedlich: Leuchte blinkt, Einspritzung des Zylinders aus',s('zaus')==2 and len(i)==5,'%s'%i)
w=set()
for _ in range(12): go(100); w.add(out('X4_18'))
check('  Leuchte blinkt',w=={0,1000})
neu(); cfg=sa([(0,1500)]+[(3000+k*50,1500+k*25) for k in range(0,160)],au,ncyl=6,tps=90,mapk=95,warte=1); go(11000); check('  gleichmaessiges Beschleunigen ist kein Aussetzer',s('aus_sum')<=3,'%d gezaehlt'%s('aus_sum'))
# ---- Schlechtwegerkennung: Schlaege aus dem Antrieb (Drehzahl schwingt mit 18 Hz)
import math
SW=[(0,2500),(3000,2500)]+[(3000+4*k,2500*(1+0.045*math.sin(2*math.pi*18*4*k/1000))) for k in range(1,2700)]
def swe(c): au(c); c.swe_on=1; c.swe_n=6
neu(); cfg=sa(SW,au,ncyl=6,tps=60,mapk=80,warte=1); go(13500); n0=s('aus_sum'); f0=fehler()&set(range(20,27)); check('Schlechtweg ohne Erkennung: faelschlich Aussetzer',n0>50,'%d gezaehlt, %s'%(n0,sorted(f0)))
neu(); cfg=sa(SW,swe,ncyl=6,tps=60,mapk=80,warte=1); go(13500); check('  mit Erkennung: kein Fehler',not fehler()&set(range(20,27)),'%d gezaehlt'%s('aus_sum'))
for jedes in (1,5):
    neu(); cfg=sa(((0,2500),),swe,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(4,jedes,0.12); go(13500); f=fehler()&set(range(20,27)); check('  echte Aussetzer (jedes %d. Spiel) werden trotzdem erkannt'%jedes,f=={DT['AUS'],DT['AUS1']+2},str(sorted(f)))
def on(c): au(c); c.cam_on=0; c.aus_cut=1
neu(); cfg=start(((0,2500),),on,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(32,1,0.12); go(13500); f=fehler()&set(range(20,27)); check('  ohne Nockensignal nur die Summe, nichts abschalten',f=={DT['AUS']} and s('zaus')==0,str(sorted(f)))
# ---- Aussetzersperre bei leerem Tank: Tankinhalt auf CH_AUX1 (0x1F0 Byte 2)
def aut(c): au(c); can(c); candef.set_sig(c,5,0,2,'u16le','aux1'); c.aus_tank_ch=candef.GROESSEN['aux1']; c.aus_tank_min=10
neu(); cfg=sa(((0,2500),),aut,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(1,5,0.12)
for _ in range(135): rx(0x1F0,0,5); go(100)
check('Aussetzersperre bei leerem Tank: keine Erkennung',not fehler()&set(range(20,27)),'%d gezaehlt'%s('aus_sum'))
neu(); cfg=sa(((0,2500),),aut,ncyl=6,tps=60,mapk=80,warte=1); L.sim_aussetzer(1,5,0.12)
for _ in range(135): rx(0x1F0,0,20); go(100)
check('  Tank ueber der Schwelle: Aussetzer wieder erkannt',DT['AUS'] in fehler(),'%d gezaehlt'%s('aus_sum'))

# ---- Gemischadaption: Lambda aus einem einfachen Streckenmodell, Fuellung zu mager um x %
def la(c): can(c); c.lam_on=1; c.lam_src=3; c.lam_ctl=1; c.lam_pre_s=5; sim.lam_konstant(c,1000); c.la_on=1; c.lam_limit_pct=20
def strecke(ms,fehl,cfg):
    for _ in range(int(ms//100)):
        k=(1+L.sim_lam(0,5)/1000)*(1+s('mul')/10000); rx(0x1F2,round(1000/(k*(1-fehl))),0); go(100)
neu(); bus_aus(); cfg=start(mod=la,tps=40,mapk=70); go(3000); L.sim_laufzeit(20000); strecke(6000,0.08,cfg); a=(s('mul'),L.sim_lam(0,5)); strecke(60000,0.08,cfg); b=(s('mul'),L.sim_lam(0,5))
check('Gemischadaption: Regelung wandert in den Lernwert',b[0]>a[0] and b[0]>550 and abs(b[1])<30,'gelernt %.1f %%, Regler %+.1f %%'%(b[0]/100,b[1]/10))
gel=s('mul'); zuendung(cfg,0,3000); check('  beim Abstellen gesichert',s('nv')==0 and bytes((C.c_uint8*4096).in_dll(L,'sim_ee'))[0x960:0x962]==b'AD')
cfg=start(mod=la,warte=600); check('  nach dem Einschalten wieder da',abs(s('mul')-gel)<=1,'%d'%s('mul'))
ecu().adaption_loeschen(); go(200); check('  Loeschbefehl',s('mul')==0)
bus_aus(); 

# ---- fremde Daten im EEPROM
L.sim_ee_reset(0x5A); cfg=start(mod=la,warte=2500); L.sim_laufzeit(20000); strecke(15000,0.08,cfg); zuendung(cfg,0,3000); e=bytes((C.c_uint8*4096).in_dll(L,'sim_ee'))
check('Fremde Daten im EEPROM bleiben unberuehrt',e[0x960:0x980]==b'\x5A'*32 and e[0x980:0x9C0]==b'\x5A'*64 and e[0xFC0:0xFFC]==b'\x5A'*60 and s('fremd')==7)

# ---- Klopfadaption und Leerlauf lernen
def lz(c): c.idle_mode=1; c.idle_out=OUT['ISA_A']; c.idle_target=curve([(0,900)])
def kal(c): c.kal_on=1; c.kal_max=60; c.knk_on=1; c.knk_min_rpm=1000; c.knk_recover=200
def klopf(cfg,ms,laut):
    tx=(C.c_uint8*5).in_dll(L,'sim_knk_tx'); n=C.c_uint32.in_dll(L,'sim_knk_n'); k=n.value; z=0
    for _ in range(int(ms*2)):
        go(0.5)
        if n.value!=k: k=n.value; z+=1; T.set_an(cfg,cfg.ch_knk,(200 if laut and z%3==0 else 60)*4)
neu(); bus_aus(); cfg=start(mod=kal,mapk=80,tps=80,warte=1); T.set_an(cfg,cfg.ch_knk,240); klopf(cfg,2000,0); a=s('kal'); klopf(cfg,12000,1); b=s('kal'); r=max(L.sim_knk(0,z) for z in range(4))
check('Klopfadaption: dauernde Ruecknahme wird gelernt',a==0 and b>=10 and b<=60,'%.1f Grad gelernt, Ruecknahme %.1f'%(b/10,r/10)); klopf(cfg,100,0); check('  und vorab abgezogen',s('sf_adv')==-s('kal'),'%d'%s('sf_adv'))
def lel(c): lz(c); c.ll_lern=1; c.idle_ki=20
neu(); cfg=start(((0,860),),lel,tps=0,warte=20000); check('Leerlaufluft wird gelernt',s('ll')>100 and abs(L.sim_io(7))<=1000,'%.1f %%'%(s('ll')/100))

# ---- Katalysator
def kt(c):
    can(c); c.lam_on=1; c.lam_src=3; c.lam_ctl=1; c.lam_pre_s=5; sim.lam_konstant(c,1000); c.nk_on=1; c.nk_pre_s=5; c.kat_on=1; c.kat_mv=300; c.lam_limit_pct=20
def kat(hub):
    neu(); bus_aus(); cfg=start(((0,2500),),kt,tps=30,mapk=50); T.set_an(cfg,cfg.ch_nk[0],650*1023/5000)
    for _ in range(290): rx(0x1F2,1000,0); go(100)
    L.sim_laufzeit(181000); lam=[]
    for i in range(520):
        k=1+L.sim_lam(0,5)/1000; l=round(1000/k); lam.append(l); rx(0x1F2,l,0)
        T.set_an(cfg,cfg.ch_nk[0],(650+(hub/2 if (i//10)%2 else -hub/2))*1023/5000); go(50)
        if i%20==0: L.sim_laufzeit(181000+i*50)
    return cfg
cfg=kat(60); check('Kat gut (Sonde dahinter ruhig): kein Fehler',s('kat_fertig')==1 and DT['KAT1'] not in fehler(),'%d mV'%s('kat_mv'))
cfg=kat(700); check('Kat schlecht (Sonde dahinter schwingt mit): Fehler',s('kat_fertig')==1 and DT['KAT1'] in fehler(),'%d mV'%s('kat_mv'))

# ---- Plausibilitaet
def pl(bits,extra=None):
    def m(c): can(c); c.diag=bits; extra and extra(c)
    return m
import re
DG=dict((a,1<<int(b)) if b else (a,0) for a,b in re.findall(r'(DG_\w+)\s*=\s*1 << (\d+)|',open(T.__file__.replace('test_hw.py','../engine.h')).read()) if a)
if not DG: DG=dict((a,int(b,0)) for a,b in re.findall(r'#define (DG_\w+)\s+(\w+)',open(T.__file__.replace('test_hw.py','../engine.h')).read()))
bus_aus(); neu(); cfg=start(mod=pl(DG['DG_VSS']),mapk=80,warte=20000); a=DT['VSS'] in fehler(); go(6000); check('Geschwindigkeit fehlt unter Last: nach 20 s gemeldet',not a and DT['VSS'] in fehler())
neu(); cfg=start(mod=pl(DG['DG_CAN'])); lauf(4000,kmh=50,sw=0,lam=(1000,1000),gang=3); a=fehler(); bus_aus(); go(6500); check('CAN-Botschaft bleibt aus: gemeldet, vorher nicht',not a and DT['CAN'] in fehler())
neu(); bus_aus(); cfg=start(mod=pl(DG['DG_GEN'])); setze(cfg,vbat=11.8); go(14500); check('Generator laedt nicht',DT['GEN'] in fehler())
neu(); cfg=start(mod=pl(DG['DG_KUEHL'])); go(300); a=fehler(); setze(cfg,clt=110); go(400); check('Kuehlwasserwert springt',not a and DT['CLTSPR'] in fehler())
neu(); cfg=start(mod=pl(DG['DG_KUEHL'],lambda c:(setattr(c,'wd_s10',1),setattr(c,'wd_clt',70))),clt=50); go(15000); check('Thermostat: nach der Zeit noch kalt',DT['THERMO'] in fehler())
neu(); cfg=start(((0,3000),),pl(DG['DG_BREMSE']))
for i in range(13): bremse(i%2==0); go(1100)
check('Bremslicht ohne Testschalter',DT['BREMSE'] in fehler()); bremse(0)
neu(); cfg=start(((0,3000),),pl(DG['DG_BREMSE']))
for i in range(13): bremse(i%2==0); bremstest(i%2==0); go(1100)
check('  beide schalten: kein Fehler',DT['BREMSE'] not in fehler()); bremse(0); bremstest(0)
neu(); cfg=start(((0,1300),),pl(DG['DG_LL'],lz),tps=0,warte=16000); check('Leerlaufdrehzahl nicht erreicht',DT['LL'] in fehler())
def no(c): c.cam_on=1
def no2(c): no(c); c.cam_ch=10; c.cam_rising=1; c.cam_angle=900
neu(); cfg=start(((0,3000),),pl(DG['DG_GEBER'],no2)); L.sim_cam(10,90.0,180.0); go(9000); a=fehler(); L.sim_cam(10,90.0,0.0); go(9000); check('Nockengeber faellt aus',not a and DT['NOCKE'] in fehler())

def lamc(ms,l,**k):
    lauf(ms,lam=(l,l),**k); Bus.lam=None
def ge(c): la(c); c.la_on=0; c.lam_limit_pct=10
neu(); bus_aus(); cfg=start(mod=pl(DG['DG_GEMISCH'],ge),tps=40,mapk=70); lamc(8000,1000); a=fehler(); lamc(40000,1300); check('Gemischregelung am Anschlag',not a and DT['GEM1'] in fehler() and DT['GEM2'] not in fehler(),str(fehler()))
def sd(c): la(c); c.la_on=0; c.sl_pumpe=OUT['X4_3']; c.sl_clt_max=90; c.sl_zeit=k4((-10,60),(0,60),(20,60),(90,60)); c.sl_last=100
neu(); cfg=start(mod=pl(DG['DG_SL'],sd),tps=30); lamc(14000,1000); a=DT['SL'] in fehler(); neu(); cfg=start(mod=pl(DG['DG_SL'],sd),tps=30); lamc(14000,1250); check('Sekundaerluft: Sonde wird nicht mager = Fehler, sonst keiner',a and DT['SL'] not in fehler())
def te(c): la(c); c.la_on=0; c.lam_ctl=1; c.tev_out=OUT['X3_21']; c.tev_auf_s=4; c.tev_zu_s=2; c.tev_kf=mkkf(lambda r,l:60)
neu(); cfg=start(mod=pl(DG['DG_TEV'],te),tps=30); lamc(75000,1000); a=DT['TEV'] in fehler(); neu(); cfg=start(mod=pl(DG['DG_TEV'],te),tps=30)
for _ in range(700): rx(0x1F2,985 if out('X3_21')>100 else 1012,1000); go(100)
check('Tankentlueftung: ohne jede Wirkung = Fehler, mit Wirkung keiner',a and DT['TEV'] not in fehler())
neu(); cfg=start(mod=pl(DG['DG_KUPPL']))
for i in range(14): lauf(300,gang=1+i%4)
check('Kupplungsschalter: 12 Gangwechsel ohne Schaltvorgang',DT['KUPPL'] in fehler())
neu(); cfg=start(mod=pl(DG['DG_KUPPL']))
for i in range(14): kuppl(i%2); lauf(300,gang=1+i%4)
kuppl(0); check('  mit Kupplung: kein Fehler',DT['KUPPL'] not in fehler()); bus_aus()
import hfm_kennlinien
def hf(c): c.load_mode=2
neu(); cfg=start(mod=pl(DG["DG_LAST"],hf),tps=60,warte=1); T.set_an(cfg,cfg.ch_hfm,400); go(14000); check('HFM passt nicht zum Ersatzkennfeld',DT['LAST'] in fehler(),'Last %d'%s('load'))
def wf(c): schalter(c); c.wfs_on=1
neu(); bus_aus(); cfg=start(((0,0),(1000,250),(9000,250)),wf); go(1500); check('Anlassen ohne Freigabe steht im Fehlerspeicher',DT['WFS'] in fehler())

# ---- Fahrzyklen, Leuchte, Umgebungswerte
def zy(c): can(c); c.diag=DG['DG_GEN']; c.mil_out=OUT['X4_18']; c.obd_on=1
def fahrt(schlecht,ms=16000):
    cfg=start(((0,2000),),zy,warte=500)
    if schlecht: setze(cfg,vbat=11.8)
    go(ms); L.sim_laufzeit(31000); go(1500); m=s('mil'); setze(cfg,vbat=13.8); zuendung(cfg,0,2500); return cfg,m,sf(100+DT['GEN'])
neu(); bus_aus(); r=[fahrt(b)[1:] for b in (1,1,0,0,0,0)]
check('Fahrzyklen: 1. Fehler anstehend, 2. bestaetigt mit Leuchte, nach 3 guten aus',[x[1] for x in r]==[1,2,3,4,5,5] and [x[0] for x in r]==[0,0,1,1,1,0],'Zustand %s, Leuchte %s'%([x[1] for x in r],[x[0] for x in r]))
cfg=start(((0,0),),zy,warte=800); check('Lampentest bei stehendem Motor',out('X4_18')==1000)

# ---- OBD-Tester
class Tester:
    def __init__(self): L.sim_sci_break(); go(50.0); self.antwort=b''
    def frage(self,*d,fmt=0xC0,ziel=0x33,ms=400):
        m=bytes([fmt|len(d),ziel,0xF1,*d]); m+=bytes([sum(m)&255]); a=(C.c_uint8*4096)(); L.sim_sci_recv(a); L.sim_sci_send((C.c_uint8*len(m))(*m),len(m)); go(ms); n=L.sim_sci_recv(a); b=bytes(a[:n]); r=[]
        if b[:len(m)]==m: b=b[len(m):]
        while len(b)>4:
            l=b[0]&63; q=b[:l+4]
            if b[0]&0xC0!=0x80 or b[1]!=0xF1 or b[2]!=0x11 or sum(q[:-1])&255!=q[-1]: r.append(('kaputt',b)); break
            r.append(q[3:-1]); b=b[l+4:]
        return r
neu(); r=[fahrt(b)[1:] for b in (1,1)]; cfg=start(((0,2000),),zy,warte=1000)
check('Eigene Werkzeuge vor dem Tester: 38400 Baud',ecu().live()['rpm'] in range(1990,2011) and abs(L.sim_sci_baud()-37879)<5)
t=Tester(); a=t.frage(0x81); check('OBD: Schnellstart, 10400 Baud',a==[bytes([0xC1,0xEF,0x8F])] and abs(L.sim_sci_baud()-10400)<60,'%s bei %.0f Baud'%(a,L.sim_sci_baud()))
a=t.frage(1,0x0C); check('  Drehzahl',len(a)==1 and a[0][:2]==b'\x41\x0C' and abs(int.from_bytes(a[0][2:],'big')/4-2000)<10)
a=t.frage(1,0); check('  Liste der Werte',len(a)==1 and len(a[0])==6 and a[0][2]&0x18==0x18,a[0].hex() if a else '')
a=t.frage(1,5); check('  Kuehlwasser',a==[bytes([0x41,5,120])],str(a))
a=t.frage(3); check('  bestaetigte Fehler P0562',a==[bytes([0x43,0x05,0x62,0,0,0,0])],str(a))
a=t.frage(1,1); check('  Leuchte an, 1 Fehler',a and a[0][2]==0x81,str(a))
a=t.frage(2,2,0); b=t.frage(2,0x0C,0); check('  Umgebungswerte: Fehler und Drehzahl',a==[bytes([0x42,2,0,5,0x62])] and b and int.from_bytes(b[0][3:],'big')/4==2000,'%s %s'%(a,b))
check('  Loeschen bei laufendem Motor abgelehnt',t.frage(4)==[bytes([0x7F,4,0x22])])
check('  Dienst 09 ohne hinterlegte VIN: Schweigen',t.frage(9,2)==[])
check('  falsche Pruefsumme, fremde Adresse: Schweigen',t.frage(1,0x0C,ziel=0x44)==[])
go(5500); check('  nach 5 s Ruhe wieder eigenes Werkzeug',ecu().live()['rpm']>1900)
cfg=start(((0,0),),zy,warte=1000); t=Tester(); a=t.frage(4); b=t.frage(3); check('  Loeschen bei stehendem Motor',a==[b'\x44'] and b==[bytes([0x43]+[0]*6)],'%s %s'%(a,b))
go(6000); check('  auch das eigene Werkzeug sieht nichts mehr',ecu().obd()==[] and ecu().fehler()==[])
# ---- OBD-Dienste 05/06 (FEAT_BMW_DIAG)
def zy56(c): zy(c); c.lam_on=1; c.kat_on=1
cfg=start(((0,2000),),zy56,warte=1000); t=Tester(); t.frage(0x81)
a=t.frage(5,1); check('OBD Dienst 05: Sonde 1 vorn',a and a[0][:2]==bytes([0x45,1]) and len(a[0])==10,str(a))
b=t.frage(5,2); check('  nicht unterstuetzte TID: Schweigen',b==[],str(b))
c=t.frage(6,1); check('OBD Dienst 06: Katalysator',c and c[0][:2]==bytes([0x46,1]) and len(c[0])==8,str(c))
# ---- OBD-Dienst 09: Fahrgestellnummer als Konfigurationswert
VINTEST=b'WBAAV12345PT12345'
def zyvin(c):
    zy(c)
    for i,ch in enumerate(VINTEST): c.vin[i]=ch
cfg=start(((0,2000),),zyvin,warte=1000); t=Tester(); t.frage(0x81)
a=t.frage(9,2); check('OBD Dienst 09: Fahrgestellnummer in fuenf Botschaften',[x[:3] for x in a]==[bytes([0x49,2,i]) for i in range(1,6)] and b''.join(x[3:] for x in a)==bytes(3)+VINTEST,str(a))
b=t.frage(9,1); check('  Zahl der Botschaften',b==[bytes([0x49,1,5])],str(b))
b=t.frage(9,0); check('  Liste: 01 und 02 vorhanden',b==[bytes([0x49,0,1,0xC0,0,0,0])],str(b))
d=t.frage(6,9); check('  nicht unterstuetzte MID: Schweigen',d==[],str(d))
go(5500)
# ---- Stellgliedtest
def sg(c): zy(c); c.ac_out=OUT['X4_3']
cfg=start(((0,0),),sg,warte=800); a0=out('X4_3'); ecu().stellglied(OUT['X4_3'],100); go(300); a=out('X4_3'); go(10500); check('Stellgliedtest: Ausgang an, nach 10 s aus',a0==0 and a==1000 and out('X4_3')==0,'%d %d'%(a0,a))
try: ecu().stellglied(OUT['X3_39'],100); a=0
except RuntimeError: a=1
cfg=start(((0,900),),sg,warte=800)
try: ecu().stellglied(OUT['X4_3'],100); b=0
except RuntimeError: b=1
check('  abgelehnt bei unbenutztem Ausgang und bei laufendem Motor',a and b)
ende()
