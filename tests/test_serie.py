"""Aggregate, Start, Nachlauf, Leerlaufzusaetze, Fahrbarkeit und zusaetzliche Variabilitaet (hw/serie.c, engine.c). Nur Modell."""
from serie_t import *

# ---- alles aus: keine Wirkung
cfg=start(); check('Ab Werk aus: keine Eingriffe',s('sf_adv')==0 and s('sf_fuel')==1000 and s('n_plus')==0 and s('rev_kap')==0 and not s('mil') and not fehler())

# ---- Wegfahrsperre und Anlasser
def st(c): schalter(c); c.st_on=1; c.wfs_on=1; c.st_max_s=2; c.st_pause_s=2
bus_aus(); cfg=start(((0,0),(12000,0),(12001,250),(20000,250)),st); lauf(200,sw=START)
check('Wegfahrsperre: ohne Freigabe kein Anlasser',s('sperre') and not anlasser())
lauf(300,sw=0); lauf(200,sw=FREI); lauf(200,sw=FREI|START); check('Freigabe, Startwunsch: Anlasser dreht',not s('sperre') and anlasser())
lauf(200,sw=FREI); check('  losgelassen: aus',not anlasser())
lauf(2300); lauf(1000,sw=FREI|START); a=anlasser(); lauf(1500); check('  hoechstens 2 s am Stueck',a and not anlasser())
lauf(500,sw=0); lauf(300,sw=START); b=anlasser(); lauf(400,sw=0); lauf(2000); lauf(300,sw=START); check('  Pause danach eingehalten, Freigabe gilt weiter bis Zuendung aus',not b and anlasser())
def st2(c): st(c); c.wfs_on=0; c.st_on=2
bus_aus(); cfg=start(((0,0),(1500,0),(1501,250),(3000,250),(3300,900)),st2); lauf(400,sw=START); lauf(200,sw=0); a=anlasser(); lauf(2200)
check('Startautomatik: kurz tippen genuegt, aus sobald der Motor laeuft',a and not anlasser() and s('rpm')>650,'%d/min'%s('rpm'))
lauf(400,sw=START); check('  bei laufendem Motor nie',not anlasser())
def st3(c): st2(c); c.st_kuppl=1
bus_aus(); cfg=start(((0,0),),st3); lauf(300,sw=START); a=anlasser(); lauf(200,sw=0); kuppl(1); lauf(300,sw=START); check('Nur mit getretener Kupplung',not a and anlasser())
def wf(c): schalter(c); c.wfs_on=1
bus_aus(); cfg=start(((0,900),),wf,warte=1); go(1500); f,i=pulse(); check('Steuergeraet startet bei laufendem Motor neu: Sperre greift nicht',sum(i.values())>0 and not s('sperre'))
bus_aus(); cfg=start(((0,0),(1000,0),(1200,250),(6000,250)),wf); go(1500); f,i=pulse(); check('Anlassen ohne Freigabe: weder Funke noch Einspritzung',not f and not i)

def st4(c):
    st2(c); c.st_kuppl=3; candef.set_sig(c,5,3,1,'u8','wahl')
bus_aus(); cfg=start(((0,0),),st4); lauf(400,gang=2<<8,sw=START); a=anlasser(); lauf(300,sw=0); lauf(300,gang=1<<8); lauf(300,sw=START); check('Automatik: nur in P oder N',not a and anlasser()); bus_aus()

# ---- Nachlauf
def nl(c): c.fan_out=OUT['X4_4']; c.nl_s=5; c.nl_clt=95
cfg=start(((0,3000),),nl,clt=102); kl15(cfg,0); go(1500); a=(relais(),s('nachlauf'),out('X4_4')); go(6000)
check('Nachlauf: Luefter und Hauptrelais bleiben an, danach alles aus',a[0] and a[1] and a[2]==1000 and not relais() and not out('X4_4'))
cfg=start(((0,3000),),nl,clt=80); kl15(cfg,0); go(1600); check('  kalter Motor: kein Nachlauf',not relais() and not s('nachlauf'))

# ---- Tankentlueftung
def tev(c): c.tev_out=OUT['X3_21']; c.tev_hz=30; c.tev_max=60; c.tev_auf_s=5; c.tev_zu_s=3; c.tev_clt=60; c.tev_kf=mkkf(lambda r,l:40)
cfg=start(mod=tev,warte=2500); a=out('X3_21'); go(4500); b=out('X3_21'); go(1500); c1=out('X3_21')
check('Tankentlueftung: zu, dann mit Rampe bis zum Kennfeld, wieder zu',a==0 and abs(b-400)<30 and c1<b,'%d / %d Promille'%(a,b))
cfg=start(mod=tev,warte=7000,clt=30); check('  kalter Motor: zu',out('X3_21')==0)

