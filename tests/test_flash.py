"""Flashtreiber fl.c im PowerPC-Emulator gegen ein eigenes Modell des Am29BL802CB. Der Flash ist hier nur Peripherie:
wird waehrend eines Zugriffs auch nur ein Befehl aus ihm geholt, bricht der Lauf ab.  python3 test_flash.py standalone.elf"""
import sys, struct, subprocess, random
from unicorn import *
from unicorn.ppc_const import *
elf = sys.argv[1] if len(sys.argv) > 1 else '../firmware/flash/standalone.elf'
sym = {l.split()[-1]: int(l.split()[0], 16) for l in subprocess.run(['llvm-nm', elf], capture_output=True, text=True).stdout.splitlines()}
subprocess.run(['llvm-objcopy', '-O', 'binary', '-j', '.ram', elf, '/tmp/ram.bin'], check=True)
ok = True
def check(n, c, t=''):
    global ok; ok &= bool(c); print('%-4s %-62s %s' % ('ok' if c else 'FEHL', n, t))
SEK = 0x80000
class Chip:
    def __init__(s, block=True):
        s.mem = bytearray(b'\xFF' * 0x100000); s.seq = []; s.busy = 0; s.block = block; s.modus = 'lesen'; s.tog = 0
        s.br0 = 0xFFF00000 | (0x19 if block else 0x3) ; s.br_start = s.br0; s.err = []; s.progs = 0; s.rest = 0; s.wd = 0; s.wk = 0; s.bad = None
    def rd(s, u, o, n, d):
        if s.block != (not s.br0 & 2) : s.err.append('Lesen: Baustein und Buscontroller uneins')
        if s.modus == 'prog':
            s.busy -= 1; s.tog ^= 0x40
            if s.busy <= 0 and s.bad is None: s.modus = 'lesen'
            else: return ((~s.ziel[1] & 0x80) | s.tog | (0x20 if s.busy < -5 else 0))
        if s.modus == 'loeschen' and o >= SEK and o < SEK + 0x40000:
            s.rest -= 1; s.tog ^= 0x40
            if s.rest <= 0: s.mem[SEK:SEK+0x40000] = b'\xFF' * 0x40000; s.modus = 'lesen'
            else: return 0x08 | s.tog
        elif s.modus == 'loeschen': s.err.append('Lesen ausserhalb waehrend des Loeschens %x' % o)
        if s.modus == 'halt' and SEK <= o < SEK + 0x40000: s.tog ^= 4; return 0x80 | s.tog & 4
        return int.from_bytes(s.mem[o:o+n], 'big')
    def wr(s, u, o, n, v, d):
        if n != 2: s.err.append('kein Halbwort')
        if s.block and v not in (0xF0, 0xAA, 0x55, 0xC0, 0x00): s.err.append('Befehl %x im Blockmodus' % v)
        if s.br0 & 0x100: s.err.append('Schreibschutz')
        if s.modus == 'loeschen':
            if v == 0xB0: s.modus = 'halt'
            else: s.err.append('Befehl %x beim Loeschen' % v)
            return
        if s.modus == 'halt':
            if v == 0x30: s.modus = 'loeschen'
            elif v != 0xF0: s.err.append('Befehl %x angehalten' % v)
            return
        if s.modus == 'prog':
            if v == 0xF0: s.modus = 'lesen'; s.seq = []
            else: s.err.append('Befehl beim Programmieren')
            return
        if v == 0xF0 and not (s.seq and s.seq[-1][1] == 0xA0): s.seq = []; return
        s.seq.append((o & 0xFFF, v, o)); q = s.seq; k = [(a, b) for a, b, _ in q]
        U = [(0xAAA, 0xAA), (0x554, 0x55)]
        if len(q) <= 2:
            if k != U[:len(q)]:
                if not (v == 0xB0 or v == 0x30): s.err.append('Folge %s' % k)
                s.seq = []
        elif k[2] == (0xAAA, 0xA0):
            if len(q) == 4:
                alt = int.from_bytes(s.mem[o:o+2], 'big'); s.progs += 1
                s.mem[o:o+2] = (alt & v).to_bytes(2, 'big'); s.ziel = (o, v); s.busy = 12; s.modus = 'prog'; s.seq = []
        elif k[2] == (0xAAA, 0xC0):
            if len(q) == 4: s.block = v == 1; s.seq = []
        elif k[2] == (0xAAA, 0x80):
            if len(q) == 6:
                if k[3:5] == U and v == 0x30 and o == SEK: s.modus = 'loeschen'; s.rest = 61234
                else: s.err.append('Loeschfolge %s' % k)
                s.seq = []
        else: s.err.append('Folge %s' % k); s.seq = []
