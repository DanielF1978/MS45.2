"""Klopfregelung ab Version 27 und das Verfahren der Serie ab Version 28: Schwellenkennfeld, Korrektur je Zylinder, Messfenster, schnelle Lastwechsel, Nachfuehrung
des Grundpegels, feine Adaption, Oktanfaktor und sein Ruecksetzen, vorbeugende Ruecknahme beim Gasstoss. Nur Modell: Klopfsignal und Geraeusch sind angenommen."""
from serie_t import *
import random
K=L.sim_klopf; KS=L.sim_klopf_set
RET=lambda i:L.sim_knk(0,i); ANZ=lambda:L.sim_knk(1,0)
N=C.c_uint32.in_dll(L,'sim_knk_n'); TX=(C.c_uint8*5).in_dll(L,'sim_knk_tx')
def neu(): L.sim_ee_reset(0xFF)
def ein(**kw):
    def mod(c):
        T.set_an(c,c.ch_knk,240); c.knk_on=1; c.knk_min_rpm=1000; c.knk_recover=5; c.rev_limit=9000
        for k,v in kw.items():
            if k=='knk_zyl': c.knk_zyl[:]=v
            elif k=='nocke': c.cam_on=1; c.cam_ch=10; c.cam_rising=1; c.cam_angle=900
            elif k!='zw2': setattr(c,k,v)
        if 'zw2' in kw:
            c.adv=sim.mkzw(lambda r,l:15); c.adv2=sim.mkzw(lambda r,l:15+kw['zw2'])
    return mod
def fahre(cfg,ms,pegel,je=None):
    """pegel(n, Zylinder) -> Pegel 0..255 im Fenster Nummer n. Zylinder ohne Nockengeber: erster der Lage"""
    t=L.sim_time()+ms*1000
    while L.sim_time()<t:
        k=N.value; go(0.4)
        if N.value!=k: fahre.n+=1; T.set_an(cfg,cfg.ch_knk,pegel(fahre.n,K(7))*4)
fahre.n=0
def setkf(c,f): c.knk_thr_kf=sim.mkkf(f,load=sim.KNK_LAST,rpm=sim.KNK_RPM)
ruhe=lambda n,z:60

# 1 Neutral: Kennfeld und Fensterlinien mit den Werten der Kennlinie ergeben dasselbe Verhalten
def spur(**kw):
    neu(); cfg=start(((0,2500),(1500,5500)),ein(**kw),mapk=80,warte=500); T.set_an(cfg,cfg.ch_knk,240); rnd=random.Random(5); fahre.n=0
    fahre(cfg,1500,lambda n,z:rnd.choice((55,60,65,70,150)) if n>20 else 60); return ANZ(),[RET(i) for i in range(4)],[K(20+i) for i in range(12)]
a=spur(); b=spur(knk_kf=1,knk_win=1)
check('Kennfeld und Fensterlinien aus der Kennlinie: gleiches Ergebnis',abs(a[0]-b[0])<=2 and a[0]>10 and all(abs(x-y)<=20 for x,y in zip(a[1],b[1])),'%s / %s'%(a[:2],b[:2]))

# 2 Schwelle ueber der Last, Korrektur je Zylinder
def pruef(mapk,**kw):
    neu(); cfg=start(((0,3000),),lambda c:(ein(knk_kf=1,**kw)(c),setkf(c,lambda r,l:150/2 if l<70 else 250/2)),mapk=mapk,warte=500); T.set_an(cfg,cfg.ch_knk,240)
    if kw.get('nocke'): L.sim_cam(10,90,180)
    fahre(cfg,700,ruhe); n=ANZ(); fahre(cfg,300,lambda n,z:120); return ANZ()-n,K(3),cfg
