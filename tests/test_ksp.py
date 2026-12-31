"""Kennfeldspeicher im externen Flash und Motorwechsel durch Laden einer Konfiguration (FEAT_KSP). Nur Modell.
Aufruf: python3 test_ksp.py [M54B25.bin M54B30.bin]"""
import ctypes as C, sys, os, test_hw as T, sim, cal, tune, random
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D; L.sim_ee_reset.argtypes=[C.c_int]
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-66s %s'%('ok' if cond else 'FEHL',name,text))
KSP=(C.c_uint8*0x40000).in_dll(L,'sim_ksp'); I=lambda n:C.c_int.in_dll(L,n)
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
class Modell(tune.Ecu):
    def warten(self,s): L.sim_go(s*1000)
def einschalten(cfg,rpm=0):
    """Zuendung ein: Abbild im Flash = cfg, Kennfeldspeicher und EEPROM bleiben"""
    c=type(cfg).from_buffer_copy(cfg); pts=[(0,rpm)]
    t=(D*1)(0); r=(D*1)(rpm); einschalten.keep=(t,r,c)
    L.sim_reset(t,r,1,0,0,1); T.apply(c,20,60,80,20); I('sim_ksp_stop').value=-1
    L.sim_begin(C.byref(c)); L.sim_go(400); return c,Modell(Draht())
def leeren(): C.memset(KSP,0xFF,0x40000); L.sim_ee_reset(0xFF)
def warte(e):
    for _ in range(3000):
        s=e.live()['speicher']
        if s!=2: return s
        L.sim_go(5)
    return 2
def alles(e): return e.save()
def roh(cfg): return bytes(cfg)
werk=sim.config()
if len(sys.argv)>2:
    A,B=[cal.load(p) for p in sys.argv[1:3]]
else:
    A,B=sim.config(),sim.config(60,2); B.rev_limit=6480; B.disp_ccm=2979; B.air_ref_mg=590
    for i in range(256): B.hfm_curve[i]=min(65535,i*200+3)
    B.crank_adv=77
a,b=roh(A),roh(B)
check('Testdaten unterscheiden sich auch in Feldern, die erst ab Start gelten',a!=b,'%d Byte verschieden'%sum(x!=y for x,y in zip(a,b)))
leeren(); c,e=einschalten(werk)
check('Leerer Speicher: Werksstand',e.live()['speicher']==0 and alles(e)==roh(werk))
check('Firmware meldet Annahme ganzer Konfigurationen',e.ganz())
for name,x in (('A',a),('B',b),('A',a),('B',b)):
    e.ersetzen(x); check('Laden %s: Steuergeraet Byte fuer Byte gleich der Datei'%name,alles(e)==x,'Speicher: %d'%e.live()['speicher'])
    c,e=einschalten(werk); check('  nach Zuendung aus/ein immer noch',alles(e)==x)
    check('  HFM-Kennlinie der Datei wirkt',list(c.hfm_curve)==list((A if name=='A' else B).hfm_curve))
check('Export und Wiedereinlesen ergibt dieselbe Datei',alles(e)==b)
off,t=cal.field('rev_limit')
e.write(off,(5555).to_bytes(2,'little')); e.speichern(); s=warte(e); c,e=einschalten(werk)
check('Einzelne Aenderung gespeichert, Rest bleibt',s==3 and c.rev_limit==5555 and sum(x!=y for x,y in zip(alles(e),b))<=2,str(s))
n0=I('sim_ksp_worte').value
# Grenzen
bad=bytearray(a); bad[cal.field('load_mode')[0]]=9
def versuch(f):
    try: f(); return None
    except (RuntimeError,AssertionError) as x: return str(x)
vor=alles(e); r=versuch(lambda:e.ersetzen(bytes(bad))); check('Unplausible Datei abgelehnt, alter Stand bleibt',r and alles(e)==vor,r)
c,e=einschalten(werk); check('  auch nach Neustart',alles(e)==vor)
c,e=einschalten(werk,rpm=900); L.sim_go(600); r=versuch(lambda:e.ersetzen(a)); check('Bei laufendem Motor abgelehnt',r and alles(e)==vor,r)
e.write(off,(5432).to_bytes(2,'little')); e.speichern(); s=warte(e); check('Speichern bei laufendem Motor geht',s==3,'%d, Drehzahl %d'%(s,e.live()['rpm']))
check('  ohne Synchronverlust',e.live()['sync_losses']==0)
c,e=einschalten(werk); check('  und gilt nach Neustart',c.rev_limit==5432)
# Verstellen waehrend des Speicherns
e.speichern(); L.sim_go(6); e.write(off,(5001).to_bytes(2,'little')); s=warte(e); c,e=einschalten(werk); check('Verstellt waehrend des Speicherns: letzter Stand gilt',c.rev_limit==5001 and s==3)
# Spannung weg an vielen Stellen
gut=True; alt=alles(e); random.seed(1); anz=0
for k in [1,2,3,5]+[random.randrange(6,len(a)//2+20) for _ in range(20)]:
    ziel=a if anz%2 else b
    I('sim_ksp_stop').value=k
    versuch(lambda:e.ersetzen(ziel)) if anz%3 else (e.write(off,(5100+anz).to_bytes(2,'little')),e.speichern(),L.sim_go(9000))
    c,e=einschalten(werk); neu=alles(e); I('sim_ksp_stop').value=-1
    fertig=k>=len(a)//2+6                      # alles samt Marke stand schon im Flash: neuer Stand ist richtig
    if neu!=alt and not (fertig and (neu==ziel or c.rev_limit==5100+anz)): gut=False; print('   abgebrochen nach',k,'Halbworten: verschieden')
    alt=neu; anz+=1
check('Spannung weg waehrend des Schreibens (%d Stellen): voriger oder vollstaendiger neuer Stand gilt'%anz,gut)
# voll laufen lassen
n=0; l0=I('sim_ksp_loesch').value
while I('sim_ksp_loesch').value==l0 and n<60:
    n+=1; e.write(off,(5200+n).to_bytes(2,'little')); e.speichern(); s=warte(e)
    if s!=3: break
c,e=einschalten(werk); check('Speicher voll: wird im Stand geloescht, Stand bleibt',s==3 and c.rev_limit==5200+n,'nach %d Sicherungen'%n)
n=0
while n<60:
    n+=1; e.write(off,(5300+n).to_bytes(2,'little')); e.speichern(); warte(e)
    c2=0x40000//((16+cal.SIZE+255)&~255)
    if n>=c2-1: break
c,e=einschalten(werk,rpm=900); L.sim_go(500); e.write(off,(5999).to_bytes(2,'little')); e.speichern(); s=warte(e)
check('Speicher voll bei laufendem Motor: Meldung, kein Loeschen',s==8,str(s))
c,e=einschalten(werk); vor=alles(e); e.ersetzen(a); check('Laden bei vollem Speicher: loescht, dann vollstaendig',alles(e)==a)
e.speichern(erase=True); L.sim_go(100); c,e=einschalten(werk); check('Verwerfen: Werksstand',alles(e)==roh(werk))
e.ersetzen(b); check('Danach wieder ladbar',alles(e)==b)
print('GESAMT','ok' if ok else 'FEHLER'); sys.exit(not ok)