# ---- Sekundaerluft und Katheizen
def sl(c): c.sl_pumpe=OUT['X4_3']; c.sl_ventil=OUT['X3_39']; c.sl_last=70; c.sl_rpm=4000; c.sl_clt_min=-10; c.sl_clt_max=40; c.sl_zeit=k4((-10,6),(0,6),(20,4),(40,4)); c.sl_fett=10; c.kh_s=6; c.kh_zw=120; c.kh_last=70
cfg=start(((0,1200),),sl,clt=20,warte=2500); a=(out('X4_3'),out('X3_39'),s('sf_fuel'),s('sf_adv'),s('n_plus')); go(3000); b=(out('X4_3'),); go(700); b+=(out('X3_39'),); go(2500)
check('Sekundaerluft: Pumpe und Ventil an, 10 % mehr Kraftstoff',a[0]==1000 and a[1]==1000 and a[2]==1100)
check('  nach der Zeit aus',b==(0,0) and s('sf_fuel')==1000)
check('Katheizen: 12 Grad spaeter, Leerlauf angehoben, danach zurueck',a[3]==-120 and a[4]==cfg.kh_n10*10 and s('sf_adv')==0 and s('n_plus')==0,'%.1f Grad, +%d/min'%(a[3]/10,a[4]))
cfg=start(((0,1200),),sl,clt=80,warte=2500); check('  Warmstart: weder noch',out('X4_3')==0 and s('sf_adv')==0)
cfg=start(((0,1200),(2500,1200),(2600,5000)),sl,clt=20,warte=2300); a=out('X4_3'); go(1000); check('  hohe Drehzahl schaltet die Pumpe ab',a==1000 and out('X4_3')==0)

# ---- Klima, E-Box, Kuehlerklappe
def ac(c): schalter(c); c.ac_out=OUT['X4_29']; c.eb_out=OUT['X4_19']; c.kk_out=OUT['X4_21']; c.fan_out=OUT['X4_4']; c.idle_out=OUT['ISA_A']; c.idle_mode=1; c.idle_target=curve([(0,900)])
bus_aus(); cfg=start(((0,900),),ac,tps=0,warte=1); lauf(4000,sw=0); d0=s('ll_soll'); lauf(200,sw=AC); a=out('X4_29'); u=s('luft'); lauf(500)
check('Klima: erst mehr Luft, dann die Kupplung, Luefter an',a==0 and u>0 and out('X4_29')==1000 and s('fan')>0 and s('ll_soll')==d0+cfg.ac_n10*10)
lauf(300,sw=0); a=out('X4_29'); lauf(1000,sw=AC); b=out('X4_29'); lauf(5000); check('  aus, dann 5 s Pause',a==0 and b==0 and out('X4_29')==1000)
setze(cfg,tps=95); lauf(200); check('  Vollgas schaltet ab',out('X4_29')==0)
setze(cfg,tps=0,iat=60); go(500); a=out('X4_19'); setze(cfg,iat=20); go(1500); check('E-Box-Luefter nach Temperatur',a==1000 and out('X4_19')==0)
setze(cfg,clt=95); go(1500); a=out('X4_21'); setze(cfg,clt=50); go(2500); check('Kuehlerklappe: warm offen, kalt zu',a==1000 and out('X4_21')==0)

