"""Emuliert die Bauvariante ohne Seriensoftware (standalone.ld): Eintritt direkt bei 0xFFF717B4.
Peripherie (TPU/QADC aus hw/model.c, MU-Modell, K-Line).
  python3 test_standalone.py <standalone.bin> [eigener Dump, 1 MB]"""
import sys, os, ctypes as C
from unicorn import *
from unicorn.ppc_const import *
TESTS = os.path.dirname(os.path.abspath(__file__)); HERE = os.path.join(TESTS, '..', 'firmware', 'flash'); IMG = os.path.abspath(sys.argv[1])
sys.path[:0] = [TESTS, HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'hw')]
os.chdir(os.path.join(HERE, '..', 'hw'))
import sim, test_hw as T
L = T.L; D = C.c_double
L.sim_rd.restype = C.c_uint16; L.sim_step.argtypes = [D]; L.sim_time.restype = D; L.sim_setup.argtypes = [C.c_void_p]
stock = open(sys.argv[2], 'rb').read() if len(sys.argv) > 2 else b'\xFF' * 0x100000     # ohne Dump: leerer Bootbereich
teil = open(IMG, 'rb').read()
patched = bytearray(stock); patched[0xFFF717B4 - 0xFFF00000: 0xFFF717B4 - 0xFFF00000 + len(teil)] = teil
patched = bytes(patched)
FLASH_US = float(os.environ.get('FLASH_US', 0.15))
SEL_AN = 53; QREGS = (0x304800, 0x30480A, 0x30480C, 0x30480E)

