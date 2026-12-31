"""Tuning-Oberflaeche: Autotune-Logik und Webserver gegen das Modell."""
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
import tuner, json, threading, urllib.request
from http.server import ThreadingHTTPServer

# Autotune allein: Motor braucht in Wahrheit 10 % mehr als die Tabelle
ve={'rpm':[1000,2000,3000,4000],'load':[20,40,60,80],'v':[[60]*4 for _ in range(4)]}
ziel={'rpm':ve['rpm'],'load':ve['load'],'v':[[200]*4 for _ in range(4)]}            # Lambda 1,000 (Rohwert * 200)
def werte(rpm=2000,load=60,lam=1000,**kw):
    v=dict(sync=1,rpm=rpm,load=load,tps_pct=30,clt_c=85,flags=1,lim=0,modus=0,fault=0,wandfilm_pct=0,
           lambda1_pm=lam,lambda2_pm=0,lam1_corr_pm=0,lam2_corr_pm=0,lam1_fault=0,lam2_fault=0); v.update(kw); return v
at=tuner.AutoTune(ve,ziel); t=0.0
for _ in range(2000):
    t+=0.05
    for l,r,n in at.feed(werte(lam=int(1000*66/at.ve['v'][2][1])),t): pass
check('Autotune zieht die Zelle auf den Bedarf (66)',abs(ve['v'][2][1]-66)<=1,'%d, %d Schritte'%(ve['v'][2][1],at.changes))
check('  Nachbarzellen unveraendert',sum(c!=60 for row in ve['v'] for c in row)==1)
for name,kw in (('kalt',dict(clt_c=40)),('Schub',dict(flags=9)),('Sonde ungueltig',dict(lambda1_pm=0)),('Lastwechsel',dict(wandfilm_pct=12))):
    at=tuner.AutoTune({'rpm':ve['rpm'],'load':ve['load'],'v':[[60]*4 for _ in range(4)]},ziel)
    n=sum(len(at.feed(werte(**{**dict(lam=1100),**kw}),i*0.05)) for i in range(600))
    check('  keine Aenderung: '+name,n==0,at.why)
at=tuner.AutoTune({'rpm':ve['rpm'],'load':ve['load'],'v':[[60]*4 for _ in range(4)]},ziel)
for i in range(20000): at.feed(werte(lam=1450),i*0.05)
check('Gesamtaenderung begrenzt auf 25 %',at.ve['v'][2][1]==75,str(at.ve['v'][2][1]))

# Dateipruefung im Tuner gegen plausible() der Firmware: zufaellig verstellte Konfigurationen, kein Fehler darf durchrutschen
import copy, random
L.kl_plausibel.argtypes=[C.c_void_p]; random.seed(24); schema=tuner.params.schema()
basis=tuner.dekodiere(cal.Cfg,bytes(sim.config(60,2)),'little'); check('Grundkonfiguration: beide Pruefungen einig',not tuner.verstoesse(basis,schema) and L.kl_plausibel(tuner.kodiere(cal.Cfg,basis,'little')))
REGEL='knk_gp knk_gp_n knk_gp_dyn sw_ron knk_kf knk_thr_kf knk_win knk_win_l dwell_min_us dwell_max_us idle_min idle_max vvt_min vvt_max lam_ri_ready lam_ri_target knk_start knk_len hfm_raw_min hfm_raw_max boost_out boost_cut_kpa map2_rev inj_flow stoich fuel_dens disp_ccm tq_up_on tq_up_rpm_min canf cans sl_last sl_rpm sm_on load_mode sw_lc sw_neu gpo vvt_out vvt_map_in vvt_map_ex ve'.split()
def blatt(x):
    while True:
        k=random.choice(list(x) if isinstance(x,dict) else range(len(x)))
        if isinstance(x[k],(dict,list)): x=x[k]
        else: return x,k
