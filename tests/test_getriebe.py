"""Getriebe-Vorlagen: ganze Firmware gegen die TouCAN-Nachbildung. Erwartungswerte stehen hier
unabhaengig von candef.py; die 0x0B5-Rahmen sind durch Emulation ermittelt."""
exec(open('test_can.py').read().split('# ab Werk aus')[0])
def summe(cid,d,at=0):
    s=cid+sum(b for i,b in enumerate(d) if i!=at); return ((s>>8)+(s&255))&255
def crc(ident,d):
    x=0
    for b in [ident&255,ident>>8]+list(d[1:]):
        x^=b
        for _ in range(8): x=((x<<1)^0x1D)&255 if x&128 else (x<<1)&255
    return x
def u12h(d,p): return d[p]>>4|d[p+1]<<4
def u12(d,p): return d[p]|(d[p+1]&15)<<8
def last(cid,bus=0): return bytes(von(cid,bus)[-1].d[:von(cid,bus)[-1].dlc])
def mit(name,warte=1500,bus=0):
    def mod(k): k.can_on[bus]=1; candef.getriebe(k,name,bus);
    return start(mod,warte=warte)
def anf(e,cid,data,n=30):               # Anforderung wiederholt senden, dann Live-Werte; 0x0B5 mit laufendem Zaehler
    for i in range(n):
        d=bytearray(data)
        if cid==0x0B5: alt=d[0]==summe(cid,d); d[1]=d[1]&0xF0|i%15; d[0]=summe(cid,d)^(0 if alt else 1)
        rx(0,cid,bytes(d)); L.sim_go(10.0)
    return e.live()

for name in ('gs20','gs860','6hp-can11h'):
    cfg,e=mit(name); v=e.live(); pct=v['moment_pct']
    a,b,c=last(0x316),last(0x329),last(0x545)
    check(name+': 0x316 Drehzahl und Moment',abs((a[2]|a[3]<<8)/6.4-v['rpm'])<=2 and a[0]==5 and abs(a[1]*0.39-pct)<=1.5 and a[1]==a[4]==a[7] and pct>10,'%s  %d %%'%(a.hex(),pct))
    check(name+': 0x329 Temperatur, Pedal, Lauf-Bit',abs(b[1]*0.75-48-80)<=2 and b[3]==0x10 and abs(b[5]*0.39-v['tps_pct'])<=1.5,b.hex())
cfg,e=mit('gs20'); v=e.live(); nm=v['moment_nm']
v=anf(e,0x43F,[3,0,0,0xFF,0,0,0,0])
check('CAN11H: 0xFF = keine Anforderung, Gang 3 gelesen',v['tq_ret_01']==0 and v['gear']==3,'ret %d gang %d'%(v['tq_ret_01'],v['gear']))
v=anf(e,0x43F,[7,0,0,0xFF,0,0,0,0])
check('CAN11H: Gangwert 7 = R, kein Vorwaertsgang',v['gear']==-2 and v['gang']==0,'gear %d gang %d'%(v['gear'],v['gang']))
roh=int(nm*0.7*256/300)
v=anf(e,0x43F,[3,0,0,roh,0,0,0,0])
check('CAN11H: Anforderung 70 % nimmt Zuendung zurueck',v['tq_ret_01']>0 and v['moment_nm']<=nm*0.75,'%d -> %d Nm, %d/10 Grad'%(nm,v['moment_nm'],v['tq_ret_01']))
L.sim_go(400.0)
check('CAN11H: Botschaft weg = Eingriff endet',e.live()['tq_ret_01']==0)

for name in ('6hp-bn2000','dkg'):
    cfg,e=mit(name); v=e.live()
    for cid in (0x0A8,0x0A9,0x0AA):
        m=von(cid,seit=L.sim_time()-4e5); d=[bytes(x.d) for x in m]
        al=[x[1]&15 for x in d]
        check(name+': 0x%03X Pruefsumme und Alive 0..14'%cid,all(x[0]==summe(cid,x) for x in d) and max(al)<=14 and all((q-p)%15==1 for p,q in zip(al,al[1:])),d[-1].hex())
    a=last(0x0A8); c=last(0x0AA)
    check(name+': Moment, Drehzahl, Pedal',abs(u12h(a,1)*0.5-v['moment_nm'])<=2 and abs((c[4]|c[5]<<8)/4-v['rpm'])<=2 and abs(u12h(c,1)*0.5-v['moment_nm'])<=2 and abs(c[3]*0.39-v['tps_pct'])<=1.5 and c[6]==0x94,'%s %s'%(a.hex(),c.hex()))
    b=last(0x0A9)
    check(name+': 12-Bit-Felder mit Vorzeichen in 0x0A9',u12(b,2)==0xFD8 and u12h(b,3)==600 and u12(b,5)==0xFD8,b.hex())

cfg,e=mit('6hp-bn2000'); nm=e.live()['moment_nm']
ECHT=['B3 FE 7F FF 07 00 00 78','EB A1 05 FF 17 00 00 78','F8 98 0B FF 27 00 00 78']
for t,soll,was in ((ECHT[0],-1,'ohne Eingriff'),(ECHT[1],-1,'Erhoehung (nicht unterstuetzt)'),(ECHT[2],92,'Reduzierung 92,5 Nm')):
    v=anf(e,0x0B5,bytes.fromhex(t.replace(' ','')),10)
    check('0x0B5 '+was,v['tqred']==soll,'tqred %d'%v['tqred']); L.sim_go(300.0)