def run(flash, volt, dur_ms, pts=((0,0),), mu_off_at=None, mu_dead=False, mapk=60, kl=()):
    cfg = sim.config()
    t = (D*len(pts))(*[p[0] for p in pts]); r = (D*len(pts))(*[p[1] for p in pts])
    L.sim_reset(t, r, len(pts), 0.0, 0.0, 1); L.sim_setup(C.byref(cfg))
    T.apply(cfg, 20, mapk); T.AN[0][SEL_AN] = max(0, min(1023, round(volt/5*1023)))
    uc = Uc(UC_ARCH_PPC, UC_MODE_PPC32 | UC_MODE_BIG_ENDIAN)
    uc.mem_map(0xFFF00000, 0x100000, UC_PROT_READ | UC_PROT_EXEC); uc.mem_write(0xFFF00000, flash)
    uc.mem_map(0x3F9000, 0x7000); uc.mem_write(0x3F9000, b'\xA5' * 0x7000)     # RAM mit Muell
    st = dict(wd_last=0.0, wd_gap=0.0, wd_key=None, ram=False, xip=False, frames=[], polls=0, low_sp=0x400000)
    mios = {}; atic = []; relais = []
    qs = {}; mu = dict(k=0, q=0, sent=None, err=0, right=0, wrong=0)
    def now(): return L.sim_time()
    uc.mmio_map(0x304000, 0x1000, lambda u,o,s,d: L.sim_rd(0x304000+o), None, lambda u,o,s,v,d: L.sim_wr(0x304000+o, v), None)
    def sys_wr(u, o, s, v, d):
        if o == 0x00E:
            if v == 0xAA39 and st['wd_key'] == 0x556C:
                st['wd_gap'] = max(st['wd_gap'], now() - st['wd_last']); st['wd_last'] = now()
            st['wd_key'] = v
        else: raise RuntimeError('Schreibzugriff auf Systemregister %x' % o)
    uc.mmio_map(0x2FC000, 0x1000, lambda *a: 0, None, sys_wr, None)
    def mu_reply():
        tx = [qs.get(0x180 + 2*(13+i), 0) & 0xFF for i in range(8)]
        if mu_dead: rx = [0]*8
        else:
            rx = [0]*7
            if tx[0] == 0x7E: rx[1] = 0x7E; st['polls'] += 1
            else:
                x = 0
                for v in tx[:7]: x ^= v
                assert x == tx[7], 'MC-Pruefsumme falsch'
                s = rx[1] = tx[1]; st['frames'].append((now()/1000, s))
                if s in (0x12, 0x3B, 0xCF): rx[4] = 1
                elif s == 0xAD:
                    mu['k'] += 1; ans = tx[3] >> 2
                    if mu['k'] % 2 == 1:
                        if mu['sent'] is not None and mu['k'] > 3:
                            if ans == 0x39 - mu['sent']: mu['right'] += 1; mu['err'] = max(0, mu['err']-1)
                            else: mu['wrong'] += 1; mu['err'] = min(63, mu['err']+3)
                        if mu['sent'] is not None: mu['q'] = (mu['q'] + 5) % 60
                        mu['sent'] = mu['q']
                    rx[2] = (mu['q'] << 2) & 0xFF
                    if mu_off_at is not None and now() > mu_off_at*1000: rx[2] |= 1
                    rx[3] = 0x3E if (mu['k']//8) % 2 else 0
                    rx[4] = mu['err']
            x = 0
            for v in rx: x ^= v
            rx.append(x)
        for i in range(8): qs[0x140 + 2*(13+i)] = rx[i]
    def q_wr(u, o, s, v, d):
        if 0x008 <= o < 0x010: L.sim_wr(0x305000 + o, v); return
        qs[o] = v
        if o == 0x01A and v & 0x8000:
            a, b = qs[0x01C] & 0x1F, (qs[0x01C] >> 8) & 0x1F
            tx = tuple(qs[0x180 + 2*i] & 0xFF for i in range(a, b+1))
            cmd = [qs.get(0x1C0 + i, 0) & 0xFF for i in range(a, b+1)]
            if qs.get(0x018) == 0xA10A:
                assert v == 0x9402 and cmd == [0xBB]*(b-a) + [0x3B], 'Endstufe: falsche QSPI-Einstellung %s' % cmd
                atic.append(tx)
            elif qs.get(0x018) == 0x800B:
                assert v == 0x8A01 and cmd == [0xBD]*(b-a) + [0x3D], 'EEPROM: falsche QSPI-Einstellung %s' % cmd
                assert tx[0] in (3, 5), 'EEPROM: beim Start nur lesen'
                for i in range(a, b+1): qs[0x140 + 2*i] = 0xFF
            else:
                assert qs.get(0x018) == 0xA314 and (a, b) == (13, 20), 'MU: falsche QSPI-Einstellung'
                mu_reply()
            qs[0x01E] = 0x80
    def q_rd(u, o, s, d):
        if 0x008 <= o < 0x010: return L.sim_rd(0x305000 + o)
        if o == 0x01F: return qs.get(0x01E, 0) & 0xFF
        return qs.get(o, 0)
    uc.mmio_map(0x305000, 0x1000, q_rd, None, q_wr, None)
    def io_wr(u, o, s, v, d):
        mios[o] = v
        if o == 0x100 and mios.get(0x102, 0) & 0x20: relais.append((now()/1000, not v & 0x20))
    uc.mmio_map(0x306000, 0x1000, lambda u,o,s,d: mios.get(o, 0), None, io_wr, None)
    def block(u, a, size, d):
        flash = a >= 0xFFF00000
        L.sim_step(size/4 * (FLASH_US if flash else 0.06))
        if st['ram'] and 0xFFF72400 <= a < 0xFFFFFE00: st['xip'] = True
        if 0x3F9800 <= a < 0x3FF800: st['ram'] = True
        sp = u.reg_read(UC_PPC_REG_1)
        if 0x3F0000 < sp < st['low_sp']: st['low_sp'] = sp
        if now() >= dur_ms*1000: u.emu_stop()
    uc.hook_add(UC_HOOK_BLOCK, block)
    st['q0'] = [L.sim_rd(a) for a in QREGS]
    pc = 0xFFF717B4
    try:
        uc.emu_start(pc, 0)
    except UcError as e:
        raise RuntimeError('%s bei %08x' % (e, uc.reg_read(UC_PPC_REG_PC)))
    st['wd_gap'] = max(st['wd_gap'], now() - st['wd_last'])
    st['q1'] = [L.sim_rd(a) for a in QREGS]
    st['mu'] = mu; st['atic'] = atic; st['relais'] = relais
    st['pumpe'] = [(e.us/1000, not e.level) for e in (T.Ev*C.c_int.in_dll(L, 'nev').value).in_dll(L, 'ev') if e.mod == 0 and e.ch == 7]
    st['mios'] = mios; st['r0'] = uc.reg_read(UC_PPC_REG_0); st['t'] = now()/1000; st['cfg'] = cfg
    n = C.c_int.in_dll(L, 'nev').value; st['ev'] = (T.Ev*n).in_dll(L, 'ev')
    return st

def sparks(st, pts, mapk, ab_ms=0):
    cfg = st['cfg']; on = {}; errs = []; dw = []
    for e in st['ev']:
        if e.mod != 1: continue
        if e.level: on[e.ch] = e
        elif e.ch in on:
            a = on.pop(e.ch)
            if a.us < ab_ms*1000: continue
            g = 0 if e.ch in (0,3) else 1
            rpm = T.interp(pts, e.us/1000)
            soll = cfg.crank_adv/10 if rpm < cfg.crank_rpm else sim.L.zw_get(C.byref(cfg.adv), int(rpm), mapk)/10 + sim.L.curve_get(C.byref(cfg.adv_clt), 20)/10
            errs.append(abs(((g*180 - e.angle) + 180) % 360 - 180 - soll)); dw.append((e.us - a.us)/1000)
    return sorted(errs), dw

ok = True
def check(name, cond, text=''):
    global ok; ok &= bool(cond)
    print('%-4s %s %s' % ('ok' if cond else 'FEHL', name, text), flush=True)

pts = ((0,220),(700,220),(1200,3000))
s = run(patched, 2.5, 4000, pts)
e, dw = sparks(s, pts, 60)
check('Standalone startet und laeuft', s['ram'] and s['xip'] and s['low_sp'] > 0x3FF800, 'Stack tiefstens %#x' % s['low_sp'])
check('Watchdog', s['wd_gap'] < 50000, 'groesster Abstand %.1f ms (Grenze 100)' % (s['wd_gap']/1000))
es, _ = sparks(s, pts, 60, 1700)
check('Zuendung stationaer', es and es[int(len(es)*.99)] < 1.5, '3000/min: %d Funken, Fehler median %.2f, max %.2f Grad' % (len(es), es[len(es)//2], es[-1]))
check('Zuendung', len(e) > 100 and e[len(e)//2] < 1.0, '%d Funken, Fehler median %.2f, 99%% %.2f, max %.2f Grad, Ladezeit %.2f..%.2f ms' %
      (len(e), e[len(e)//2], e[int(len(e)*.99)], e[-1], min(dw), max(dw)) if e else 'keine Funken')
m = s['mu']; fr = s['frames']
check('MU', fr and fr[-1][1] == 0xAD and sum(x[1] == 0x12 for x in fr) == 1 and m['right'] > 3*m['wrong'] and m['err'] < 12,
      '%d Telegramme ohne Neustart, Antworten richtig %d, abweichend %d, Zaehler %d, 7E %d' % (len(fr), m['right'], m['wrong'], m['err'], s['polls']))
START = [(0xB0,0xB0),(0xD6,0xDA),(0xCA,0xCA),(0xEA,0xEA),(0xFC,0xF0),(0x14,0x10),(0xA0,0xA0),(0x70,0x70)]
check('Endstufenbausteine', s['atic'][:8] == START and len(s['atic']) > 1000 and (0xAA,0xAA,0xA0,0xA0) in s['atic'],
      '%d Telegramme, Startfolge wie im Original' % len(s['atic']))
r = s['relais']; p = s['pumpe']
check('Hauptrelais', r and r[-1][1] and s['mios'].get(0x102, 0) & 0x20, 'ein nach %.0f ms' % next(t for t, on in r if on))
check('Kraftstoffpumpe', p and p[-1][1], 'ein nach %.0f ms, bleibt an' % next(t for t, on in p if on))

print('GESAMT', 'ok' if ok else 'FEHL')
sys.exit(0 if ok else 1)
