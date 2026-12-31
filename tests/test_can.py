"""Frei belegbarer CAN gegen die TouCAN-Nachbildung in model.c. Nur Modell, keine echte Hardware."""
import ctypes as C, test_hw as T, sim, cal, tune, candef
L=T.L; D=C.c_double
L.sim_begin.argtypes=[C.c_void_p]; L.sim_go.argtypes=[D]; L.sim_time.restype=D
class Msg(C.Structure): _fields_=[('us',D),('id',C.c_uint32),('bus',C.c_int),('ext',C.c_int),('dlc',C.c_int),('d',C.c_uint8*8)]
L.sim_can_rx.argtypes=[C.c_int,C.c_uint32,C.c_int,C.c_int,C.c_char_p,D]
ok=True
def check(name,cond,text=''):
    global ok; ok&=bool(cond); print('%-4s %-58s %s'%('ok' if cond else 'FEHL',name,text))
class Modell(tune.Ecu): big=False       # die Nachbildung laeuft in PC-Byte-Folge
class Draht:
    def __init__(self): self.buf=b''
    def reset_input_buffer(self): self._hole(); self.buf=b''
    def write(self,d): a=(C.c_uint8*len(d))(*d); L.sim_sci_send(a,len(d))
    def _hole(self): a=(C.c_uint8*4096)(); n=L.sim_sci_recv(a); self.buf+=bytes(a[:n])
    def read(self,n): L.sim_go(5.0); self._hole(); r,self.buf=self.buf[:n],self.buf[n:]; return r
def tx(): 
    n=C.c_int.in_dll(L,'sim_can_ntx').value; a=(Msg*4096).in_dll(L,'sim_can_tx'); return [a[i] for i in range(n)]
def von(cid,bus=0,seit=0): return [m for m in tx() if m.id==cid and m.bus==bus and m.us>=seit]
def rx(bus,cid,data,ext=0,bit=2.0): return L.sim_can_rx(bus,cid,ext,len(data),bytes(data).ljust(8,b'\0'),bit)
def start(mod=None,rpm=3000,clt=80,warte=600):
    cfg=sim.config(); cfg.ase_ms=0
    if mod: mod(cfg)
    t=(D*1)(0); r=(D*1)(rpm); start.keep=(t,r,cfg)
    L.sim_reset(t,r,1,0,0,1); T.apply(cfg,20,60,clt,20)
    L.sim_begin(C.byref(cfg)); L.sim_go(warte); return cfg,Modell(Draht())

# ab Werk aus
cfg,e=start()
check('Ab Werk aus: Bausteine unberuehrt, nichts gesendet',not tx() and L.sim_can_reg(0,0)==0 and L.sim_can_reg(1,0)==0)
# Vorlage E46
def e46(k): k.can_on[0]=1; candef.e46(k)
cfg,e=start(e46,warte=1200); v=e.live()
check('Bit-Timing wie Seriencode (PRESDIV 7, 10 Tq, 500k)',L.sim_can_reg(0,8)==0x0792 and L.sim_can_reg(0,6)==0x0002,'%04x %04x'%(L.sim_can_reg(0,6),L.sim_can_reg(0,8)))
for cid,ms in ((0x316,10),(0x329,10),(0x545,100)):
    m=von(cid,seit=L.sim_time()-1e6); d=[b.us-a.us for a,b in zip(m,m[1:])]
    check('0x%X alle %d ms'%(cid,ms),len(m)>=int(1000/ms)-2 and abs(sum(d)/len(d)/1000-ms)<ms*0.1 and m[-1].dlc==8,'%d Stueck, Abstand %.1f..%.1f ms'%(len(m),min(d)/1000,max(d)/1000))
