"""Aktiver Test auf vertauschte Lambdasonden (hw/diag.c diag_tausch). Nur Modell."""
from serie_t import *
def zuendung(cfg,an,ms): kl15(cfg,an); go(ms)
def ecu(): return Modell(Draht())
def neu(): L.sim_ee_reset(0xFF)
def la(c): can(c); c.lam_on=1; c.lam_src=3; c.lam_ctl=1; c.lam_pre_s=5; sim.lam_konstant(c,1000); c.la_on=1; c.lam_limit_pct=20
def kt(c):
    can(c); c.lam_on=1; c.lam_src=3; c.lam_ctl=1; c.lam_pre_s=5; sim.lam_konstant(c,1000); c.nk_on=1; c.nk_pre_s=5; c.kat_on=1; c.kat_mv=300; c.lam_limit_pct=20
def kat(hub,kt,vor=0):
    neu(); bus_aus(); cfg=start(((0,2500),),kt,tps=30,mapk=50); T.set_an(cfg,cfg.ch_nk[0],650*1023/5000)
    for _ in range(290+vor): rx(0x1F2,1000,0); go(100)
    L.sim_laufzeit(181000); lam=[]
    for i in range(520):
        k=1+L.sim_lam(0,5)/1000; l=round(1000/k); lam.append(l); rx(0x1F2,l,0)
        T.set_an(cfg,cfg.ch_nk[0],(650+(hub/2 if (i//10)%2 else -hub/2))*1023/5000); go(50)
        if i%20==0: L.sim_laufzeit(181000+i*50)
    return cfg
# ---- vertauschte Lambdasonden: jede Bank mit eigener Strecke (Totzeit 0,2 s, Verzoegerung 0,2 s), Sonden wahlweise ueber Kreuz
def lt(c):
    la(c); c.lam_on=2; c.lam_bank2=0x0C; c.la_on=1; c.lt_on=1; c.lt_amp=4; c.lt_ds=10; c.lam_limit_pct=15
class Bank: z=None
def banken(ms,kreuz,fehl=(0,0),stoer=None):
    """-> groesster Eingriff je Bank gegen den Stand davor, gesehene Zustaende"""
    st=[]; tr=[]
    if not Bank.z: Bank.z=[[1000.0]*2 for _ in range(5)]
    for i in range(int(ms//50)):
        t=[sf(200),sf(202)]; ziel=[1000/((1+t[b]/1000)*(1-fehl[b])) for b in (0,1)]
        Bank.z.append([Bank.z[-1][b]+(ziel[b]-Bank.z[-1][b])*0.22 for b in (0,1)]); l=Bank.z[-5]
        rx(0x1F2,*(round(x) for x in (l[::-1] if kreuz else l))); stoer and stoer(i); go(50); st.append(s('lt_st')); tr.append(t)
    return st,tr
def tausch(kreuz,fehl=(0,0),mod=lt,stoer=None,ms=12000,pts=((0,2200),),clear=True):
    if clear: neu()
    bus_aus(); Bank.z=None; cfg=start(pts,mod,tps=30,mapk=50); banken(6500,kreuz,fehl); L.sim_laufzeit(61000); return (cfg,)+banken(ms,kreuz,fehl,stoer)
cfg,st,tr=tausch(0); check('Sondentest: richtig angeschlossen',s('lt_st')==2 and DT['TAUSCH'] not in fehler(),'Antwort %d / %d'%(s('lt_d1'),s('lt_d2')))
m=max(abs(x[0]) for x in tr); n=sum(1 for a in st if a==1)*50; check('  Eingriff klein, kurz und gegenlaeufig',m<=45 and n<=8000 and all(abs(x[0]+x[1])<=6 for x in tr),'%.1f %%, %d ms'%(m/10,n))
go(300); a=(sf(200),sf(202)); check('  danach kein Rest',abs(a[0])<=6 and abs(a[1])<=6 and s('halt')==0,str(a))
cfg,st,tr=tausch(0,(0.08,-0.05)); check('  auch bei ungleichen Baenken kein Fehlalarm',s('lt_st')==2,'Antwort %d / %d'%(s('lt_d1'),s('lt_d2')))
cfg,st,tr=tausch(1); f=fehler(); check('Vertauschte Sonden: erkannt und gemeldet',s('lt_st')==3 and DT['TAUSCH'] in f,'Antwort %d / %d'%(s('lt_d1'),s('lt_d2')))
a=(sf(200),sf(202)); check('  Regelung und Lernwerte beider Baenke aus',a==(0,0) and s('halt')==1 and s('mul')==0,str(a))
zuendung(cfg,0,4000)
cfg=start(((0,2200),),lt,tps=30,mapk=50); Bank.z=None; w=ecu().obd(); check('  steht als P0040 im Speicher',any(x[2]=='P0040' for x in w),str(w)); banken(6500,1); check('  naechste Fahrt: Regler bleibt bis zum neuen Test aus',s('halt')==1 and sf(200)==0)
L.sim_laufzeit(61000); banken(12000,0); check('  nach dem Umstecken: Test gut, Regelung wieder frei',s('lt_st')==2 and s('halt')==0 and DT['TAUSCH'] not in fehler())
def ltv(c): lt(c); c.lam_limit_pct=25; c.lam_ki=20
neu(); bus_aus(); Bank.z=None; cfg=start(((0,2200),),ltv,tps=30,mapk=50); banken(30000,1,(0.02,-0.01)); a=(sf(200),sf(202)); L.sim_laufzeit(61000); banken(12000,1,(0.02,-0.01))
check('Regler schon auseinandergelaufen: trotzdem erkannt',abs(a[0]-a[1])>100 and s('lt_st')==3,'vorher %+.1f / %+.1f %%'%(a[0]/10,a[1]/10))
def einbank(c): lt(c); c.lam_on=1
cfg,st,tr=tausch(0,mod=einbank); check('Eine Sonde: kein Test',set(st)=={0})
def aus_(c): lt(c); c.lt_on=0
cfg,st,tr=tausch(1,mod=aus_); check('Ab Werk aus: kein Test, kein Eingriff',set(st)=={0} and s('halt')==0)
cfg,st,tr=tausch(0,ms=2500); a=(s('lt_st'),s('lt_dir')); setze(cfg,tps=90,mapk=95); Bank.z=None; banken(150,0); b=(s('lt_st'),s('lt_dir')); check('Gasstoss: Eingriff nach hoechstens 0,15 s weg',a[0]==1 and a[1]!=0 and b==(0,0),'%s -> %s'%(a,b))
P=[(0,2200),(8500,2200),(8600,3000),(40000,3000)]; cfg,st,tr=tausch(0,ms=4000,pts=P); check('Drehzahl aendert sich: Abbruch',s('lt_dir')==0 and s('lt_vers')>=1,'%d Abbrueche'%s('lt_vers')); banken(20000,0); check('  spaeter bei Ruhe neu und fertig',s('lt_st')==2)
neu(); bus_aus(); cfg=start(((0,2200),),lt,tps=30,mapk=50)
for _ in range(65): rx(0x1F2,1000,1000); go(100)
L.sim_laufzeit(61000); w=set()
for _ in range(600): rx(0x1F2,1000,1000); go(100); w.add(s('lt_st'))
check('Keine Antwort der Sonden: nicht eindeutig, kein Fehler, nach drei Versuchen Schluss',s('lt_st')==4 and s('lt_vers')==3 and DT['TAUSCH'] not in fehler(),str(w))
bus_aus()
# Kat- und Sondentest halten die Tankentlueftung zu
def ktt(c): kt(c); c.tev_out=OUT['X3_21']; c.tev_kf=mkkf(lambda r,l:60)
cfg=kat(60,ktt,515); check('Kattest wird auch mit Tankentlueftung (60 s auf, 20 s zu) fertig',s('kat_fertig')==1,'TEV %d'%out('X3_21')); bus_aus()
ende()
