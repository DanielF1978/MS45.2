"""engine.c als PowerPC-Code in Unicorn: Befehle je Zahn zaehlen und mit dem PC-Ergebnis vergleichen."""
import ctypes as C, subprocess, sim
from unicorn import *; from unicorn.ppc_const import *
syms={l.split()[2]:int(l.split()[0],16) for l in subprocess.check_output(['llvm-nm','/tmp/engine_ppc.elf']).decode().split('\n') if l}
def big(cls):
    f=[]
    for n,t in cls._fields_: f.append((n,sim.u32 if t is C.c_void_p else conv(t)))
    return type('B'+cls.__name__,(C.BigEndianStructure,),{'_fields_':f})
def conv(t):
    if issubclass(t,C.Structure): return big(t)
    if issubclass(t,C.Array): return conv(t._type_)*t._length_
    return t
def be(obj):
    B=big(type(obj)); b=B()
    def cp(src,dst,set_):
        if isinstance(src,C.Structure):
            for n,t in src._fields_:
                v=getattr(src,n)
                if isinstance(v,(C.Structure,C.Array)): cp(v,getattr(dst,n),None)
                else: setattr(dst,n,v)
        else:
            for i in range(len(src)):
                if isinstance(src[i],(C.Structure,C.Array)): cp(src[i],dst[i],None)
                else: dst[i]=src[i]
    cp(obj,b,None); return bytes(b)
mu=Uc(UC_ARCH_PPC,UC_MODE_32|UC_MODE_BIG_ENDIAN)
for base in (0x10000,0x100000,0x200000,0x300000): mu.mem_map(base,0x10000)
mu.mem_write(0x10000,open('/tmp/engine_ppc.bin','rb').read())
CFG,ENG,SEN,STK,RET=0x100000,0x104000,0x105000,0x20F000,0x300000
assert len(be(sim.config()))<=ENG-CFG, "Konfiguration ueberlappt den Motorzustand"
mu.mem_write(CFG,be(sim.config()))
count=[0]
def hook(u,a,s,d): count[0]+=1
mu.hook_add(UC_HOOK_CODE,hook,begin=0x10000,end=0x1FFFF)
def call(f,*args):
    count[0]=0
    mu.reg_write(UC_PPC_REG_1,STK); mu.reg_write(UC_PPC_REG_LR,RET)
    for i,a in enumerate(args): mu.reg_write(UC_PPC_REG_3+i,a&0xffffffff)
    mu.emu_start(syms[f],RET,count=200000)
    assert mu.reg_read(UC_PPC_REG_PC)==RET, f
    return count[0]
call('ec_init',ENG,CFG)
host=sim.Eng(); cfg=sim.config(); sim.L.ec_init(C.byref(host),C.byref(cfg))
s=sim.Sens(95,13800,80,30,40); mu.mem_write(SEN,be(s))
def pe_state():
    # Lage im PPC-Speicher: nach dem 4-Byte-Zeiger wie im PC, Zeiger dort 8 Byte
    raw=mu.mem_read(ENG,C.sizeof(sim.Eng))
    B=big(sim.Eng)      # Zeiger auf PowerPC 4 Byte
    return B.from_buffer_copy(bytes(raw[:C.sizeof(B)]))
now,nxt,k,worst_t,worst_ms,diff,n=1000,1000,0,0,0,0,0
rpm=7000.0; per=int(2500*60000/rpm/36)
while n<3000:
    now+=per; k+=1; rpm=600+6000*min(1,n/2000); per=int(2500*60000/rpm/36)
    while nxt<now:
        worst_ms=max(worst_ms,call('ec_1ms',ENG,SEN,nxt)); sim.L.ec_1ms(C.byref(host),C.byref(s),nxt); nxt+=2500
    if k%36==35: continue
    worst_t=max(worst_t,call('ec_tooth',ENG,now)); sim.L.ec_tooth(C.byref(host),now); n+=1
    p=pe_state()
    for f in ('sync','idx','rpm','pw_us','adv','dwell_us','duty'):
        diff+=getattr(p,f)!=getattr(host,f)
    for a in ('ign','inj'):
        for i in range(2):
            for f in ('state','t_on','t_off'): diff+=getattr(getattr(p,a)[i],f)!=getattr(getattr(host,a)[i],f)
print(f'{n} Zaehne, Abweichungen PowerPC gegen PC: {diff}, sync={host.sync}, rpm={host.rpm}')
tooth_us=60e6/7000/36
for name,c in (('ec_tooth (schlimmster Fall)',worst_t),('ec_1ms (schlimmster Fall)',worst_ms)):
    print(f'{name}: {c} Befehle, bei angenommen 2 Takten je Befehl und 40 MHz {c*2/40:.1f} us')
print(f'Zahnzeit bei 7000/min: {tooth_us:.0f} us; CPU-Last ca. {(worst_t*2/40/tooth_us + worst_ms*2/40/1000)*100:.1f} %')