m=von(0x316)[-1]; rpm=(m.d[2]|m.d[3]<<8)/6.4
check('0x316: Drehzahl wie im BMW-Format',abs(rpm-v['rpm'])<=2 and m.d[0]==5,'%.0f (Ist %d)'%(rpm,v['rpm']))
m=von(0x329)[-1]; t=m.d[1]*0.75-48
check('0x329: Wassertemperatur',abs(t-80)<=2,'%.1f Grad'%t)
check('0x545: Kontrollleuchte aus, ohne Fehler',von(0x545)[-1].d[0]==0)
check('nur Bus A',not any(m.bus for m in tx()))
# eigene Botschaft: Formate, Zaehler, Pruefsumme, 29 Bit, Bus B, 250k
def frei(k):
    k.can_on[1]=1; k.can_rate[1]=2
    candef.set_frame(k,0,'tx',0x18FF0042,bus=1,ms=20,dlc=8)
    for i,s in enumerate(((0,'u16be','rpm'),(2,'s16le','adv',1,1,0),(4,'u8','map'),(5,'u8','counter',1,1,15),(6,'bit','const',1,1,0),(7,'u8','checksum'))):
        candef.set_sig(k,i,0,*s)
    k.cans[4].pos=49; k.cans[4].ofs=1
cfg,e=start(frei); v=e.live(); m=von(0x18FF0042,1)
a,b=m[-2],m[-1]
check('29-Bit-Kennung auf Bus B',b.ext==1 and b.bus==1,'0x%X'%b.id)
check('250 kbit/s eingestellt',L.sim_can_reg(1,8)==0x0F92 and L.sim_can_reg(0,0)==0)
check('u16 und s16 in beiden Byte-Folgen',abs((b.d[0]<<8|b.d[1])-v['rpm'])<=2 and abs((b.d[2]|b.d[3]<<8)-v['adv_01'])<=2 and b.d[4]==60,'%s'%bytes(b.d).hex())
check('Zaehler 0..15 laeuft',(b.d[5]-a.d[5])%16==1 and max(x.d[5] for x in m)<=15)
check('Einzelbit',b.d[6]==2)
x=0
for byte in b.d: x^=byte
check('Pruefsumme (XOR ueber die anderen Bytes)',x==0)
# Skalierung saettigt statt ueberzulaufen
def sat(k): k.can_on[0]=1; candef.set_frame(k,0,'tx',0x100,ms=10); candef.set_sig(k,0,0,0,'u8','rpm'); candef.set_sig(k,1,0,1,'s8','rpm',-1,1,0); candef.set_sig(k,2,0,7,'u16be','rpm')
cfg,e=start(sat); m=von(0x100)[-1]
check('Zu grosse Werte begrenzt, Signal ueber das Ende verworfen',list(m.d)==[255,128,0,0,0,0,0,0],bytes(m.d).hex())
# Empfang
def empf(k):
    k.can_on[0]=1; candef.set_frame(k,0,'rx',0x1F0,ms=100); candef.set_frame(k,1,'rx',0x1ABCDE,ms=0); candef.set_frame(k,2,'tx',0x200,ms=10)
    candef.set_sig(k,0,0,0,'u16le','vss',1,16,0); candef.set_sig(k,1,0,2,'u8','egt',5,1,100); candef.set_sig(k,2,0,27,'bit','switch')
    candef.set_sig(k,3,1,0,'s16be','oilt'); candef.set_sig(k,4,2,0,'u16be','vss'); candef.set_sig(k,5,2,2,'u16be','egt')