x=pruef(50); y=pruef(95)
check('Kennfeld: Pegel 200 % klopft bei 50 kPa, nicht bei 95 kPa',x[0]>5 and x[1]==150 and y[0]==0 and y[1]==250,'Schwelle %d / %d %%'%(x[1],y[1]))
x=pruef(95,knk_zyl=(-30,0,0,-30,0,0),knk_recover=255); r=[RET(i) for i in range(4)]
check('  Zylinder 1 und 4 um 30 % empfindlicher: nur dort Ruecknahme',r[0]>0 and r[3]>0 and not r[1] and not r[2],str(r))
x=pruef(95,knk_zyl=(-30,0,0,0,0,0),knk_recover=255); r=[RET(i) for i in range(4)]
check('  ohne Nockengeber zaehlt der unempfindlichere des Paars',not any(r),str(r))
x=pruef(95,knk_zyl=(-30,0,0,0,0,0),knk_recover=255,nocke=1); r=[RET(i) for i in range(4)]
check('  mit Nockengeber jeder Zylinder fuer sich',r[0]>0 and not any(r[1:]),str(r))

# 3 Messfenster ueber der Drehzahl
def fenster(rpm,**kw):
    neu(); cfg=start(((0,rpm),),lambda c:(ein(knk_win=1)(c),setattr(c,'knk_win_a',curve([(3000,60),(5000,120)])),setattr(c,'knk_win_l',curve([(3000,480),(5000,kw.get('l',600))]))),warte=700)
    n=C.c_int.in_dll(L,'nev').value; ev=[e for e in (T.Ev*n).in_dll(L,'ev') if e.mod==0 and e.ch==15][-12:]
    p=[(a.angle%180,b.angle-a.angle) for a,b in zip(ev,ev[1:]) if a.level and not b.level]; return sum(x for x,_ in p)/len(p),sum(x for _,x in p)/len(p)
for rpm,s0,l0 in ((3000,6,48),(4000,9,54),(6000,12,60)):
    x=fenster(rpm); check('Messfenster bei %d/min: ab %d Grad, %d Grad lang'%(rpm,s0,l0),abs(x[0]-s0)<2.5 and abs(x[1]-l0)<2.5,'%.1f / %.1f'%x)

# 4 Geraeuschsprung ohne Klopfen: der Grundpegel muss nachkommen
def sprung(nachf):
    neu(); cfg=start(((0,3000),),ein(knk_nachf=nachf),mapk=80,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,700,ruhe); fahre(cfg,6000,lambda n,z:120)
    n=ANZ(); fahre(cfg,1000,lambda n,z:120); return ANZ()-n,RET(0)
x=sprung(0); y=sprung(2)
check('Geraeusch verdoppelt sich: ohne Nachfuehrung dauernd "Klopfen" (wie bisher)',x[0]>50 and x[1]==100,'%d je s, %.1f Grad'%(x[0],x[1]/10))
check('  mit Nachfuehrung faengt sich die Erkennung',y[0]==0 and y[1]<100,'%d je s, %.1f Grad'%(y[0],y[1]/10))
neu(); cfg=start(((0,3000),),ein(knk_nachf=2),mapk=80,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,700,ruhe); n=ANZ(); fahre(cfg,5000,lambda n,z:200 if n%5==0 else 60)
check('  echtes Klopfen in jedem 5. Fenster wird weiter erkannt',ANZ()-n>=0.95*5*20,'%d von %d'%(ANZ()-n,100))

# 5 schneller Lastwechsel
def wechsel(**kw):
    neu(); cfg=start(((0,3000),),ein(**kw),mapk=50,tps=15,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,700,ruhe); n=ANZ(); z=K(6)
    setze(cfg,mapk=95,tps=80); fahre(cfg,1500,lambda n,z:112); return ANZ()-n,K(6)-z,cfg