def maschine(chip, off_verschoben=0):
    uc = Uc(UC_ARCH_PPC, UC_MODE_PPC32 | UC_MODE_BIG_ENDIAN)
    uc.mem_map(0x3F9000, 0x7000); uc.mem_write(0x3F9800, open('/tmp/ram.bin', 'rb').read())
    uc.mem_map(0x10000, 0x1000)
    uc.mmio_map(0xFFF00000, 0x100000, chip.rd, None, chip.wr, None)
    def srd(u, o, n, d): return chip.br0 if o == 0x100 else 0
    def swr(u, o, n, v, d):
        if o == 0x100: chip.br0 = v
        elif o == 0xE:
            if v == 0xAA39 and chip.wk == 0x556C: chip.wd += 1
            chip.wk = v
    uc.mmio_map(0x2FC000, 0x1000, srd, None, swr, None)
    return uc
def ruf(uc, fn, *a):
    uc.reg_write(UC_PPC_REG_1, 0x3FFF00); uc.reg_write(UC_PPC_REG_LR, 0x10000)
    for i, x in enumerate(a): uc.reg_write(UC_PPC_REG_3 + i, x)
    uc.emu_start(sym[fn], 0x10000)
    r = uc.reg_read(UC_PPC_REG_3); return r - (1 << 32) if r >> 31 else r
for block in (True, False):
    c = Chip(block); uc = maschine(c); n = 'Blockmodus' if block else 'Einzelzugriff'
    random.seed(3); w = [random.randrange(65536) for _ in range(400)]
    for i in range(0, 400, 4):
        uc.mem_write(0x3FF900, struct.pack('>4H', *w[i:i+4])); r = ruf(uc, 'fl_schreiben', 0x1000 + 2 * i, 0x3FF900, 4)
        if r: break
    check(n + ': 400 Halbworte geschrieben', not r and c.mem[SEK+0x1000:SEK+0x1000+800] == struct.pack('>400H', *w), c.err[:3])
    check('  danach alter Bus- und Bausteinzustand', c.br0 == c.br_start and c.block == block and c.modus == 'lesen' and not c.err)
    uc.mem_write(0x3FF900, b'\xFF\xFF'); r = ruf(uc, 'fl_schreiben', 0x1000, 0x3FF900, 1) if w[0] != 0xFFFF else -1
    check('  0 laesst sich nicht auf 1 schreiben: Fehler, Baustein wieder lesbar', r == -1 and c.modus == 'lesen' and c.br0 == c.br_start and c.block == block)
    check('  ausserhalb des Speichers abgelehnt', ruf(uc, 'fl_schreiben', 0x40000, 0x3FF900, 1) == -1)
    c.err.clear(); vor = bytes(c.mem[:SEK]); k = 0
    while True:
        r = ruf(uc, 'fl_loeschen'); k += 1
        if r: break
        if c.modus != 'halt' and c.rest > 0: check('  angehalten', False); break
        if c.block or not c.br0 & 2: check('  Einzelzugriff waehrend des Loeschens', False); break
    check('  Loeschen in Scheiben', r == 1 and k > 1 and c.mem[SEK:SEK+0x40000] == b'\xFF' * 0x40000 and not c.err, '%d Scheiben, Watchdog %d x bedient %s' % (k, c.wd, c.err[:2]))
    check('  Rest unberuehrt, alter Zustand', bytes(c.mem[:SEK]) == vor and c.br0 == c.br_start and c.block == block and c.modus == 'lesen')
print('GESAMT', 'ok' if ok else 'FEHLER'); sys.exit(not ok)