cfg,e=start(empf); v=e.live()
check('Ohne Empfang: ungueltig, Wert 0',v['can_valid']==0 and v['vss']==0 and v['can_rx']==0)
s=1600
n=rx(0,0x1F0,[s&255,s>>8,150,0x08]); L.sim_go(5); v=e.live()
check('Empfang mit Skalierung',n==0 and v['vss']==100 and v['egt']==850 and v['switch']==1 and v['can_rx']&1,'VSS %d, EGT %d, Schalter %d'%(v['vss'],v['egt'],v['switch']))
rx(0,0x1F0,[s&255,s>>8,150,0x08]); L.sim_go(15); m=von(0x200)[-1]
check('Empfangene Werte lassen sich weitersenden',(m.d[0]<<8|m.d[1])==100 and (m.d[2]<<8|m.d[3])==850)
rx(0,0x1ABCDE,[0xFF,0x38],ext=1); L.sim_go(10); v=e.live()
check('29-Bit-Empfang, negativer Wert',v['oilt']==-200 and v['can_rx']&2)
check('Fremde Kennung wird nicht angenommen',rx(0,0x1F1,[1])==-1 and rx(1,0x1F0,[1])==-1)
rx(0,0x1F0,[s&255,s>>8,150,0x08]); L.sim_go(5)               # frisch, sonst greift der Verfall nach 100 ms
rx(0,0x1F0,[0x40,0x06]); L.sim_go(5); v=e.live()
check('Zu kurze Botschaft: fehlende Signale bleiben',v['vss']==100 and v['egt']==850)
L.sim_go(200); v=e.live()
check('Zeitueberschreitung: Werte 0 und ungueltig',v['vss']==0 and v['egt']==0 and not v['can_rx']&1 and v['oilt']==-200,'rx %x gueltig %x'%(v['can_rx'],v['can_valid']))
check('Falsche Bitrate wird nicht gehoert',rx(0,0x1F0,[1,0],bit=4.0)==-1)
# Kein Teilnehmer am Bus
cfg,e=start(e46,warte=300); L.sim_can_noack(1); L.sim_go(500); v=e.live()
check('Ohne Quittung: Motor laeuft weiter, Zaehler steigt',v['can_txfail']>20 and v['sync']==2 and v['pw_us']>1000,'%d nicht abgesetzt'%v['can_txfail'])
L.sim_can_noack(0); n0=len(tx()); L.sim_go(200)
check('Bus wieder da: sendet weiter',len(tx())-n0>30)
# Vorlage ueber K-Line bei laufendem Motor
def an(k): k.can_on[0]=1
cfg,e=start(an)
check('Ein, aber keine Botschaft belegt: still',not tx())
candef.e46(e); L.sim_go(300)
check('Vorlage ueber K-Line: sendet sofort',len(von(0x316))>=20,'%d x 0x316'%len(von(0x316)))
candef.set_frame(e,0,'tx',0x317,ms=10); L.sim_go(100); t0=L.sim_time(); L.sim_go(100)
check('Kennung im Betrieb aendern',von(0x317,seit=t0) and not von(0x316,seit=t0))
candef.set_frame(e,0,'off',0); L.sim_go(50); t0=L.sim_time(); L.sim_go(100)
check('Botschaft abschalten',not von(0x317,seit=t0))
def nein(f):
    try: f(); return False
    except RuntimeError: return True
check('Unsinn wird abgewiesen (Bus 3, Sendeabstand 1 ms)',nein(lambda:candef.set_frame(e,1,'tx',0x100,bus=3)) and nein(lambda:candef.set_frame(e,1,'tx',0x100,ms=1)))
# Last: alle 16 Botschaften
def voll(k):
    k.can_on[:]=(1,1)
    for i in range(16): candef.set_frame(k,i,'tx',0x300+i,bus=i&1,ms=10)
    for i in range(40): candef.set_sig(k,i,i%16,(i//16)*2,'u16be','rpm')
cfg,e=start(voll,rpm=7000,warte=1000); v=e.live()
n=len([m for m in tx() if m.us>L.sim_time()-500e3])
check('16 Botschaften auf beiden Bussen bei 7000/min',n>=16*48 and v['sync']==2 and v['can_txfail']==0,'%d in 500 ms'%n)
# Speicherbild wie im Steuergeraet (big-endian)
class Bild(Modell):
    big=True
    def __init__(self): self.m=bytearray(cal.to_bytes(sim.config()))
    def write(self,o,d): self.m[o:o+len(d)]=d
b=Bild(); candef.e46(b); soll=sim.config(); candef.e46(soll)
check('Vorlage ergibt im Geraet dasselbe Speicherbild wie in der Datei',bytes(b.m)==cal.to_bytes(soll))
print('GESAMT:','ok' if ok else 'FEHLER')