x=wechsel(); y=wechsel(knk_dyn_last=15,knk_dyn_ms10=30,knk_dyn_thr=60); z=wechsel(knk_dyn_tps=20,knk_dyn_ms10=30,knk_dyn_thr=255)
check('Gasstoss mit mehr Geraeusch: bisher Fehlalarm',x[0]>5 and x[1]==0,'%d'%x[0])
check('  Schwelle angehoben: kein Fehlalarm, ein Wechsel gezaehlt',y[0]==0 and y[1]==1,'%d, %d'%y[:2])
check('  ganz ausgeblendet, ausgeloest von der Klappe',z[0]==0 and z[1]==1,'%d, %d'%z[:2])
n=ANZ(); fahre(z[2],500,lambda n,z:255 if n%4==0 else 112); check('  danach wird wieder gewertet',ANZ()-n>5 and K(2)==0,'%d'%(ANZ()-n))
neu(); cfg=start(((0,3000),),ein(knk_dyn_last=15,knk_dyn_ms10=30,knk_dyn_thr=60),mapk=50,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,700,ruhe); setze(cfg,mapk=95); n=ANZ(); fahre(cfg,300,lambda n,z:200)
check('  hartes Klopfen waehrend des Wechsels wird trotzdem erkannt',ANZ()-n>3,'%d'%(ANZ()-n))

# 6 feine Adaption
F=lambda l,r:K(100+8*l+r)
def aus(cfg): kl15(cfg,0); go(3000)
neu(); kf=dict(kal_on=2,kal_max=60,kal_zyl=30,knk_recover=200)
cfg=start(((0,3000),),ein(**kf),mapk=90,tps=80,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,700,ruhe); fahre(cfg,8000,lambda n,z:200 if n%3==0 else 60)
v=F(4,3); fahre(cfg,100,ruhe)
check('Feine Adaption: nur die naechste Stuetzstelle lernt',10<=v<=60 and sum(F(l,r) for l in range(6) for r in range(8))==v,'%.1f Grad bei 3000/min und 90 %%'%(v/10))
check('  und wird vorab abgezogen',abs(s('sf_adv')+v)<=1,str(s('sf_adv')))
v=F(4,3); aus(cfg); e=bytes((C.c_uint8*4096).in_dll(L,'sim_ee')); check('  beim Abstellen gesichert, Nachbarbloecke unveraendert',e[0x980:0x982]==b'AF' and s('nv')==0 and e[0x980+4+8*4+3]==v and F(4,3)==v)
cfg=start(((0,3400),),ein(**kf),mapk=90,tps=80,warte=1500); check('  nach dem Einschalten da, dazwischen gemittelt',0<=v-F(4,3)<=2 and abs(s('sf_adv')+v/2)<=2,'%d von %d'%(-s('sf_adv'),v))
m=Modell(Draht()); m.adaption_loeschen(); go(200); check('  Loeschbefehl loescht auch diese Werte',F(4,3)==0)
neu(); cfg=start(((0,3000),),ein(nocke=1,**kf),mapk=90,tps=80,warte=500); L.sim_cam(10,90,180); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,900,ruhe); fahre(cfg,12000,lambda n,z:200 if z==2 else 60)
x=[K(10+i) for i in range(4)]; check('Ein Zylinder klopft staerker: eigener Lernwert',x[2]>=5 and not x[0] and not x[1] and not x[3],str(x)); check('  wirkt nur auf diesen Zylinder',[L.sim_sf(210+i) for i in range(4)]==[-i for i in x])

# 7 Oktanfaktor
ro=dict(ron_on=2,ron_start=100,ron_last=70,ron_s=1,knk_recover=1,zw2=6,ncyl=4)
def winkel(cfg): return s('adv')/10
neu(); w=[]
for f in (0,100,200):
    cfg=start(((0,3000),),ein(ron_on=1,ron_start=f,zw2=6),mapk=90,tps=80,warte=4000); w.append(winkel(cfg))