bad=bytearray.fromhex(ECHT[2].replace(' ','')); bad[0]^=1
v=anf(e,0x0B5,bytes(bad),10)
check('0x0B5 mit falscher Pruefsumme wird verworfen',v['tqred']!=92 and v['tq_ret_01']==0)
v=anf(e,0x0BA,[0x07,0,0,0,0,0,0,0],10)
check('0x0BA Rohwert 7 = 3. Gang',v['gear']==3,'%d'%v['gear'])
cfg,e=mit('dkg'); v=anf(e,0x0B8,bytes.fromhex('%02x'%summe(0x0B8,[0,0x41,6,0,0,0,0,0])+'41060000000000'),10)
check('DKG: Momentenziel wird nur angezeigt, nicht umgesetzt',v['tqred']==50 and v['tq_ret_01']==0 and cfg.tq_req==0,'tqred %d'%v['tqred'])

cfg,e=mit('8hp',warte=3500); v=e.live()
for cid,ident,ms in ((0x0A5,9,20),(0x0D9,0x43,20),(0x0F3,0xA6,20),(0x3F9,0x37,1000)):
    d=[bytes(x.d) for x in von(cid)]
    check('8HP: 0x%03X CRC8 und Alive'%cid,len(d)>=3 and all(x[0]==crc(ident,x) for x in d) and all((x[1]&15)<=14 for x in d),'%d Stueck %s'%(len(d),d[-1].hex()))
a=last(0x0A5); b=last(0x0D9); f=last(0x0F3)
check('8HP: Moment, Drehzahl, Pedal',u12(a,2)==u12h(a,3) and abs(u12(a,2)/2-1023.5-v['moment_nm'])<=2 and abs((a[5]|a[6]<<8)/4-v['rpm'])<=2 and abs(u12(b,2)*0.025-v['tps_pct'])<=1.5 and abs(u12h(f,1)*10-v['rpm'])<=20,'%s %s %s'%(a.hex(),b.hex(),f.hex()))
for roh,soll in ((5,1),(10,6),(11,7),(12,8),(2,0),(0,0)):
    v=anf(e,0x0BA,[roh,0,0,0,0,0,0,0],10); L.sim_go(150.0); v=anf(e,0x0BA,[roh,0,0,0,0,0,0,0],15)
    gang=soll
    check('8HP: 0x0BA Rohwert %d = CAN-Gang %d, Motorkern %d'%(roh,roh-4,gang),v['gear']==roh-4 and v['gang']==gang,'gear %d gang %d'%(v['gear'],v['gang']))
# ---- 8HP: Momenteneingriff ueber 0x0B0 (Aufbau nach 8HP-TCU, Pruefsumme hier unabhaengig nachgerechnet) --------
def crck(k,d):                                  # CRC8 0x1D ueber Byte 1.., Endwert xor k
    x=0
    for b in d[1:]:
        x^=b
        for _ in range(8): x=((x<<1)^0x1D)&255 if x&128 else (x<<1)&255
    return x^k
def b0(i,art,luft=None,zuend=None,falsch=False):
    l=0xFFF if luft is None else int((luft+1023.5)*2); z=0xFFF if zuend is None else int((zuend+1023.5)*2)
    d=bytearray([0,(i%15)|(l&15)<<4,l>>4,z&255,z>>8&15,0x80,art,0])
    d[0]=crck(0x65,d)^(1 if falsch else 0); return bytes(d)
