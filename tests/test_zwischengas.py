"""Zwischengas auf Anforderung des Getriebes ueber CAN im geschlossenen Kreis: der Wagen aus test_revmatch.py (Motor mit
Saugrohr, Schwungmasse 0,2 kg m2, wahres Moment) und ein nachgebildetes Getriebe, das beim Zurueckschalten die Kupplung oeffnet und
Gas anfordert. DQ250: Zieldrehzahl in Getriebe 2. 6HP19/BN2000: Moment in 0x0B5. Kein echtes Getriebe."""
import os,sys
q=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_revmatch.py')).read()
exec(compile(q[:q.index('w=Wagen(verlust=1.0); w.lauf(4000)')],'test_revmatch.py','exec'))
import candef
def rx(cid,data): L.sim_can_rx(0,cid,0,8,bytes(data),2.0)
def summe(cid,d,at=0): x=cid+sum(d[i] for i in range(len(d)) if i!=at); x=(x&255)+(x>>8); return ((x&255)+(x>>8))&255
def vorlage(name,**kw):
    def mod(c):
        c.rm_on=0; c.can_on[0]=1; candef.getriebe(c,name,0)
        for a,b in kw.items(): setattr(c,a,b)
    return mod
def g1(i,wk): return bytes((wk<<3,0x54,0,0xFE,0x7F,0,(i&15)<<3,4))
def g2(i,n): x=int(n)//25; return bytes(((i&15)<<4|(8 if n else 0),0,0xFF,x,x^255,0,2,0x46))
def b5(i,nm):
    d=bytearray(8); r=0x7FF if nm is None else int(nm*2)&0xFFF; a=0 if nm is None else 1
    d[1]=i%15|(r&15)<<4; d[2]=r>>4; d[3]=0xFF; d[4]=a<<4|7; d[7]=0x78; d[0]=summe(0x0B5,d); return bytes(d)
class Getriebe(Wagen):
    """anf(w) = Zieldrehzahl (DSG) bzw. Moment (6HP) oder 0/None; alle 10 ms gesendet, solange kein Schritt ohne Botschaft verlangt ist"""
    art='dsg'; i=0; wunsch=0
    def schritt(w):
        x=w.wunsch(w) if callable(w.wunsch) else w.wunsch
        if w.art=='dsg': rx(0x440,g1(w.i,0 if w.kup else 2)); rx(0x540,g2(w.i,x))
        else: rx(0x0B5,b5(w.i,x or None))
        w.i+=1; Wagen.schritt(w)
def fahrt(name,kmh,gang,art,verlust=1.0,**kw):
    w=Getriebe(vorlage(name,**kw),gang=gang,kmh=kmh,verlust=verlust); w.art=art; w.lauf(3000); return w
def bericht(w,i0,soll):
    sp=w.spur[i0:]; t=next((k*10 for k,x in enumerate(sp) if x[1]>soll-150),None)
    return t,max(x[1] for x in sp)-soll,max(x[8] for x in sp),max(x[5] for x in sp)/10
ok=True
def check(n,o,t=''):
    global ok
    ok&=bool(o); print('%-4s %-70s %s'%('ok' if o else 'FEHL',n,t))
teil=sys.argv[1:] or ['dsg','6hp']           # Teile einzeln aufrufbar, damit sie nebeneinander laufen koennen
if 'dsg' in teil: print('Zieldrehzahl vom DQ250')
for kmh,gang,nm in ((60,4,50),(100,4,80),(120,5,80)) if 'dsg' in teil else ():
    for verlust in (.8,1.0,1.25):
        w=fahrt('dsg-dq250-pq35',kmh,gang,'dsg',verlust,tq_up_nm=nm); n0=w.n; soll=w.soll(); i0=len(w.spur)
        w.kup=1; w.wunsch=soll; w.lauf(550); t,ueber,th,dk=bericht(w,i0,soll)
        check('%d Nm, %d km/h, %d. in %d. Gang, Verlust %.0f %%: %d auf %d'%(nm,kmh,gang,gang-1,verlust*100,n0,soll),t is not None and t<=550 and ueber<200 and not E(),'nach %s ms, hoechstens %+.0f, am Ende %+.0f, Klappe %.0f %%'%(t,ueber,w.n-soll,dk))
        w.wunsch=0; w.lauf(50); a=rm('dk')==0; w.kup=0; w.gang=gang-1; w.lauf(500); check('  Flag weg: Klappe zu, danach Schub ohne E-Gas-Fehler',a and rm('dfco') and not E())
if 'dsg' in teil:
    w=fahrt('dsg-dq250-pq35',100,4,'dsg'); w.kup=1; w.wunsch=6200; w.lauf(1200); check('Zu hohes Ziel 6200: Drehzahl bleibt unter rm_nmax, Gas endet nach tq_up_max_ms',3800<max(x[1] for x in w.spur)<w.c.rm_nmax+100 and not rm('blip'),'hoechstens %d 1/min'%max(x[1] for x in w.spur))
if '6hp' in teil:
    print('Moment vom 6HP19 (0x0B5), Getriebe regelt selbst')
    for grenz in (30,50):
        w=fahrt('6hp-bn2000',100,4,'6hp',tq_up_nm=grenz); w.J=1e6; w.kup=1; w.wunsch=grenz; w.lauf(400); x=w.ind-w.los
        check('Verlangt %d Nm: Motor gibt sie ab'%grenz,abs(x-grenz)<max(8,.25*grenz) and not E(),'%.0f Nm bei %d 1/min'%(x,w.n))
    w=fahrt('6hp-bn2000',100,4,'6hp'); w.J=1e6; w.kup=1; w.wunsch=300; w.lauf(400); x=w.ind-w.los; check('Verlangt 300 Nm: bleibt bei tq_up_nm = 50 Nm',x<65,'%.0f Nm'%x)
    w=fahrt('6hp-bn2000',100,4,'6hp'); w.c.tq_up_nm=0; w.J=1e6; w.kup=1; w.wunsch=90; w.lauf(400); x=w.ind-w.los; check('tq_up_nm 0 (Konfiguration aus Version 25): keine Grenze',abs(x-90)<20,'%.0f Nm'%x)
    for kmh,gang,nm in ((60,4,50),(100,4,80)):
        w=fahrt('6hp-bn2000',kmh,gang,'6hp',tq_up_nm=nm); soll=w.soll(); n0=w.n; i0=len(w.spur); w.kup=1
        w.wunsch=lambda w,soll=soll,nm=nm:nm if w.n<soll-150 else 15 if w.n<soll else 0
        w.lauf(550); t,ueber,th,dk=bericht(w,i0,soll); check('%d Nm, %d km/h, %d. in %d. Gang: %d auf %d'%(nm,kmh,gang,gang-1,n0,soll),t is not None and t<=550 and ueber<250 and not E(),'nach %s ms, hoechstens %+.0f, Klappe %.0f %%'%(t,ueber,dk))
print('GESAMT:','ok' if ok else 'FEHLER'); sys.exit(not ok)