check('Fester Oktanfaktor 0, 50, 100 %: Winkel zwischen beiden Kennfeldern',abs(w[1]-w[0]-3)<=.2 and abs(w[2]-w[0]-6)<=.2,str(w))
del ro['ncyl']
neu(); cfg=start(((0,3000),),ein(**ro),mapk=90,tps=80,warte=1500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,2500,ruhe); a=K(0)
fahre(cfg,8000,lambda n,z:200 if n%3==0 else 60); b=K(1)-1; go(300); check('Klopfen senkt den Faktor rasch',a>=100 and b<=50 and abs(K(0)-b)<=10,'%.0f -> %.0f %%'%(a/2,b/2))
fahre(cfg,6000,ruhe); c0=K(1)-1; fahre(cfg,10000,ruhe); d=K(1)-1; check('  ruhiger Lauf unter Last hebt ihn langsam',8*2<=d-c0<=11*2,'%.0f -> %.0f %%'%(c0/2,d/2))
d=K(1)-1; aus(cfg); cfg=start(((0,3000),),ein(**ro),mapk=90,tps=80,warte=2500); check('  bleibt gespeichert',0<=K(1)-1-d<=6 and abs(K(0)-K(1)+1)<=2,'%d, vorher %d'%(K(1)-1,d)); d=K(1)-1
T.set_an(cfg,cfg.ch_knk,240); setze(cfg,mapk=50); fahre(cfg,3000,ruhe); check('  bei Teillast wird nicht hoeher gelernt',K(1)-1==d)
setze(cfg,mapk=90); fahre(cfg,6000,lambda n,z:0); check('Sensorfehler: Kennfeld fuer wenig Oktan',L.sim_knk(2,0)==1 and K(0)==0,'Faktor %d'%K(0))
neu(); cfg=start(((0,3000),),ein(**dict(ro,ron_start=20,kal_on=2,kal_max=60)),mapk=90,tps=80,warte=1500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,2500,ruhe); fahre(cfg,2500,lambda n,z:200 if n%3==0 else 60); a=(K(1)-1,F(4,3)); fahre(cfg,6000,lambda n,z:200 if n%3==0 else 60)
check('Reihenfolge: erst Oktanfaktor, dann Adaption am Betriebspunkt',a[1]<=2 and K(1)==1 and F(4,3)>=4,'%s -> %s'%(a,(K(1)-1,F(4,3))))
neu(); cfg=start(((0,3000),),ein(**dict(ro,knk_on=0)),mapk=90,tps=80,warte=2500); check('Klopfregelung aus: gelernter Faktor wirkt nicht',K(0)==0)

# 8 K-Line und Plausibilitaet
v=start(((0,3000),),ein(ron_on=1,ron_start=80,knk_kf=1),mapk=90,warte=1500); T.set_an(v,v.ch_knk,240); fahre(v,500,ruhe); m=Modell(Draht()); m.klopf(); fahre(v,300,lambda n,z:90); x=m.klopf()
check('Klopfwerte ueber die K-Line',x['ron']==40 and x['schwelle']==K(3) and x['fenster']==(12.0,42.0) and 120<=max(x['spitze'])<=160 and 55<=x['grund'][0]<=95 and len(x['fein'])==6,str((x['ron'],x['schwelle'],x['spitze'],x['grund'])))
L.kl_plausibel.argtypes=[C.c_void_p]; g=lambda mod:(lambda c:(mod(c),L.kl_plausibel(C.create_string_buffer(bytes(c),C.sizeof(c))))[1])(sim.config())
def z0(c): c.knk_kf=1; c.knk_thr_kf.v[3][3]=54
def l0(c): c.knk_win=1; c.knk_win_l.y[2]=90
check('Unplausibles wird abgelehnt: Schwelle unter 110 %, Fenster zu kurz, Oktanfaktor ueber 100 %',g(lambda c:None) and not g(z0) and not g(l0) and not g(lambda c:setattr(c,'ron_start',201)))
# 9 Version 28: Grundpegel wie Serie
gp=dict(knk_gp=1,knk_gp_n=18,knk_gp_dyn=50); vier=lambda y:k4(*[(r,y) for r in (1000,2000,3500,5000)])
def klopfer(folge,**kw):
    """folge(n) nach ruhigem Lauf; Klopfer und Grundpegel danach"""
    neu(); cfg=start(((0,3000),),ein(**dict(gp,**kw)),mapk=80,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,1500,ruhe); n=ANZ(); fahre.n=0; fahre(cfg,2000,folge); return ANZ()-n,max(K(20+i) for i in range(12))/16,cfg