def eingriff(e,ms=200,**kw):
    for i in range(ms//10): rx(0,0x0B0,b0(i,**kw)); L.sim_go(10.0)
    return e.live()
cfg,e=mit('8hp',warte=3500)
check('8HP: Vorlage schaltet Anforderung in Nm, Einspritzausblendung und Winkelkennfeld ein',(cfg.tq_req,cfg.tq_cut,cfg.tq_adv_on)==(2,2,1),'%d %d %d'%(cfg.tq_req,cfg.tq_cut,cfg.tq_adv_on))
v=eingriff(e,art=0,luft=None,zuend=None); nm=v['moment_nm']; zw=v['adv_01']; c0=v['cuts']
check('8HP: ohne Anforderung kein Eingriff',v['tq_ret_01']==0 and v['tqred']<0,'ret %d tqred %d'%(v['tq_ret_01'],v['tqred']))
v=eingriff(e,art=2,luft=nm*0.85,zuend=nm*0.85)
check('8HP: kleine Reduzierung nur ueber die Zuendung',v['tq_ret_01']>0 and abs(v['tqred']-nm*0.85)<=2 and v['cuts']==c0 and v['moment_nm']<=nm*0.9,'%d -> %d Nm, %d/10 Grad'%(nm,v['moment_nm'],v['tq_ret_01']))
v=eingriff(e,ms=300,art=0); c0=v['cuts']
v=eingriff(e,ms=300,art=2,luft=0,zuend=0)
# mit Nockensignal (sequentiell): Einspritz- und Zuendimpulse an den Ausgaengen zaehlen
L.sim_cam.argtypes=[C.c_int,D,D]
def seqstart(mod=None):
    t_=(D*1)(0); r=(D*1)(3000); k=sim.config(); k.ase_ms=0; k.cam_on=1; k.cam_ch=10; k.cam_rising=1; k.cam_angle=900; k.can_on[0]=1
    candef.getriebe(k,'8hp',0)
    if mod: mod(k)
    seqstart.keep=(t_,r,k); L.sim_reset(t_,r,1,0,0,1); T.apply(k,20,60,80,20); L.sim_cam(10,90,180); L.sim_begin(C.byref(k)); L.sim_go(3500.0); return k,Modell(Draht())
def pulse(k,ab):                                # Einspritzungen und Funken seit ab
    n=C.c_int.in_dll(L,'nev').value; ev=(T.Ev*n).in_dll(L,'ev')
    return tuple(sum(1 for x in ev if x.us>=ab and x.level and x.mod==m and x.ch in list(ch)[:k.ncyl]) for m,ch in ((0,k.ch_inj),(1,k.ch_ign)))
def messen(k,e,**kw):
    v=eingriff(e,ms=100,**kw); ab=L.sim_time(); v=eingriff(e,ms=300,**kw); return v,pulse(k,ab)
cfg2,e2=seqstart(); ohne,(i0,z0)=messen(cfg2,e2,art=0); v,(i1,z1)=messen(cfg2,e2,art=2,luft=0,zuend=0)
check('8HP: grosse Reduzierung: volle Ruecknahme, der Rest faellt als Einspritzung aus, alle Funken bleiben',
      v['seq']==1 and v['tq_ret_01']==cfg2.tq_ret_max and abs(ohne['adv_01']-v['adv_01']-cfg2.tq_ret_max)<=10 and i1<i0/2 and abs(z1-z0)<=2,
      'Einspritzungen %d -> %d, Funken %d -> %d, Winkel %d -> %d'%(i0,i1,z0,z1,ohne['adv_01'],v['adv_01']))
def funke(k): k.tq_cut=1
cfg2,e2=seqstart(funke); _,(i0,z0)=messen(cfg2,e2,art=0); v,(i1,z1)=messen(cfg2,e2,art=2,luft=0,zuend=0)
check('8HP: wahlweise Funken auslassen: Einspritzung bleibt',z1<z0/2 and abs(i1-i0)<=2,'Einspritzungen %d -> %d, Funken %d -> %d'%(i0,i1,z0,z1))
def spaet(k): k.tq_adv_kf=sim.mkkf(lambda r,l:(10+16)*4)
cfg2,e2=seqstart(spaet); v,_=messen(cfg2,e2,art=2,luft=0,zuend=0)
check('8HP: Kennfeld begrenzt den spaetesten Winkel auf 10 Grad',abs(v['adv_01']-100)<=10 and v['cuts']>5,'adv %d, ausgelassen %d'%(v['adv_01'],v['cuts']))
# Zwischengas-Grenze nach Drehzahl (Serienwerte BMW)
cfg=sim.config(); candef.getriebe(cfg,'8hp',0)
kurve=lambda n: sim.L.curve_get(C.byref(cfg.tq_up_lim),n)
sim.L.curve_get.restype=C.c_int16
check('8HP: Vorlage traegt die Seriengrenze des Zwischengases ein',[kurve(n) for n in (1200,2000,3000,4000,5000,6000,6500)]==[50,50,40,30,20,10,10],str([kurve(n) for n in (1200,2000,3000,4000,5000,6000,6500)]))
cfg=sim.config()
check('Ab Werk begrenzt die Kennlinie nicht',list(cfg.tq_up_lim.y)==[250]*8)
cfg,e=mit('8hp',warte=3500)
v=eingriff(e,art=2,luft=0,zuend=0,falsch=True)
check('8HP: falsche Pruefsumme wird verworfen, Eingriff endet',v['tq_ret_01']==0,'ret %d'%v['tq_ret_01'])
for art in (8,9): 
    v=eingriff(e,art=0); v=eingriff(e,art=art,luft=nm*0.5,zuend=nm*0.5)
    check('8HP: Art %d = Reduzierung'%art,v['tq_ret_01']>0)
for art in (3,4,5,10,11):
    v=eingriff(e,art=0); v=eingriff(e,art=art,luft=nm*0.5,zuend=nm*0.5)
    check('8HP: unbekannte Art %d greift nicht ein'%art,v['tq_ret_01']==0 and v['tqred']<0 and v['tqup']<0,'tqred %d tqup %d'%(v['tqred'],v['tqup']))
v=eingriff(e,art=0); v=eingriff(e,art=1,luft=120,zuend=120)
check('8HP: Art 1 = Erhoehung (Zwischengas), keine Reduzierung',v['tqup']==120 and v['tqred']<0 and v['tq_ret_01']==0,'tqup %d tqred %d'%(v['tqup'],v['tqred']))
v=eingriff(e,art=0); v=eingriff(e,art=7,luft=90)
check('8HP: Art 7 = Erhoehung nur ueber Luft',v['tqup']==90 and v['tq_ret_01']==0,'tqup %d'%v['tqup'])
# Gang aus 0x1AF, weil das 8HP in den Mitschnitten kein 0x0BA sendet
def n1af(e,turb,ab,anz=0x80,n=25):
    for i in range(n):
        d=bytearray([0,i%15,0,0,0,0,0,0]); d[3:5]=(turb+2000).to_bytes(2,'little'); d[5:7]=(ab+2000).to_bytes(2,'little'); d[0]=crck(0x43,d); rx(0,0x1AF,bytes(d))
        p=bytearray([0,i%15,anz,0,0]); p[0]=crck(0x70,p); rx(0,0x3FD,bytes(p)); L.sim_go(20.0)
    return e.live()
cfg,e=mit('8hp',warte=3500)
for satz in ((4.714,3.143,2.106,1.667,1.285,1.000,0.839,0.667),(5.000,3.200,2.143,1.720,1.314,1.000,0.822,0.640)):
    ist=[n1af(e,int(1500*i),1500)['gang'] for i in satz]
    check('8HP: Gang aus Turbine/Abtrieb, 1. Gang %.2f'%satz[0],ist==[1,2,3,4,5,6,7,8],str(ist))
check('8HP: in N und R kein Gang',n1af(e,3000,1500,0x60)['gang']==0 and n1af(e,3000,1500,0x40)['gang']==0)
check('8HP: im Stand kein Gang',n1af(e,700,0)['gang']==0)
# angezeigter Gang aus 0x3FD (Byte 1 oben) hat Vorrang vor Turbine / Abtrieb
def n3fd(e,gang,anz=0x80,n=25):
    for i in range(n):
        d=bytearray([0,i%15,0,0,0,0,0,0]); d[3:5]=(int(1500*2.106)+2000).to_bytes(2,'little'); d[5:7]=(3500).to_bytes(2,'little'); d[0]=crck(0x43,d); rx(0,0x1AF,bytes(d))
        p=bytearray([0,gang<<4|i%15,anz,0,0]); p[0]=crck(0x70,p); rx(0,0x3FD,bytes(p)); L.sim_go(20.0)
    return e.live()['gang']
check('8HP: angezeigter Gang 1..8 aus 0x3FD',[n3fd(e,g) for g in range(1,9)]==list(range(1,9)))
check('8HP: ohne angezeigten Gang gilt Turbine/Abtrieb',[n3fd(e,0),n3fd(e,9)]==[3,3])
check('8HP: angezeigter Gang nur in D',n3fd(e,5,0x60)==0)
# Drehzahlgrenze an das Getriebe (0x3F9 Byte 7, 50 1/min je Stufe)
for grenze in (6800,5500):
    cfg,e=start(lambda k:(k.can_on.__setitem__(0,1),candef.getriebe(k,'8hp',0),setattr(k,'rev_limit',grenze)),warte=3500); d=last(0x3F9)
    check('8HP: 0x3F9 meldet die Drehzahlgrenze %d'%grenze,d[7]==grenze//50 and d[0]==crc(0x37,d),d.hex())
# Vorlage ueber die K-Line in das laufende Geraet
cfg,e=start(lambda k:k.can_on.__setitem__(0,1),warte=600)
candef.getriebe(e,'gs860'); L.sim_go(300.0)
check('Vorlage ueber K-Line gesetzt, sendet sofort',bool(von(0x316)) and e.get('tq_on')!=0)
# ---- 6HP-BN2000: was sonst CAS, DSC und die DME senden --------------------------------------
def s12(x): return x-4096 if x&0x800 else x
def mit2(mod=None,warte=1500):                  # Getriebe an Bus 0, Fahrzeug an Bus 1
    def f(k):
        k.can_on[0]=1; k.can_on[1]=1
        if mod: mod(k)
        candef.getriebe(k,'6hp-bn2000',0)
    return start(f,warte=warte)
def v153(kmh):
    r=int(kmh*16)<<3; return bytes([0,(r&255)|5,r>>8,0,0,0,0,0])
def fahr(e,kmh,ms=600,gang=None):
    for i in range(ms//10):
        rx(1,0x153,v153(kmh))
        if gang is not None: rx(0,0x0BA,[gang,0,0,0,0,0,0,0])
        L.sim_go(10.0)
    return e.live()
def abstand(cid):
    t=[x.us for x in von(cid)]; return (t[-1]-t[0])/(len(t)-1)/1000 if len(t)>1 else 0
cfg,e=mit2(); L.sim_go(600.0)
check('ohne Geschwindigkeit kein 0x1A0 und kein 0x0CE',not von(0x1A0) and not von(0x0CE))
d=[bytes(x.d[:x.dlc]) for x in von(0x130)]
def ck130(x):
    s=0x130+sum(x[:4])+(x[4]&15); s=((s>>8)+s)&255; return ((s>>4)+s)&15
check('0x130 Klemmenstatus: 5 Byte, Klemme R+15, Pruefsumme, Alive',len(d)>=5 and all(len(x)==5 and x[0]==0x45 and x[1:4]==bytes(3) and x[4]>>4==ck130(x) and x[4]&15<=14 for x in d) and all(((q[4]&15)-(p[4]&15))%15==1 for p,q in zip(d,d[1:])),d[-1].hex())
b=last(0x3B4); v=e.live(); u=(b[0]|(b[1]&15)<<8)*0.015
check('0x3B4 Bordnetzspannung, Rest wie Serie',abs(u-13.8)<=1.5 and b[1]>>4==15 and b[2]==0 and b[3:]==b'\xff'*5,'%s  %.2f V'%(b.hex(),u))
fahr(e,100)
a=last(0x1A0); raw=a[0]|(a[1]&15)<<8
check('0x1A0: 100 km/h vorwaerts, Alive oben, Pruefsumme',raw==1000 and a[1]>>4==1 and a[2:6]==bytes(4) and a[6]&15==0 and a[7]==summe(0x1A0,a,7),a.hex())
d=[bytes(x.d) for x in von(0x1A0)]
check('0x1A0 Alive 0..14 fortlaufend',all((q[6]>>4)==((p[6]>>4)+1)%15 for p,q in zip(d,d[1:])),'%d Stueck'%len(d))
c=last(0x0CE)
check('0x0CE: vier Raeder 100 km/h',[(c[i]|c[i+1]<<8)/16 for i in (0,2,4,6)]==[100.0]*4,c.hex())
check('Zykluszeiten 0x130/0x3B4 100 ms, 0x1A0/0x0CE 20 ms',all(abs(abstand(i)-ms)<=2 for i,ms in ((0x130,100),(0x3B4,100),(0x1A0,20),(0x0CE,20))),' '.join('%.0f'%abstand(i) for i in (0x130,0x3B4,0x1A0,0x0CE)))
fahr(e,8,gang=2); a=last(0x1A0)
check('0x1A0: Rueckwaertsgang setzt das Richtungsbit',a[1]>>4==2 and (a[0]|(a[1]&15)<<8)==80,a.hex())
n=len(von(0x1A0)); L.sim_go(500.0); m=len(von(0x1A0)); L.sim_go(500.0)
check('0x153 faellt aus: 0x1A0/0x0CE enden',len(von(0x1A0))==m and m-n<10,'%d %d %d'%(n,m,len(von(0x1A0))))
# Verlustmomente aus dem Momentenmodell
for modus in (2,1):
    cfg,e=mit2(lambda k:setattr(k,'tq_on',modus)); L.sim_go(500.0); v=e.live()
    a,b,c=last(0x0A8),last(0x0A9),last(0x0AA)
    soll=-v['tql_nm'] if modus==2 else -20
    ist=s12(u12(b,2))*0.5; mn=s12(u12(b,5))*0.5
    check('Modus %d: Verlust- und Mindestmoment in 0x0A9'%modus,abs(ist-soll)<=1 and mn==ist and (modus==1 or v['tql_nm']>5),'%.1f / %.1f Nm (Modell %d)'%(ist,mn,v['tql_nm']))
    check('Modus %d: Istmoment in 0x0A8, 0x0A9, 0x0AA gleich'%modus,abs(s12(u12h(a,1))*0.5-v['moment_nm'])<=2 and u12h(a,1)==u12h(a,3)==u12h(b,6)==u12h(c,1),'%.1f Nm (Live %d)'%(s12(u12h(a,1))*0.5,v['moment_nm']))
# Schub: Kraftstoff aus, Istmoment = minus Verlustmoment
def schub(k):
    k.tq_on=2; k.dfco_rpm=1500; k.dfco_tps=101
cfg,e=mit2(schub); L.sim_go(2500.0); v=e.live(); a,b=last(0x0A8),last(0x0A9)
ist=s12(u12h(a,1))*0.5
check('Schub: Istmoment negativ und gleich dem Verlustmoment',v['tqi_nm']==0 and v['tql_nm']>5 and ist==s12(u12(b,2))*0.5 and abs(ist+v['tql_nm'])<=1,'%.1f Nm, Verlust %d, indiziert %d'%(ist,v['tql_nm'],v['tqi_nm']))
# E46-Kombi auf dem Fahrzeugbus: 316, 329, 545 und Ganganzeige 43F
def w1d2(hebel,art=0,falsch=False): return [hebel|((hebel^15^(1 if falsch else 0))<<4),0,0,0,art,0]
def anzeige(e,hebel,art=0,gang=None,ms=200,falsch=False):
    for i in range(ms//10):
        rx(0,0x1D2,w1d2(hebel,art,falsch))
        if gang is not None: rx(0,0x0BA,[gang,0,0,0,0,0,0,0])
        L.sim_go(10.0)
    m=von(0x43F,1); return bytes(m[-1].d) if m else b''
cfg,e=mit2(); L.sim_go(600.0); v=e.live()
a,b,c=last(0x316,1),last(0x329,1),last(0x545,1); pct=v['moment_pct']
check('Kombi: 0x316/0x329/0x545 auf dem Fahrzeugbus, nicht am Getriebe',abs((a[2]|a[3]<<8)/6.4-v['rpm'])<=2 and abs(a[1]*0.39-pct)<=1.5 and abs(b[1]*0.75-48-80)<=2 and c[4]==128 and not von(0x316,0) and not von(0x545,0),'%s %s %s'%(a.hex(),b.hex(),c.hex()))
check('ohne 0x1D2 keine Ganganzeige',not von(0x43F,1))
for text,hebel,art,gang,soll in (('P',1,0,None,(0,8,0)),('R',2,0,2,(0,7,0)),('N',4,0,None,(0,6,0)),('D, 3. Gang',8,0,7,(3,5,0)),
                                 ('Sport, 3. Gang',8,1,7,(3,5,64)),('manuell, 3. Gang',8,2,7,(3,3,32)),('manuell, 5. Gang',8,2,9,(5,9,32))):
    d=anzeige(e,hebel,art,gang)
    if gang is None: d=anzeige(e,hebel,art,0)
    check('0x43F Anzeige '+text,(d[0],d[1],d[2])==soll and d[3]==0xFF and d[4:]==bytes(4) and not von(0x43F,0),d.hex())
n=len(von(0x43F,1)); anzeige(e,8,0,None,900,falsch=True); m=len(von(0x43F,1)); anzeige(e,8,0,None,300,falsch=True)
check('0x1D2 mit falscher Gegenprobe: keine Ganganzeige',len(von(0x43F,1))==m,'%d %d'%(n,m))
anzeige(e,8); L.sim_go(700.0); m=len(von(0x43F,1)); L.sim_go(300.0)
check('0x1D2 faellt aus: Ganganzeige endet nach 0,5 s',len(von(0x43F,1))==m and m>0,'%d'%m)
st=e.speichern(); L.sim_go(6000.0)
check('Vorlage mit Kombi laesst sich speichern',e.live()['speicher']==3,'Antwort %d, Status %d'%(st,e.live()['speicher']))
# ---- Zwischengas ueber die E-Gas-Klappe ------------------------------------------------------
def mitgas(name,pedal=0):                     # E-Gas mit versorgten Pedal- und Klappengebern
    C.memset((C.c_uint8*0x40000).in_dll(L,'sim_ksp'),0xFF,0x40000)      # die oben gespeicherte Vorlage gilt sonst weiter
    cfg=sim.config(); cfg.ase_ms=0; cfg.etc_on=1; cfg.can_on[0]=1; candef.getriebe(cfg,name,0)
    t=(D*1)(0); r=(D*1)(2500); start.keep=(t,r,cfg)
    L.sim_reset(t,r,1,0,0,1); T.apply(cfg,0,60,80,20)
    for ch,a0,a1 in ((cfg.ch_pps1,cfg.pps1_adc0,cfg.pps1_adc100),(cfg.ch_pps2,cfg.pps2_adc0,cfg.pps2_adc100)):
        T.set_an(cfg,ch,a0+(a1-a0)*pedal/100)
    T.set_an(cfg,cfg.ch_tps2,cfg.tps2_adc0); L.sim_begin(C.byref(cfg)); L.sim_go(1500)
    return cfg,Modell(Draht())
def b5(art,nm,alive,leer=False):
    d=bytearray(8); r=0x7FF if leer else int(nm*2)
    d[1]=(alive%15)|(r&15)<<4; d[2]=r>>4; d[3]=0xFF; d[4]=7|art<<4; d[7]=0x78; d[0]=summe(0x0B5,d); return bytes(d)
def smg(b0,roh,cnt):
    d=bytearray([b0,0,0,roh,roh,(cnt&15)<<2,0,0]); d[6]=255-min(255,roh+(cnt&15)); return bytes(d)
def lauf(e,cid,bau,ms,schritt=10):            # Anforderung wiederholen; Verlauf der Live-Werte
    w=[]
    t0=L.sim_time(); i=0
    while L.sim_time()-t0<ms*1000: rx(0,cid,bau(i)); L.sim_go(float(schritt)); v=e.live(); v['t']=(L.sim_time()-t0)/1000; w.append(v); i+=1
    return w
cfg,e=mitgas('6hp-bn2000'); v=e.live(); basis=v['moment_nm']
check('E-Gas im Modell ohne Fehler',v['etc_fault']==0,'Fehler %d'%v['etc_fault'])
check('Zwischengas-Schalter durch die Vorlage gesetzt',cfg.tq_up_on==1,'Moment im Stand %d Nm, Klappe %.1f %%'%(basis,v['etc_target_pm']/10))
ziel=basis+120
w=lauf(e,0x0B5,lambda i:b5(1,ziel,i),300); m=w[len(w)//2]
check('0x0B5 Erhoehung oeffnet die Klappe',m['blip_pct']>3 and m['etc_target_pm']>=m['blip_pct']*10 and m['tq_ret_01']==0,'blip %d %%, Soll %.1f %%, Ist %.1f %%'%(m['blip_pct'],m['etc_target_pm']/10,m['etc_pos_pm']/10))
w=lauf(e,0x0B5,lambda i:b5(1,ziel,i+30),800); an=[x['t'] for x in w if x['blip_pct']]
check('Hoechstdauer 600 ms, danach zu trotz Anforderung',w[-1]['blip_pct']==0 and (not an or an[-1]<=320),'noch %.0f ms'%(an[-1] if an else 0))
L.sim_go(600.0); w=lauf(e,0x0B5,lambda i:b5(1,ziel,i),100)
check('Neue Anforderung nach Pause wirkt wieder',w[len(w)//2]['blip_pct']>0)
L.sim_go(300.0); check('Botschaft weg = Klappe zu',e.live()['blip_pct']==0)
L.sim_go(500.0)
w=lauf(e,0x0B5,lambda i:b5(2,ziel,i),200); check('Eingriffsart 2 (Reduzierung) gibt kein Gas',all(x['blip_pct']==0 for x in w))
w=lauf(e,0x0B5,lambda i:b5(1,0,i,leer=True),200); check('Leeres Feld 0x7FF gibt kein Gas',all(x['blip_pct']==0 for x in w))
def falsch(i): d=bytearray(b5(1,ziel,i)); d[0]^=1; return bytes(d)
w=lauf(e,0x0B5,falsch,200); check('Falsche Pruefsumme gibt kein Gas',all(x['blip_pct']==0 for x in w))

# Zaehler, leere und gesperrte Felder, zwei Momentenfelder
def b15(i): d=bytearray(b5(1,ziel,i)); d[1]|=15; d[0]=summe(0x0B5,d); return bytes(d)
L.sim_go(600.0)
w=lauf(e,0x0B5,lambda i:b5(1,ziel,7),300); check('Stehender Zaehler: Anforderung faellt nach 100 ms weg',any(x['blip_pct'] for x in w) and all(x['blip_pct']==0 for x in w if x['t']>220),'nach %.0f ms'%max(x['t'] for x in w if x['blip_pct']))
L.sim_go(600.0); w=lauf(e,0x0B5,b15,200); check('Zaehler 15 (ungueltig) wird verworfen',all(x['blip_pct']==0 for x in w))
def zwei(art,schnell,langsam,i):
    d=bytearray(8); d[1]=i%15|(schnell&15)<<4; d[2]=schnell>>4&255; d[3]=langsam&255; d[4]=art<<4|langsam>>8&15; d[7]=0x78; d[0]=summe(0x0B5,d); return bytes(d)
for was,sn,la,soll in (('beide gleich',90,90,45),('langsam leer (0x7FF)',90,0x7FF,45),('schnell leer: langsames gilt',0x7FF,90,45),('verschieden: das kleinere gilt',90,60,30),
                       ('beide leer',0x7FF,0x7FF,-1),('beide gesperrt (0x800)',0x800,0x800,-1)):
    w=lauf(e,0x0B5,lambda i:zwei(1,sn,la,i),150); check('0x0B5 Erhoehung, '+was,w[-1]['tqup']==soll,'%d Nm'%w[-1]['tqup']); L.sim_go(600.0)
w=lauf(e,0x0B5,lambda i:zwei(2,0x800,0x7FF,i),100); check('0x0B5 Reduzierung mit 0x800 greift nicht ein',all(x['tq_ret_01']==0 and x['tqred']==-1 for x in w))
cfg,e=mitgas('6hp-bn2000',15); basis=e.live()['moment_nm']      # leicht am Gas, sonst Schubabschaltung
w=lauf(e,0x0B5,lambda i:zwei(2,0x7FF&int((basis-40)*2),0x7FF,i),200)
a,b,c=last(0x0A8),last(0x0A9),last(0x0AA)
check('Ruecknahme: Istmoment faellt, Moment ohne Eingriff und Fahrerwunsch bleiben',s12(u12h(a,1))*.5<basis-20 and all(abs(x*.5-basis)<=3 for x in (s12(u12h(a,3)),s12(u12h(b,6)),s12(u12h(c,1)))),'%.0f gegen %.0f Nm'%(s12(u12h(a,1))*.5,s12(u12h(a,3))*.5))
cfg,e=mitgas('6hp-bn2000'); vor=last(0x0AA)
w=lauf(e,0x0B5,lambda i:b5(1,ziel,i),300); c=last(0x0AA)
check('Zwischengas ist fuer das Getriebe kein Gasgeben: Pedal 0, Wunschmoment unveraendert',w[-1]['blip_pct']>3 and c[3]==0 and c[6]==0x80 and abs(s12(u12h(c,1))-s12(u12h(vor,1)))<=4,c.hex())

cfg,e=mitgas('ssg'); basis=e.live()['moment_nm']; hoch=int((basis+120)*256/300)
w=lauf(e,0x43D,lambda i:smg(0x49,hoch,i),300); m=w[len(w)//2]
check('0x43D: Sollmoment ueber Ist = Zwischengas',m['blip_pct']>3 and m['tq_ret_01']==0,'blip %d %%'%m['blip_pct'])
L.sim_go(600.0)
w=lauf(e,0x43D,lambda i:smg(0x49,int(basis*0.6*256/300),i),200)
check('0x43D: Sollmoment unter Ist = Ruecknahme',w[-1]['blip_pct']==0 and w[-1]['tq_ret_01']>0,'%d/10 Grad'%w[-1]['tq_ret_01'])
L.sim_go(600.0)
w=lauf(e,0x43D,lambda i:smg(0x41,hoch,i),200); check('0x43D ohne "Schaltung aktiv" bleibt wirkungslos',all(x['blip_pct']==0 and x['tq_ret_01']==0 for x in w))
w=lauf(e,0x43D,lambda i:smg(0x49,0xFF,i),200); check('0x43D B3 = 0xFF bleibt wirkungslos',all(x['blip_pct']==0 for x in w))
def kaputt(i): d=bytearray(smg(0x49,hoch,i)); d[6]^=4; return bytes(d)
w=lauf(e,0x43D,kaputt,200); check('0x43D mit falscher Pruefsumme wird verworfen',all(x['blip_pct']==0 for x in w))
cfg,e=mitgas('ssg',pedal=40); v=e.live(); w=lauf(e,0x43D,lambda i:smg(0x49,int((v['moment_nm']+100)*256/300),i),200)
check('Fahrpedal 40 % (Hochschalten unter Last): kein Zusatzgas',all(x['blip_pct']==0 for x in w),'Pedal %d'%(v['pedal_pm']//10))
def ohne(k): k.can_on[0]=1; candef.getriebe(k,'ssg',0)
cfg,e=start(ohne,warte=1000)
w=lauf(e,0x43D,lambda i:smg(0x49,250,i),200)
check('Mit Gaszug (etc_on 0) bleibt Zwischengas aus',cfg.tq_up_on==0 and all(x['blip_pct']==0 for x in w))
# ---- DQ250 (PQ35): Mitschnitt im Stand als Vergleich, Anforderung als Zieldrehzahl ---------------------
cfg,e=mit('dsg-dq250-pq35'); v=e.live(); mdi=380
def xor(d,at):
    x=0
    for i,b in enumerate(d): x^=b if i!=at else 0
    return x
a=last(0x280); check('Motor 1: Drehzahl, Moment, Pedal, kein Leergas',abs((a[2]|a[3]<<8)/4-v['rpm'])<=2 and abs(a[1]*mdi/256-v['moment_nm']-20)<=3 and a[1]==a[4]==a[7] and abs(a[6]*mdi/256-20)<=2 and a[5]>0 and not a[0]&1,a.hex())
d=[bytes(x.d) for x in von(0x288)]; m=[x[0] for x in d]; m=m[:len(m)//16*16]
check('Motor 2: vier Multiplexwerte, je viermal; Getriebecode DQ250',set(m)=={0x2C,0x40,0x8B,0xC0|38} and all(m[i]==m[i//4*4] for i in range(len(m))) and all(x[1:3]==bytes((170,0x10)) for x in d),d[-1].hex())
d=[bytes(x.d) for x in von(0x480)]; check('Motor 5: Multiplex und XOR-Pruefsumme',{x[0]>>6 for x in d}=={0,1,2,3} and all(x[7]==xor(x,7) for x in d),d[-1].hex())
d=[bytes(x.d) for x in von(0x488)]; check('Motor 6: XOR-Pruefsumme, Zaehler 0..15',all(x[0]==xor(x,0) for x in d) and all(((q[7]>>4)-(p[7]>>4))%16==1 for p,q in zip(d,d[1:])),d[-1].hex())
check('Zykluszeiten 10 und 20 ms',all(abs(abstand(i)-ms)<=1 for i,ms in ((0x280,10),(0x288,10),(0x380,10),(0x488,10),(0x480,20),(0x588,20))))
def g1(i,soll=0xFE,anf=0,wk=0,gang=0): return bytes((anf<<7|wk<<3|(1 if anf else 0),0x50|gang,0,soll,0x7F,0,(i&15)<<3,4))
def g2(i,n=0,flag=None,kehr=None): x=n//25; return bytes(((i&15)<<4|(8 if (n if flag is None else flag) else 0),0,0xFF,x,x^255 if kehr is None else kehr,0,2,0x46))
def dsg(e,ms,a=None,b=None):
    w=[]
    t0=L.sim_time(); i=0
    while L.sim_time()-t0<ms*1000:              # das Lesen der Live-Werte kostet selbst Zeit
        if a: rx(0,0x440,a(i))
        if b: rx(0,0x540,b(i))
        L.sim_go(10.0); v=e.live(); v['t']=(L.sim_time()-t0)/1000; w.append(v); i+=1
    return w
for roh,soll in ((3,3),(6,1),(7,0),(8,6),(9,7)):
    cfg,e=mitgas('dsg-dq250-pq35'); w=dsg(e,1500,lambda i:g1(i,gang=roh)); check('Getriebe 1: Gangcode %d'%roh,w[-1]['gang']==soll,'Gang %d'%w[-1]['gang'])
w=dsg(e,200,g1,lambda i:g2(i)); check('Ruhewerte wie im Mitschnitt: kein Eingriff',all(x['tq_ret_01']==0 and x['blip_pct']==0 for x in w))
def modell(k):
    k.tq_on=2; k.sm_on=2; k.sm_isa=90
def mitdsg(pedal=0,mod=modell):
    alt=sim.config
    def neu(*a):
        c=alt(*a); mod(c); return c
    sim.config=neu
    try: return mitgas('dsg-dq250-pq35',pedal)
    finally: sim.config=alt
cfg,e=mitdsg(); v=e.live(); check('Zieldrehzahl statt Moment eingestellt, E-Gas ohne Fehler',cfg.tq_up_on==2 and v['etc_fault']==0 and v['rpm']<2600,'%d 1/min'%v['rpm'])
def ruhe(): L.sim_go(600.0)
w=dsg(e,250,g1,lambda i:g2(i,3500)); check('Zwischengasflag mit Ziel 3500: Klappe auf',w[-1]['blip_pct']>0 and w[-1]['tqup']==3500,'Klappe %d %%'%w[-1]['blip_pct']); ruhe()
for was,a,b in (('ohne Zwischengasflag',g1,lambda i:g2(i,3500,flag=0)),('Kehrwert der Drehzahl falsch',g1,lambda i:g2(i,3500,kehr=0x12)),
                ('Kupplung geschlossen',lambda i:g1(i,wk=2),lambda i:g2(i,3500)),('Kupplung meldet Fehler',lambda i:g1(i,wk=3),lambda i:g2(i,3500)),
                ('Getriebe 1 fehlt',None,lambda i:g2(i,3500)),('Ziel unter Istdrehzahl',g1,lambda i:g2(i,2000)),('Ziel 0',g1,lambda i:g2(i,0,flag=1)),
                ('Zaehler steht',g1,None)):
    w=dsg(e,200,a,b); check('  kein Gas: '+was,all(x['blip_pct']==0 for x in w)); ruhe()
w=dsg(e,400,g1,lambda i:g2(3,3500)); check('  stehender Zaehler beendet das Gas nach 100 ms',w[-1]['blip_pct']==0); ruhe()
w=dsg(e,250,lambda i:g1(i,wk=1),lambda i:g2(i,3500)); check('Kupplung geregelt: Gas erlaubt',w[-1]['blip_pct']>0); ruhe()
w=dsg(e,900,g1,lambda i:g2(i,3500)); check('Hoechstdauer gilt auch hier',w[-1]['blip_pct']==0 and any(x['blip_pct'] for x in w)); ruhe()
cfg,e=mitdsg(mod=lambda k:setattr(k,'tq_on',1)); w=dsg(e,200,g1,lambda i:g2(i,3500)); check('Ohne Momentenmodell kein Gas bei Zieldrehzahl',all(x['blip_pct']==0 for x in w))
cfg,e=mit('dsg-dq250-pq35'); v=e.live(); nm=v['moment_nm']; soll=int((nm*.7+20)*256/380)
w=dsg(e,300,lambda i:g1(i,soll=int(nm*.7*256/380),anf=1)); check('Getriebe 1: Momentenvorgabe nimmt zurueck',w[-1]['tq_ret_01']>0 and w[-1]['moment_nm']<=nm*.78,'%d -> %d Nm'%(nm,w[-1]['moment_nm'])); a=last(0x280)
check('  Motor 1: inneres Moment faellt, Moment ohne Eingriff bleibt',a[1]<a[4]-10 and abs(a[4]*380/256-nm-20)<=3,a.hex())
c0=sim.config(); c0.tq_up_nm=0; candef.getriebe(c0,'6hp-bn2000',0); c1=sim.config(); c1.tq_up_nm=80; candef.getriebe(c1,'6hp-bn2000',0); c2=sim.config(); c2.tq_up_nm=0; candef.getriebe(c2,'gs20',0)
check('Vorlage setzt tq_up_nm nur, wenn es 0 ist',(c0.tq_up_nm,c1.tq_up_nm,c2.tq_up_nm)==(50,80,0))
print('GESAMT:','ok' if ok else 'FEHLER')