# ---- Leerlauf: Batterie, Zuendwinkel, Reserve, Schubluft, Schrittmotor
def ll(c): c.idle_out=OUT['ISA_A']; c.idle_mode=1; c.idle_target=curve([(0,900)]); c.idle_kp=c.idle_ki=0; c.ll_ub_n10=15; c.ll_zw_p=5; c.ll_zw_max=60; c.ll_res=40; c.ll_res_luft=5
cfg=start(((0,850),),ll,tps=0); check('Leerlauf: Zuendwinkel regelt (50/min zu tief), Reserve abgezogen',s('adv_ll')==25*1//10*10//10+2-2+(50*5//100)-2-40 or abs(s('adv_ll')-(50*5//100-40))<=1,'%.1f Grad'%(s('adv_ll')/10))
setze(cfg,vbat=11.0); go(3000); a=s('n_plus'); setze(cfg,vbat=13.8); go(3500); check('Schwache Batterie hebt den Leerlauf an, danach zurueck',a==150 and s('n_plus')==0)
def cs(c): c.ll_cs_n10=100; c.ll_cs_s=5; c.ll_cs_vss=10; c.idle_target=curve([(0,900)])
cfg=start(((0,850),),cs,tps=0); kuppl(1); go(600); a=s('n_plus'); go(5000); b=s('n_plus'); kuppl(0); go(200); c_=s('n_plus')
check('Anfahrhilfe: erst nach der Wartezeit, nur bei getretener Kupplung',(a,b,c_)==(0,100,0),'gleich nach dem Start +%d, spaeter +%d, losgelassen +%d'%(a,b,c_))
def cs1(c): cs(c); c.ll_cs_n10=85
cfg=start(((0,850),),cs1,tps=0); kuppl(1); go(6000); check('  Mindestdrehzahl unter der Solldrehzahl aendert nichts',s('n_plus')==0); kuppl(0)
def cs2(c): schalter(c); cs(c); c.ll_cs_s=0
bus_aus(); cfg=start(((0,850),),cs2,tps=0); kuppl(1); w=[]
for v in (8,14,17,14,9): lauf(400,kmh=v,sw=0); w.append(s('n_plus'))
check('  Geschwindigkeit: bis 10 km/h ein, ueber 16 aus, unter 10 wieder ein',w==[100,100,0,0,100],str(w)); kuppl(0); bus_aus()
def ti(c): c.tev_out=OUT['X3_21']; c.tev_zu_s=0; c.tev_auf_s=60; c.tev_kf=mkkf(lambda r,l:50); c.tev_iat=5
cfg=start(mod=ti,iat=0); go(6000); a=out('X3_21'); setze(cfg,iat=20); go(6000); check('Tankentlueftung erst ab der eingestellten Ansaugluft',a==0 and out('X3_21')>100,'%d, dann %d'%(a,out('X3_21')))
def dash(c): ll(c); c.ll_dash=20; c.ll_dash_ds=10; c.ll_res_luft=0
cfg=start(((0,2500),),dash,tps=40); setze(cfg,tps=0); go(100); a=s('luft'); go(1300); check('Schubluft beim Gaswegnehmen, baut sich ab',a>150 and s('luft')==0,'%d Promille'%a)
def step(c):
    c.idle_mode=0; c.idle_duty=curve([(0,50)]); c.ll_step[:]=[OUT[x] for x in ('X4_18','X4_19','X4_2','X4_20')]; c.ll_step_n=50
cfg=start(((0,900),),step,warte=3500); a=s('st_pos'); on=sum(out(x)==1000 for x in ('X4_18','X4_19','X4_2','X4_20')); check('Schrittmotor: Referenzfahrt, dann halber Weg, zwei Spulen bestromt',a==50 and on==2,'Stellung %d'%a)

# ---- Fahrbarkeit
def ar(c): c.ar_p=20; c.ar_max=40; c.ls_ret=80; c.ls_ms10=30
pts=[(0,2500)]+[(1000+i*50,2500+(60 if i%2 else -60)) for i in range(40)]
cfg=start(pts,ar,warte=1200); w=[]
for _ in range(40): go(20); w.append(s('ar'))
check('Antiruckel: Zuendwinkel gegen die Drehzahlschwingung',max(w)>=20 and min(w)<=-20 and max(w)<=40,'%d..%d'%(min(w),max(w)))
cfg=start(((0,2500),),ar,tps=8); setze(cfg,tps=70); m=0
for _ in range(20): go(10); m=min(m,s('ls'))
go(500); check('Lastschlag: Moment kurz herausgenommen',m<=-60 and s('ls')==0,'%.1f Grad'%(m/10))
def rk(c): c.rev_kalt=k4((-20,2500),(20,2500),(60,2500),(70,10000))
cfg=start(((0,3000),),rk,clt=20); f,i=pulse(); a=sum(i.values()); setze(cfg,clt=80); go(2000); f,i=pulse(); check('Drehzahlgrenze bei kaltem Motor',a==0 and sum(i.values())>0)
def rg(c): can(c); c.rev_gang[1]=25
bus_aus(); cfg=start(((0,3000),),rg); lauf(500,gang=1); f,i=pulse(300); a=sum(i.values()); lauf(700,gang=2); f,i=pulse(300); check('Drehzahlgrenze je Gang',a==0 and sum(i.values())>0)
def rg8(c): can(c); c.rev_gang78[:]=(40,25)
bus_aus(); cfg=start(((0,3000),),rg8); lauf(500,gang=8); f,i=pulse(300); a=sum(i.values()); lauf(700,gang=7); f,i=pulse(300); check('  im 7. und 8. Gang eigene Werte',a==0 and sum(i.values())>0)
def mz(c): c.mz_n=2; c.mz_rpm=1000
cfg=start(((0,700),),mz); f,i=pulse(1000); cfg=start(((0,700),)); f0,i0=pulse(1000); check('Mehrfachzuendung bei kleiner Drehzahl',sum(f.values())>=2.8*sum(f0.values()),'%d statt %d'%(sum(f.values()),sum(f0.values())))
cfg=start(((0,3000),),mz); f,i=pulse(1000); cfg=start(((0,3000),)); f0,i0=pulse(1000); check('  darueber einfach',abs(sum(f.values())-sum(f0.values()))<=2)
def zy(c): c.zyl_ti[1]=20; c.zyl_zw[2]=-30
cfg=start(mod=zy); check('Menge und Zuendwinkel je Zylinder',sf(200)==0 and sf(201)==100 and sf(212)==-30)
def bt(c): c.bt_on=1; c.bt_max=800; c.bt_tau_s=1; c.bt_kf=mkkf(lambda r,l:230)
cfg=start(mod=bt,warte=6000); check('Abgastemperaturmodell: ueber der Grenze anfetten, Lambdaziel mit',s('teg')>880 and s('sf_fuel')>1050 and s('lam_soll')<-50,'%d Grad, %d Promille'%(s('teg'),s('sf_fuel')))
def sf_(c): c.dfco_rpm=1500; c.schub_fett=15; c.schub_fett_ds=10; c.schub_ms10=30
cfg=start(((0,3000),),sf_,tps=20); setze(cfg,tps=0); go(150); f,i=pulse(100); go(600); f,j=pulse(200); setze(cfg,tps=20); go(300); a=s('sf_fuel'); go(1200)
check('Schub: Abschaltung verzoegert, danach kurz fetter',sum(i.values())>0 and not j and a==1150 and s('sf_fuel')==1000)

# ---- Variabilitaet
def l2(c): c.last2=1; c.load_mode=1; c.last2_mix=k4((0,100),(8000,100)); c.ve2=c.ve
cfg=start(mod=l2,tps=20,mapk=60); a=L.sim_knk(5,0); setze(cfg,mapk=90); go(300); b=L.sim_knk(5,0); check('Zweite Lastquelle: Alpha-N mit MAP gemischt',b>1.3*a,'%d -> %d us'%(a,b))
T.set_an(cfg,cfg.ch_map,1023); go(500); b2=L.sim_knk(5,0)
cfg=start(mod=lambda c:setattr(c,'load_mode',1),tps=20,mapk=90); b3=L.sim_knk(5,0); check('  MAP-Sensor defekt: allein mit der ersten weiter',abs(b2-b3)<=0.02*b3,'%d, reines Alpha-N %d us'%(b2,b3))
def fq(c): c.fq_use=1; c.fq_ch=12; c.ff_src=1
def zu(rpm,mod,**kw): return start(((0,rpm),),mod,**kw)
# Nockenmodell als Frequenzgeber: ein Impuls je 720 Grad -> Hz = 1/min / 120
cfg=zu(6000,fq,warte=1); L.sim_cam(12,100.0,100.0); go(1500); check('Frequenzeingang misst',abs(s('hz')-500)<=3 and s('eth')==0,'%.1f Hz, Ethanol %d %%'%(s('hz')/10,s('eth')))
cfg=zu(7500,fq,warte=1); L.sim_cam(12,100.0,100.0); go(1500); check('  Ethanolsensor 62,5 Hz = 12 %',s('eth') in (12,13),'%d %%'%s('eth'))
def fv(c): c.fq_use=2; c.fq_ch=12; c.fq_ppkm=4000
cfg=zu(6000,fv,warte=1); L.sim_cam(12,100.0,100.0); go(1500); a=s('vss'); L.sim_cam(0,0,0); go(1500); check('  Wegsignal 50 Hz bei 4000 Impulsen je km = 45 km/h, danach 0',a==45 and s('vss')==0,'%d km/h'%a)
def lq(src):
    def m(c): can(c); c.lam_on=1; c.lam_src=src; c.lam_ctl=1; c.lam_pre_s=5; sim.lam_konstant(c,1000)
    return m
bus_aus(); cfg=start(mod=lq(1)); T.set_an(cfg,cfg.ch_lam[0],(1050-680)/(1360-680)*1023); go(5500); l=L.sim_lam(0,2); go(1000); check('Lambda aus fertigem Breitbandregler (0..5 V)',abs(l-1050)<=2 and L.sim_lam(0,5)>0,'%.3f, Korrektur %+d Promille'%(l/1000,L.sim_lam(0,5)))
bus_aus(); cfg=start(mod=lq(3)); lauf(6500,lam=(930,0)); check('Lambda ueber CAN',L.sim_lam(0,2)==930 and L.sim_lam(0,5)<0)
bus_aus(); cfg=start(mod=lq(2)); T.set_an(cfg,cfg.ch_lam[0],800*1023/5000); go(6500); a=L.sim_lam(0,5); T.set_an(cfg,cfg.ch_lam[0],100*1023/5000); go(3000); check('Sprungsonde: Zweipunktregelung',a<0 and L.sim_lam(0,5)>a,'%+d -> %+d Promille'%(a,L.sim_lam(0,5)))
ende()