x=klopfer(lambda n,z:120); check('Grundpegel wie Serie: doppeltes Geraeusch, die Erkennung faengt sich rasch',4<=x[0]<=60 and x[1]>85,'%d Klopfer, Grundpegel %.0f'%x[:2])
y=klopfer(lambda n,z:200 if n//2%4==0 else 60); check('  einzelne Klopfer (jedes 4. Arbeitsspiel) werden alle erkannt, Grundpegel bleibt',y[0]>=.9*2000*3000/60000*2/4 and y[1]<75,'%d, Grundpegel %.0f'%y[:2])
a=klopfer(lambda n,z:120,knk_gp_n=5); check('  Tempo einstellbar: langsamer nachgefuehrt meldet laenger',a[0]>x[0]*1.5,'%d gegen %d'%(a[0],x[0]))

# 10 schneller Wechsel ueber Drehzahlanstieg und Lastsprung
def an(pts,**kw):
    neu(); cfg=start(pts,ein(**dict(gp,**kw)),mapk=50,tps=15,warte=500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,500,ruhe); return cfg
cfg=an(((0,2500),(1000,2500),(1500,4500),(2500,4500)),knk_dyn_n=curve([(1000,2000),(6000,2000)])); fahre(cfg,300,ruhe); a=K(2); fahre(cfg,500,ruhe); fahre(cfg,300,ruhe); b=K(6)
check('Drehzahlanstieg 4000/min je s loest den schnellen Wechsel aus, danach wieder aus',b==1 and K(2)==0,'%d erkannt'%b)
cfg=an(((0,2500),(1000,2500),(3000,4500)),knk_dyn_n=curve([(1000,2000),(6000,2000)])); fahre(cfg,1500,ruhe); check('  1000/min je s noch nicht',K(6)==0,str(K(6)))
cfg=an(((0,3000),),knk_dyn_l=vier(10),knk_dyn_z=vier(12)); setze(cfg,mapk=95); d=[]
for _ in range(60): go(4); d.append(K(2))
check('Lastsprung loest aus und haelt 12 Zuendungen (120 ms bei 4 Zylindern)',K(6)==1 and 25<=max(d)<=30 and d[-1]==0 and 22<=sum(x>0 for x in d)<=40,'%d x 4 ms'%sum(x>0 for x in d))
setze(cfg,mapk=50); fahre(cfg,300,ruhe); check('  fallende Last nicht',K(6)==1)

# 11 vorbeugende Ruecknahme beim Gasstoss
gz=dict(gst_on=1,gst_gas=vier(250),gst_druck=vier(0),gst_zw=mkkf(lambda r,l:100,load=sim.KNK_LAST,rpm=sim.KNK_RPM),gst_iat98=k4((20,0),(40,20),(60,30),(80,50)),gst_iat91=k4((20,40),(40,60),(60,80),(80,100)),
    gst_v=k4((0,100),(30,50),(80,40),(200,30)),gst_dly=vier(3),gst_act=vier(12),gst_wait=vier(20),gst_inc=vier(100))
def stoss(tps=60,iat=60,pts=((0,3000),),ms=700,**kw):
    neu(); cfg=start(pts,ein(**dict(gz,**kw)),mapk=60,tps=20,iat=iat,warte=1500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,500,ruhe); z0=s('adv'); setze(cfg,tps=tps); g=[]; w=[]
    for _ in range(ms//4): go(4); g.append(K(8)); w.append(z0-s('adv'))
    return cfg,g,w
cfg,g1,w=stoss(); an_=[i for i,x in enumerate(g1) if x]
check('Gasstoss: 8,0 Grad bei 60 Grad C und wenig Oktan',max(g1)==80 and 76<=max(w)<=84,'%.1f / %.1f Grad'%(max(g1)/10,max(w)/10))
check('  beginnt nach 3 Zuendungen, haelt 12, baut mit 1 Grad je Zuendung ab',5<=an_[0]<=22 and 26<=sum(x==80 for x in g1)<=34 and 45<=len(an_)<=56,'ab %d ms, voll %d ms, gesamt %d ms'%(an_[0]*4,sum(x==80 for x in g1)*4,len(an_)*4))
r=[RET(i) for i in range(4)]; check('  kein Klopfen gemeldet, Ruecknahme danach null',not any(r) and g1[-1]==0)
x=max(stoss(iat=20)[1]); y=max(stoss(iat=20,ron_on=1,ron_start=200)[1]); z=max(stoss(iat=60,ron_on=1,ron_start=100)[1]); check('  Anteil nach Ansaugluft und Oktanfaktor',x==40 and y==0 and z==55,str((x,y,z)))
check('  langsames Gasgeben loest nicht aus',not any(stoss(tps=24)[1])); check('  aus ohne Klopfregelung oder ohne gst_on',not any(stoss(knk_on=0)[1]) and not any(stoss(gst_on=0)[1]))
cfg,_,_=stoss(ms=300); setze(cfg,tps=20); go(60); setze(cfg,tps=60); g=[]
for _ in range(12): go(4); g.append(K(8))
check('  in der Pause danach kein zweites Mal',K(9)==4 and not any(g),'Zustand %d'%K(9))
neu(); cfg=start(((0,3000),),ein(**dict(gz,gst_gas=vier(0),gst_druck=vier(300))),mapk=40,iat=60,warte=1500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,300,ruhe); setze(cfg,mapk=95); g=[]
for _ in range(60): go(4); g.append(K(8))
check('  Ausloesung ueber den Saugrohrdruck',max(g)==80,'%.1f Grad'%(max(g)/10))
def halten(**kw):
    neu(); cfg=start(((0,3000),),ein(knk_recover=3,**kw),mapk=60,tps=20,iat=60,warte=1500); T.set_an(cfg,cfg.ch_knk,240); fahre(cfg,500,ruhe); fahre(cfg,60,lambda n,z:200); T.set_an(cfg,cfg.ch_knk,240); setze(cfg,tps=60); go(40); a=RET(0); go(100); return a,RET(0)
x=halten(**gz); y=halten(); check('  Klopfruecknahme wird solange nicht abgebaut',x[0]==x[1]>0 and y[1]<y[0],'%s, ohne %s'%(x,y))

# 12 Oktanfaktor zuruecksetzen: Tanken, Schalter, Tuner
RO=dict(ron_on=2,ron_start=200,ron_last=70,ron_s=1,zw2=6,ron_tank_l=3,ron_tank_ds=30,aus_tank_ch=candef.GROESSEN['aux1'])
def tk(**kw):
    def mod(c):
        ein(**dict(RO,**kw))(c); can(c); candef.set_frame(c,4,'rx',0x613,ms=2000); candef.set_sig(c,5,4,2,'lo7','aux1'); c.sw_ron.src=6; c.sw_ron.arg=0
    return mod
def kombi(ms,liter,kmh=None,bit7=0,sw=0):
    """Kombi meldet den Tankinhalt; liter: Zahl oder Funktion der ms"""
    for t in range(0,ms,100):
        l=liter(t) if callable(liter) else liter
        if l is not None: L.sim_can_rx(0,0x613,0,8,bytes((0x10,0x27,round(l)|(128 if bit7 else 0),0,0,0,0,0)),2.0)
        if kmh is not None: rx(0x1F0,kmh)
        rx(0x1F1,sw); go(100)
def steht(gel=60,tank=20,**kw):
    """Zuendung ein, Motor steht, Faktor gelernt, letzter Tankinhalt bekannt"""
    neu(); cfg=start(((0,0),),tk(**kw),mapk=98,tps=0,warte=300); KS(1,gel+1); KS(16,tank); return cfg
steht(); kombi(4500,45); check('Tanken bei Zuendung aus (20 auf 45 l): Oktanfaktor zurueck auf den Startwert',K(1)==0 and K(17)==1 and K(18)==1 and K(16)==45,'gelernt %d, Tank %d'%(K(1),K(16)))
steht(); kombi(2500,45); check('  aber erst nach 3 s ruhiger Anzeige',K(1)==61)
steht(); kombi(4500,23); check('  3 l mehr reichen nicht',K(1)==61 and K(16)==20); steht(); kombi(4500,24); check('  4 l mehr schon',K(1)==0)
steht(tank=2); kombi(4500,5,bit7=1); check('  Reserveleuchte (Bit 7) zaehlt nicht zum Inhalt',K(1)==61 and K(16)==2,str(K(16)))
steht(); kombi(4500,None); a=K(1); kombi(4500,0); b=K(1); kombi(4500,127); check('  ohne Botschaft oder mit ungueltigem Wert passiert nichts',a==b==K(1)==61 and K(16)==20)
steht(tank=0); kombi(4500,45); check('  erster Wert ueberhaupt wird nur gemerkt',K(1)==61 and K(16)==45)
steht(ron_tank_l=0); kombi(4500,45); check('  abschaltbar',K(1)==61)
schwapp=lambda t:30+8*((t//300)%3-1)
def faehrt(**kw):
    neu(); cfg=start(((0,2000),),tk(**kw),mapk=40,tps=10,warte=1500); KS(1,61); KS(16,20); return cfg
cfg=faehrt(); kombi(6000,schwapp,kmh=80); a=(K(1),K(18)); kombi(5000,36,kmh=0); check('Fahrt mit schwappendem Tank, danach Stand: kein Fehlalarm, Stand neu gemerkt',a[0]>=61 and K(18)==0 and K(16)==36,str((a,K(16))))
kombi(4500,42,kmh=0); a=K(18); kombi(4500,50,kmh=0); check('  Tanken mit laufendem Motor: erst ab dem dreifachen Anstieg',a==0 and K(18)==1 and K(16)==50,'nach +6 l %d, nach +14 l %d'%(a,K(18)))
cfg=faehrt(); kombi(2000,33,kmh=50); kl15(cfg,0); kombi(3000,33); e=bytes((C.c_uint8*4096).in_dll(L,'sim_ee')); check('  beim Abstellen wird der Stand gesichert',e[0x980+4+48+7]==33,str(e[0x980+4+48+7]))
steht(); kombi(500,20); kombi(300,20,sw=1); a=K(18),K(1),K(17); kombi(500,20,sw=1); b=K(18); kombi(300,20); kombi(300,20,sw=1); check('Schalter: setzt einmal je Betaetigung zurueck',a==(1,0,2) and b==1 and K(18)==2,str((a,b,K(18))))
steht(); KS(100,40); m=Modell(Draht()); m.oktan_neu(); go(200); x=m.klopf(); check('Tuner: setzt nur den Oktanfaktor zurueck, Klopfadaption bleibt',K(1)==0 and x['ron_gelernt'] is None and x['tank']==20 and x['ron_grund']==3 and F(0,0)==40,str((x['tank'],x['ron_grund'],F(0,0))))
def kaltstart(clt,**kw): neu(); cfg=start(((0,0),(3000,0),(3500,1000),(6000,1000)),tk(**kw),mapk=60,clt=clt,warte=300); KS(1,1); go(4500); return K(1)-1
x=(kaltstart(20,knk_gp=1,knk_gp_n=18,knk_gp_dyn=50),kaltstart(90,knk_gp=1,knk_gp_n=18,knk_gp_dyn=50),kaltstart(20)); check('Kalter Start: 3 % naeher an 98 wie in der Serie, warm und ohne Serienverfahren nicht',x==(6,0,0),str(x))
pl=lambda mod:(lambda c:(mod(c),L.kl_plausibel(C.create_string_buffer(bytes(c),C.sizeof(c))))[1])(sim.config())
check('Plausibilitaet: Grundpegel, der nie folgt, wird abgelehnt',not pl(lambda c:(setattr(c,'knk_gp',1),setattr(c,'knk_gp_n',0))) and pl(lambda c:(setattr(c,'knk_gp',1),setattr(c,'gst_on',1))))
ende()