durch=streng=ab=0; wo=set()
for n in range(4000):
    w=copy.deepcopy(basis)
    for _ in range(random.randint(1,3)):
        name=random.choice(REGEL) if n%4 else random.choice(list(w))
        x,k=(w,name) if not isinstance(w[name],(dict,list)) else blatt(w[name])
        x[k]=random.choice((0,1,2,3,4,5,9,10,16,64,255,900,1000,1500,random.randint(0,12000),-1,-40))
    try: b=tuner.kodiere(cal.Cfg,w,'little')
    except ValueError: continue
    fw,tu=bool(L.kl_plausibel(b)),not tuner.verstoesse(w,schema); ab+=not fw
    if tu and not fw: durch+=1; wo.add(name)
    if fw and not tu: streng+=1; wo.add(name)
check('Tuner lehnt alles ab, was die Firmware ablehnt',durch==0 and ab>500,'%d von 4000 abgelehnt, %d uebersehen, %d strenger %s'%(ab,durch,streng,sorted(wo)))

# Webserver gegen das Modell
cfg,e=fest(3000)
app=tuner.App(e); app.poll()
srv=ThreadingHTTPServer(('127.0.0.1',0),None); port=srv.server_address[1]; srv.RequestHandlerClass=tuner.handler(app,port)
threading.Thread(target=srv.serve_forever,daemon=True).start()
def http(pfad,daten=None,kopf=True,host=None):
    h={'X-Tuner':'1'} if kopf else {}
    if host: h['Host']=host
    q=urllib.request.Request('http://127.0.0.1:%d%s'%(port,pfad),None if daten is None else json.dumps(daten).encode(),h)
    try:
        with urllib.request.urlopen(q,timeout=30) as r: d=r.read(); return r.status,(json.loads(d) if pfad!='/' else d)
    except urllib.error.HTTPError as x: return x.code,json.loads(x.read())
check('Seite wird geliefert',b'Autotune' in http('/')[1])
s=http('/live')[1]; check('Live-Werte',s['live']['rpm']==3000 and s['speicher']=='Werksstand',str(s['live']['rpm']))
m=http('/map?name=ve')[1]; check('VE lesen',m['rpm'][0]==500 and m['v'][5][0]==cfg.ve.v[5][0],str(m['v'][5][:3]))
r=http('/cell',{'name':'ve','l':5,'r':0,'v':70}); check('Zelle schreiben',r[0]==200 and cfg.ve.v[5][0]==70)
r=http('/cell',{'name':'adv','l':0,'r':0,'v':127}); check('Unsinn wird abgelehnt',r[0]==400,r[1].get('fehler',''))
c=http('/curve?name=ase_clt')[1]; r=http('/point',{'name':'ase_clt','sub':'y','i':0,'v':175})
check('Kennlinie aendern',r[0]==200 and cfg.ase_clt.y[0]==175,str(c['y'][:3]))
r=http('/cell',{'name':'lam_map','l':4,'r':5,'v':176}); check('Lambda-Kennfeld: Zelle (0,88)',r[0]==200 and cfg.lam_map.v[4][5]==176)
r=http('/cell',{'name':'lam_map','l':0,'r':0,'v':60}); check('Lambda 0,30 wird abgelehnt',r[0]==400,r[1].get('fehler',''))
r=http('/cell',{'name':'adv','l':0,'r':0,'v':-23}); check('Zuendkennfeld: -11,5 Grad',r[0]==200 and cfg.adv.v[0][0]==-23 and http('/map?name=adv')[1]['v'][0][0]==-23)
r=http('/cell',{'name':'adv','l':15,'r':19,'v':51}); check('Zuendkennfeld 20x16: letzte Zelle (25,5 Grad)',r[0]==200 and cfg.adv.v[15][19]==51)
r=http('/cell',{'name':'adv','l':0,'r':0,'v':-80}); check('-40 Grad wird abgelehnt',r[0]==400 and cfg.adv.v[0][0]==-23,r[1].get('fehler',''))
r=http('/scalar',{'name':'rev_limit','v':6500}); check('Einzelwert aendern',r[0]==200 and cfg.rev_limit==6500)
check('Ohne Kennung oder fremder Host: gesperrt',http('/cell',{'name':'ve','l':0,'r':0,'v':1},kopf=False)[0]==403 and http('/live',host='boese.example')[0]==403)
http('/autotune',{'ein':1}); app.poll(); s=http('/live')[1]; check('Autotune schaltbar',s['autotune'] is not None,str(s['autotune']))
http('/eeprom',{})
for _ in range(200):
    app.poll(); L.sim_go(20)
    if app.live['speicher']!=2: break
check('Speichern ueber die Oberflaeche',app.state()['speicher']=='gespeichert',app.state()['speicher'])
# Dateien aelterer Versionen: ohne die angehaengten Felder, sie bekommen Werte, die nichts aendern
import candef, sim
werte=app.alles()['values']; v=tuner.grenzen.VERSION; namen=[k for k,_ in cal.Cfg._fields_]; roh=tuner.kodiere(cal.Cfg,werte,'big')
for alt,(n,erstes) in tuner.VORGAENGER.items():
    weg=namen[namen.index(erstes):]
    r1=app.lies({'format':'ms45x-tune','version':alt,'values':{k:x for k,x in werte.items() if k not in weg}}); r2=app.lies({'hex':roh[:n].hex()})
    check('Datei der Version %d laesst sich laden (.json und .bin)'%alt,r1==r2 and all(r1[k]==werte[k] for k in werte if k not in weg) and not any(r1[k] for k in ('knk_kf','knk_win','ron_on','knk_dyn_last','knk_dyn_tps','knk_nachf','knk_gp','gst_on','ron_tank_l'))
          and (alt>25 or r1['tq_up_nm']==0) and r1['knk_thr_kf']['v'][0][1]*2>=r1['knk_thr']['y'][0]-2 and r1['knk_win_a']['y']==[werte['knk_start']]*8 and not tuner.sonderregeln(r1),'%d neue Felder'%len(weg))
n=min(x for x,_ in tuner.VORGAENGER.values())
# eingerichteter Tankinhalt ueberlebt eine Getriebevorlage, wenn Platz ist, sonst wird die Tankerkennung ausgeschaltet
def nach(g):
    c=sim.config(); candef.tank(c); candef.getriebe(c,g); f=c.canf[15]; return c.aus_tank_ch,f.id,f.dir,c.cans[71].chan
x={g:nach(g) for g in candef.GETRIEBE}; ohne=[g for g in x if x[g][0]==0]
check('Tankinhalt bleibt bei der Getriebewahl erhalten oder wird sauber abgeschaltet',all(v==(44,0x613,2,44) or (v[0]==0 and v[1]!=0x613) for v in x.values()) and set(ohne)=={'6hp-bn2000','dsg-dq250-pq35'},'ohne: '+' '.join(ohne))
app.post('oktan',{}); k=app.klopf(); check('Oktanfaktor zuruecksetzen ueber die Oberflaeche',k['ron_grund']==3 and k['ron_gelernt'] is None)
def nein(f):
    try: f(); return False
    except ValueError: return True
check('Aeltere und unvollstaendige Dateien werden abgelehnt',nein(lambda:app.lies({'version':24,'values':werte})) and nein(lambda:app.lies({'hex':roh[:n-4].hex()})) and nein(lambda:app.lies({'version':v,'values':{k:x for k,x in werte.items() if k!='ve'}})))
for g in candef.GETRIEBE:
    x=app.post('getriebe',{'name':g,'bus':0,'version':tuner.grenzen.VERSION,'values':werte}); w=dict(werte,**x['werte'])
    if tuner.verstoesse(w,schema) or not L.kl_plausibel(tuner.kodiere(cal.Cfg,w,'little')) or 'can_on' in x['werte'] or g not in tuner.GETRIEBE: check('Getriebevorlage '+g,0,str(tuner.verstoesse(w,schema)[:2]))
check('Getriebevorlagen: gueltig, benannt, CAN bleibt wie es ist',ok,'%d Vorlagen'%len(candef.GETRIEBE))
srv.shutdown()
print('GESAMT:','ok' if ok else 'FEHLER')
