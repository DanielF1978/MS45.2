"""Laufzeit des fertigen Programms (standalone.elf) im Emulator:
startet direkt bei _ram_entry, der zeitkritische Teil wird wie dort von Hand vorkopiert (das Kopieren
selbst ist in test_standalone.py geprueft, hier geht es nur um die Laufzeitreserve bei hoher Drehzahl).
  python3 bench_standalone.py [--elf DATEI] [--profil] [--diagnose] FALL RPM [FLASH_US] [dauer_ms]
  python3 bench_standalone.py --pruefen             Grenzen einhalten (Teil der Tests), ca. 40 s
  python3 bench_standalone.py --tabelle             alle Faelle, nutzt alle Kerne
FALL: grund | doku | voll | serie | voll4 | v8 | v12 | revmatch.  Befehlszeiten sind ANGENOMMEN (RAM 0,06 us, Flash FLASH_US),
die QSPI-Dauer ist aus den Registerwerten gerechnet. Nichts davon ist am Geraet gemessen."""
import sys, os, struct, subprocess, ctypes as C
from unicorn import *
from unicorn.ppc_const import *
TESTS = os.path.dirname(os.path.abspath(__file__)); HERE = os.path.join(TESTS, '..', 'firmware', 'flash')
sys.path[:0] = [TESTS, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'hw')]
os.chdir(os.path.join(HERE, '..', 'hw'))
import sim, cal, candef, gpo, test_hw as T
L = T.L; D = C.c_double
L.sim_rd.restype = C.c_uint16; L.sim_step.argtypes = [D]; L.sim_time.restype = D; L.sim_setup.argtypes = [C.c_void_p]
L.sim_cam_add.argtypes = [C.c_int, D, D]; L.sim_cam.argtypes = [C.c_int, D, D]
L.sim_vvt.argtypes = [C.c_int, C.c_int, D, D, D, D]
RAM_US = 0.06
CJ = {}                                        # Telegramme an den Lambdabaustein je Befehl
QSPI = float(os.environ.get('QSPI', 1))        # 0 = Telegramme ohne Dauer

def fall(name):
    c = sim.config(36, 1) if name == 'voll4' else sim.config(60, 2)
    if name != 'voll4': sim.zylinder(c, (1, 5, 3, 6, 2, 4))
    c.ase_ms = 0; c.rev_limit = 9900; c.dfco_rpm = 9000
    if name == 'grund': return c
    if name in ('v8', 'v12'):                           # wie serie, zwei Zylinder je Ausgang
        folge = (1, 5, 4, 8, 6, 3, 7, 2) if name == 'v8' else (1, 7, 5, 11, 3, 9, 6, 12, 2, 8, 4, 10)
        c = fall('serie'); sim.zylinder(c, folge); return c
    c.can_on[0] = 1; candef.e46(c)
    c.knk_on = 1; c.lam_on = 2; c.lam_ctl = 1; c.tq_on = 2; c.idle_mode = 1; c.idle_out = sim.OUT['ISA_A']
    if name == 'doku': return c
    # voll: dazu Getriebe-CAN mit den meisten Botschaften, HFM, Nocke (sequentiell), VANOS, E-Gas, Nachkat,
    # Wandfilm, Flex, Duesenrechnung, Motorschutz, Schalter, Ladedruck, Luefter, 5 freie Ausgaenge, Drehzahlmesser
    c.can_on[1] = 1; c.etc_on = 1; candef.getriebe(c, '6hp-bn2000')
    c.load_mode = 2; c.disp_ccm = 2979; c.hfm_raw_min = 40
    c.cam_on = 1; c.cam_ch = 10; c.cam_rising = 1; c.cam_angle = 1000
    c.vvt_ch[:] = (10, 12); c.vvt_out[:] = (sim.OUT['VANOS0'], sim.OUT['VANOS1'])
    for m in (c.vvt_map_in, c.vvt_map_ex):
        for l in range(12):
            for r in range(12): m.v[l][r] = 15
    c.nk_on = 2; c.nk_ctl = 1; c.wf_on = 1; c.inj_flow = 237; c.lam_fuel = 1; c.baro_on = 1
    c.ff_src = 2; c.ch_sw[0] = 49; c.lean_on = 1; c.oilt_src = 1; c.oilp_src = 1; c.ch_oilt = 47; c.ch_oilp = 46
    c.boost_out = sim.OUT['X3_21']; c.boost_cut_kpa = 240; c.fan_out = sim.OUT['X4_4']; c.fan_mode = 1
    c.th_out = sim.OUT['X3_12']; c.tc_on = 1
    c.sw_lc.src = c.sw_pit.src = sim.SW_AN2; c.sw_map.src = sim.SW_ON; c.ch_sw[1] = 45
    c.tacho_out = sim.OUT['X4_3']; c.tacho_ppr = 3
    for i, s in enumerate(('out=X4_18 wenn=rpm>4000 und=tps>5', 'out=X4_19 wenn=clt>60 oder=map>150', 'out=X4_2 wenn=rpm<3000',
                           'wenn=rpm>9500 zuend=-3', 'out=X4_20 wenn=load>40 und=rpm>2500')):
        gpo.setzen(c, i, s.split())
    if name not in ('serie', 'klopf', 'revmatch'): return c
    # serie: dazu alle Serienfunktionen, die gleichzeitig laufen koennen
    O = sim.OUT
    c.tev_out = O['ISA_B']; c.tev_hz = 30; c.tev_max = 80; c.tev_auf_s = 20; c.tev_zu_s = 5
    c.sl_pumpe = O['X4_30']; c.sl_ventil = O['X3_39']; c.ac_out = O['X4_29']; c.eb_out = O['X3_40']; c.kk_out = O['X4_21']; c.mil_out = O['X2_1']
    c.kh_s = 60; c.st_on = 1; c.nl_s = 60; c.vmax = 250; c.gra_on = 1; c.sw_neu[6].src = c.sw_neu[0].src = sim.SW_ON
    c.ll_zw_p = 5; c.ll_zw_max = 60; c.ll_lern = 1; c.ll_dash = 10; c.mf_on = 1; c.mon_on = 1; c.mon_ds = 25; c.mon_tol = 100
    c.la_on = c.kal_on = c.aus_on = c.kat_on = c.bt_on = 1; c.diag = 0xFFF; c.ar_p = 2; c.ls_ret = 50; c.last2 = 1; c.last2_mix.y[:] = (30, 30, 30, 30)
    c.bsd_on = c.mfl_on = 1; c.ol_on = 2; c.fq_use = 2; c.fq_ch = 22; c.fq_ppkm = 24992; c.diag |= 0x1000
    if name == 'klopf':                                 # dazu die ganze Klopfregelung ab Version 27
        c.knk_kf = c.knk_win = 1; c.knk_zyl[:] = (3, 3, 3, 0, 2, -11); sim.klopf_platzhalter(c); c.kal_on = 2; c.ron_on = 2; c.ron_start = 100
        c.adv2 = c.adv                                  # beide Kennfelder rechnen, der Winkel darf waehrend der Messung nur wenig wandern
        for z in c.adv2.v: z[:] = [min(120, v + 4) for v in z]
        # Version 28: Verfahren der Serie, vorbeugende Ruecknahme immer wieder ausgeloest, Tankerkennung
        c.knk_gp = c.gst_on = 1; c.knk_dyn_n.y[:] = [10] * 8; c.knk_dyn_l.y[:] = [1] * 4; c.gst_gas.y[:] = c.gst_druck.y[:] = [1] * 4
        c.gst_zw.v[:] = [(sim.u8 * 8)(*[20] * 8)] * 8; c.gst_dly.y[:] = [20] * 4; c.gst_wait.y[:] = [1] * 4; c.ron_tank_l = 3; c.aus_tank_ch = 44
    if name == 'revmatch':                              # dazu ein Gasstoss des Rev-Match waehrend der Messung
        c.tq_up_on = 0; c.sm_on = 2; c.rm_on = 1; c.rm_nmax = 8000; c.rm_t_pruef = 100; c.gear_tol = 8; c.gra_on = 0; c.lean_on = 0; c.tc_on = 0
        c.sw_lc.src = c.sw_pit.src = 0; c.mon_on = 0
    return c

class Elf:
    def __init__(s, path):
        s.sek = {}
        for l in subprocess.check_output(['llvm-readelf', '-S', '-W', path]).decode().splitlines():
            w = l.replace('[ ', '[').split()
            if len(w) > 5 and w[1] in ('.ram', '.flash', '.flash2', '.bss'): s.sek[w[1]] = (int(w[3], 16), int(w[4], 16), int(w[5], 16))
        s.roh = open(path, 'rb').read()
        s.sym = {}; s.funk = []
        for l in subprocess.check_output(['llvm-nm', '-S', path]).decode().splitlines():
            w = l.split()
            if len(w) == 4:
                s.sym[w[3]] = int(w[0], 16)
                if w[2] in 'tT': s.funk.append((int(w[0], 16), int(w[1], 16), w[3]))
        s.funk.sort()
    def inhalt(s, n): a, o, g = s.sek[n]; return a, s.roh[o:o+g]

def _big_eng():
    f = [(n, C.c_uint32 if t is C.c_void_p else cal._conv(t)) for n, t in sim.Eng._fields_]
    return type('BEng', (C.BigEndianStructure,), {'_fields_': f})

def lauf(elf, name, rpm, flash_us=0.15, dauer=1300, profil=False, tps=20, mapk=60, ab=None, diagnose=False):
    ab = ab or (900 if name.startswith(('voll', 'serie', 'klopf', 'revmatch', 'v8', 'v12')) else 700)     # erst Klemme 15, Synchronisation, Phase
    cfg = fall(name); cfg.lam_src = int(os.environ.get('LAM_SRC', cfg.lam_src)); rm = name == 'revmatch'; t = (D*1)(0)
    if rm: cfg.gear_rpm[:] = (0, 0, round(rpm * 13.5 / 100.8), round(rpm * 10 / 100.8), 0, 0)
    st_rm = [0]; r = (D*1)(rpm)
    L.sim_reset(t, r, 1, 0.3, 0.0, 1)      # mit Drehungleichfoermigkeit wie in den anderen Tests
    L.sim_setup(C.byref(cfg)); L.sim_cam(0, 0, 0)
    T.apply(cfg, tps, mapk, 80, 30)
    T.set_an(cfg, cfg.ch_hfm, 560); T.set_an(cfg, 54, 305); T.set_an(cfg, 57, 305); T.set_an(cfg, cfg.ch_knk, 100)
    if name.startswith(('voll', 'serie', 'klopf', 'revmatch', 'v8', 'v12')):
        T.set_an(cfg, 49, 200); T.set_an(cfg, 47, T.adc_for(cfg.clt_ntc, 90)); T.set_an(cfg, 46, 500); T.set_an(cfg, 45, 0)
        p = 0 if rm else 25; T.set_an(cfg, cfg.ch_pps1, 150 + 750*p/100); T.set_an(cfg, cfg.ch_pps2, 75 + 375*p/100)
        L.sim_cam_add(10, 100.0, 180.0); L.sim_vvt(10, 0xF8, 40.0, -1.0, 0.36, 60.0)
        L.sim_cam_add(12, 300.0, 180.0); L.sim_vvt(12, 0x70, 25.0, 1.0, 0.36, 60.0)
    if name in ('serie', 'klopf', 'revmatch', 'v8', 'v12'):                   # Lichtmaschine, Lenkradtasten, Wegimpulse und Oelstandsgeber senden
        C.c_int.in_dll(L, 'sim_gen_da').value = 1; C.c_int.in_dll(L, 'sim_mfl').value = 0xFF
        D.in_dll(L, 'sim_vss_hz').value = 700.0; D.in_dll(L, 'sim_oel_low').value = 300.0; D.in_dll(L, 'sim_oel_high').value = 200.0
    uc = Uc(UC_ARCH_PPC, UC_MODE_PPC32 | UC_MODE_BIG_ENDIAN)
    uc.mem_map(0xFFF00000, 0x100000); uc.mem_map(0x3F9000, 0x7000); uc.mem_write(0x3F9000, b'\xA5'*0x7000)
    for s in ('.ram', '.flash', '.flash2'): uc.mem_write(*elf.inhalt(s))
    uc.mem_write(0xFFF80000, b'\xFF' * 0x40000)          # leerer Kennfeldspeicher
    kal = cal.to_bytes(cfg); kal_an = elf.sym['calibration']; uc.mem_write(kal_an, kal)
    ref = elf.sym.get('cal_flash')
    if ref: uc.mem_write(ref, kal)
    uc.mem_write(elf.sym['__ram_src'], bytes(uc.mem_read(elf.sek['.ram'][0], elf.sek['.ram'][2])))
    st = dict(luecke=0.0, letzte=0.0, wo=0, bloecke={}, lag=0.0)
    now = L.sim_time
    # QSPI mit Dauer: je Byte/Wort Takte + 32*DTL/40MHz Pause danach + Vorlauf
    q = {}; qs = dict(fertig=0.0); mu = dict(k=0)
    def mu_antwort():
        tx = [q.get(0x180 + 2*(13+i), 0) & 0xFF for i in range(8)]; rx = [0]*7
        if tx[0] == 0x7E: rx[1] = 0x7E
        else:
            rx[1] = tx[1]
            if tx[1] in (0x12, 0x3B, 0xCF): rx[4] = 1
            elif tx[1] == 0xAD: mu['k'] += 1; rx[2] = ((mu['k']//2*5) % 60) << 2; rx[3] = 0x3E if (mu['k']//8) % 2 else 0
        x = 0
        for v in rx: x ^= v
        for i, v in enumerate(rx + [x]): q[0x140 + 2*(13+i)] = v
    def q_wr(u, o, s, v, d):
        if 8 <= o < 0x10: L.sim_wr(0x305000 + o, v); return
        q[o] = v
        if o != 0x1A or not v & 0x8000: return
        c0 = q[0x18]; a, b = q[0x1C] & 31, (q[0x1C] >> 8) & 31; bits = 16 if (c0 >> 10) & 15 == 0 else (c0 >> 10) & 15
        us = 0
        for i in range(a, b+1):
            k = q.get(0x1C0 + i, 0)
            us += (bits if k & 0x40 or not k & 0x40 and bits == 8 else 8) * 2*(c0 & 0xFF)/40 + (32*((v & 0xFF) or 256)/40 if k & 0x20 else 0.4) + 0.5
        qs['fertig'] = now() + us*QSPI
        if c0 == 0xA314: mu_antwort()
        elif c0 == 0x8106:
            t = q[0x182]; h = t >> 8
            neu = cfg.lam_src == 4                       # CJ125: andere Kennung, zweites INIT-Register
            q[0x142] = 0x2800 | ((0x63 if neu else 0x19) if h == 0x48 else 0xFF if h == 0x78 else 0x89 if h in (0x56, 0x6C) else 0x10 if neu and h in (0x5A, 0x7E) else 0)
            CJ[h] = CJ.get(h, 0) + 1
        elif c0 == 0x800B:
            for i in range(a, b+1): q[0x140 + 2*i] = 0 if q.get(0x180 + 2*a, 0) == 5 else 0xFF
    def q_rd(u, o, s, d):
        if 8 <= o < 0x10: return L.sim_rd(0x305000 + o)
        L.sim_step(0.15)
        return (0x80 if now() >= qs['fertig'] else 0) if o == 0x1F else q.get(o, 0)
    uc.mmio_map(0x305000, 0x1000, q_rd, None, q_wr, None)
    uc.mmio_map(0x2FC000, 0x1000, lambda *a: 0, None, lambda *a: None, None)
    for b in (0x304000, 0x306000, 0x307000):
        uc.mmio_map(b, 0x1000, lambda u, o, s, d: L.sim_rd(d + o), b, lambda u, o, s, v, d: L.sim_wr(d + o, v), b)
    ende = dauer*1000.0; step = L.sim_step; bl = st['bloecke']; fa = flash_us/4; ra = RAM_US/4
    # Diagnose: fortlaufend Messwerte lesen, 64 Byte lesen, gueltig schreiben, ungueltig schreiben, speichern
    kd = st['kl'] = dict(buf=b'', offen=False, k=0, zahl={})
    ve = cal.field('ve')[0] + 48; roh = bytes(uc.mem_read(kal_an + ve, 64)); dw = cal.field('dwell_min_us')[0]; dalt = bytes(uc.mem_read(kal_an + dw, 2))
    def rahmen(d):
        m = bytes([0xB8, 0x12, 0xF1, len(d)]) + d; x = 0
        for v in m: x ^= v
        return m + bytes([x])
    anfragen = [bytes([0x21, 0xF0]), bytes([0x23, 0, ve >> 8, ve & 255, 64]), bytes([0x3D, 0, ve >> 8, ve & 255, 64]) + roh,
                bytes([0x3D, 0, dw >> 8, dw & 255, 2, 0xFF, 0xFF]), bytes([0x31, 1])]
    def kline():
        a = (C.c_uint8*4096)(); n = L.sim_sci_recv(a); kd['buf'] += bytes(a[:n]); b = kd['buf']; i = b.find(b'\xB8\xF1\x12')
        if kd['offen'] and i >= 0 and len(b) >= i+4 and len(b) >= i+b[i+3]+5:
            z = b[i+4]; kd['zahl'][z] = kd['zahl'].get(z, 0) + 1; kd['offen'] = False; kd['frei'] = now() + 1000
        if not kd['offen'] and now() > kd.get('frei', ab*1000):
            m = rahmen(anfragen[kd['k'] % len(anfragen)]); kd['k'] += 1; kd['buf'] = b''; kd['offen'] = True
            L.sim_sci_send((C.c_uint8*len(m))(*m), len(m))
    def zahn(u, a, size, d):                            # der Kern darf den ungueltigen Wert nie sehen
        if bytes(uc.mem_read(kal_an + dw, 2)) != dalt: kd['ungeprueft'] = kd.get('ungeprueft', 0) + 1
    if diagnose: x = elf.sym['ec_tooth']; uc.hook_add(UC_HOOK_CODE, zahn, begin=x, end=x)
    def block(u, a, size, d):
        if diagnose: kline()
        c = size * (fa if a >= 0xFFF00000 else ra)
        if profil: bl[a] = bl.get(a, 0) + c; spur.append(a)
        step(c)
        if now() >= ende: u.emu_stop()
    uc.hook_add(UC_HOOK_BLOCK, block)
    # Flashtreiber: Ablauf prueft test_flash.py, hier zaehlt die Zeit (12 us je Halbwort, 10 us Umschalten; angenommen)
    def fl(u, a, size, d):
        o, p, n = (u.reg_read(UC_PPC_REG_3 + i) for i in range(3))
        for i in range(n):
            w = int.from_bytes(u.mem_read(p + 2*i, 2), 'big') & int.from_bytes(u.mem_read(0xFFF80000 + o + 2*i, 2), 'big')
            u.mem_write(0xFFF80000 + o + 2*i, w.to_bytes(2, 'big'))
        step(10.0 + 12.0*n); st['worte'] = st.get('worte', 0) + n
        u.reg_write(UC_PPC_REG_3, 0); u.reg_write(UC_PPC_REG_PC, u.reg_read(UC_PPC_REG_LR))
    x = elf.sym['fl_schreiben']; uc.hook_add(UC_HOOK_CODE, fl, begin=x, end=x)
    ev = elf.sym['events']; wege = st['wege'] = {}; vor = [0, 0]; spur = []; lang = st['lang'] = {}
    def abfrage(u, a, size, d):
        t = now()
        if t > ab*1000 and t - st['letzte'] > st['luecke']: st['luecke'] = t - st['letzte']; st['wo'] = u.reg_read(UC_PPC_REG_LR)
        st['letzte'] = t; lr = u.reg_read(UC_PPC_REG_LR)
        if t > ab*1000: x = (vor[0], lr); g = t - vor[1]; wege[x] = max(wege.get(x, 0), g)
        if profil and t > ab*1000 and g > 90:
            w = {}
            for b in spur: w[ort(elf, b)] = w.get(ort(elf, b), 0) + 1
            k = ' '.join(sorted(w, key=lambda n: -w[n])[:6]); lang[k] = max(lang.get(k, 0), g)
        spur.clear()
        vor[:] = lr, t
    uc.hook_add(UC_HOOK_CODE, abfrage, begin=ev, end=ev)
    if 'fw_flanke' in elf.sym: x = elf.sym['fw_flanke']; uc.hook_add(UC_HOOK_CODE, abfrage, begin=x, end=x)
    ms = [0, 0]
    def takt(u, a, size, d):
        if now() > ab*1000:
            ms[0] += 1
            if rm and not st_rm[0]:                     # Kupplung und beide Bremskontakte
                st_rm[0] = 1; L.sim_mios_set(0x100, L.sim_mios(0x100) | 0x800); L.sim_mios_set(0x7E, 0x8000); L.sim_mios_set(0x66, 0x8000)
    e1 = elf.sym['ec_1ms']; uc.hook_add(UC_HOOK_CODE, takt, begin=e1, end=e1)
    try: uc.emu_start(elf.sym['_start'], 0)   # kopiert .ram nochmal (unschaedlich, gleicher Inhalt) und nullt .bss
    except UcError as x: raise RuntimeError('%s bei %08x' % (x, uc.reg_read(UC_PPC_REG_PC)))
    B = _big_eng(); e = B.from_buffer_copy(bytes(uc.mem_read(elf.sym['fw'], C.sizeof(B))))
    n = C.c_int.in_dll(L, 'nev').value; evs = (T.Ev*n).in_dll(L, 'ev'); per = 720 if e.seq else 360
    gut = falsch = 0
    for x in evs:
        if x.mod != 1 or x.level or x.us < ab*1000 or x.ch >= cfg.ncyl: continue
        f = (cfg.cyl_tdc[x.ch]/10 - x.angle - e.adv/10 + per/2) % per - per/2
        if abs(f) <= 2: gut += 1
        else: falsch += 1
    soll = rpm/60000*(dauer - ab)*cfg.ncyl*360/per
    st.update(blip=e.blip, anteil=min(100.0, 100*gut/soll), falsch=falsch, verluste=e.sync_losses, seq=e.seq, rpm=e.rpm,
              takte=100*ms[0]/(dauer - ab), bsd=C.c_int.in_dll(L, 'sim_gen_n').value, antworten=kd['zahl'], zeichen=C.c_int.in_dll(L, 'sim_sci_overruns').value, ungeprueft=kd.get('ungeprueft', 0), adv=e.adv, pw=e.pw_us, can=C.c_int.in_dll(L, 'sim_can_ntx').value)
    return st

def ort(elf, a):
    for s, g, n in elf.funk:
        if s <= a < s + g: return n
    return hex(a)

def pruefen(a):                                         # ein Fall fuer --pruefen
    path, name, rpm, us, dia = a
    s = lauf(Elf(path), name, rpm, us, 2100 if dia else 1300, diagnose=dia)
    n = s['antworten']
    gut = s['anteil'] >= 99.5 and not s['verluste'] and not s['falsch'] and not s['ungeprueft']
    if name in ('serie', 'klopf', 'v8', 'v12'): gut = gut and s['bsd'] >= 3; text = '%d BSD-Telegramme angekommen, ' % s['bsd']
    elif name == 'revmatch': gut = gut and s['blip'] > 0; text = 'Gasstoss laeuft (Klappe %d %%), ' % s['blip']
    else: text = ''
    if dia: gut = gut and all(n.get(k, 0) for k in (0x61, 0x63, 0x7D, 0x7F, 0x71)) and s['takte'] > (45 if name == 'klopf' else 50)      # alles zugleich ein: gemessen 49,9 %
    text += '%.1f %% Funken, %d Sync-Verluste, laengste Luecke %.0f us, %.0f %% der 1-ms-Takte' % (s['anteil'], s['verluste'], s['luecke'], s['takte'])
    if dia: text += '; Antworten ' + ' '.join('%02X:%d' % x for x in sorted(n.items()))
    return gut, '%s %d/min%s' % (name, rpm, ', Diagnose schreibt und speichert' if dia else ''), text

def zeile(a):
    path, name, rpm, us = a
    s = lauf(Elf(path), name, rpm, us)
    return (name, us, rpm, s['anteil'], s['falsch'], s['verluste'], s['luecke'], s['takte'], ort(Elf(path), s['wo']))

if __name__ == '__main__':
    a = sys.argv[1:]; elfp = os.path.join(HERE, 'standalone.elf')
    if '--elf' in a: i = a.index('--elf'); elfp = os.path.abspath(a[i+1]); del a[i:i+2]
    from multiprocessing import Pool
    if '--pruefen' in a:
        jobs = [(elfp, f, r, 0.15, 0) for f in ('grund', 'doku', 'voll', 'serie', 'voll4', 'v8', 'v12') for r in (3000, 7000)] + [(elfp, f, 7000, 0.15, 1) for f in ('doku', 'voll', 'serie')] + [(elfp, f, r, 0.15, 0) for f, r in (('revmatch', 3000), ('revmatch', 5900), ('klopf', 3000), ('klopf', 7000))]
        jobs.append((elfp, 'klopf', 7000, 0.15, 1))
        if '--kurz' in a: jobs = jobs[14:17] + jobs[-1:]
        ok = True
        with Pool(os.cpu_count()) as p:
            for g, n, x in p.imap(pruefen, jobs, 1): ok &= g; print('%-4s %-48s %s' % ('ok' if g else 'FEHL', n, x), flush=True)
        print('GESAMT:', 'ok' if ok else 'FEHLER'); sys.exit(not ok)
    if '--tabelle' in a:
        jobs = [(elfp, f, r, u) for f in ('grund', 'doku', 'voll', 'serie', 'voll4', 'v8', 'v12') for u in (0.15, 0.25) for r in (6000, 7000, 8000)]
        print('Fall   Flash us  1/min  Funken%% falsch Sync-Verl. laengste Luecke us  1-ms-Takte%%   nach'.replace('%%', ' %'))
        with Pool(os.cpu_count()) as p:
            for z in p.imap(zeile, jobs, 1): print('%-6s %7.2f %6d %8.1f %6d %8d %14.0f %15.1f    %s' % z, flush=True)
        sys.exit()
    prof = '--profil' in a; a = [x for x in a if x != '--profil']
    dia = '--diagnose' in a; a = [x for x in a if x != '--diagnose']
    elf = Elf(elfp); s = lauf(elf, a[0], int(a[1]), *(float(x) for x in a[2:4]), profil=prof, diagnose=dia)
    s.pop('kl'); lang = s.pop('lang')
    bl = s.pop('bloecke'); s['wo'] = ort(elf, s['wo']); wege = s.pop('wege'); print(s)
    if prof:
        print('laengste Abschnitte ohne Flankenabfrage (Aufrufstelle vorher, nachher, us):')
        for (x, y), g in sorted(wege.items(), key=lambda z: -z[1])[:12]: print('  %s+%x -> %s+%x  %.0f' % (ort(elf, x), x & 0xFFFF, ort(elf, y), y & 0xFFFF, g))
        print('laengste Abschnitte nach beteiligten Funktionen (us):')
        for k, g in sorted(lang.items(), key=lambda z: -z[1])[:25]: print('  %4.0f  %s' % (g, k))
        f = {}
        for ad, c in bl.items(): f[ort(elf, ad)] = f.get(ort(elf, ad), 0) + c
        g = sum(f.values())
        for n, c in sorted(f.items(), key=lambda x: -x[1])[:32]: print('%-16s %5.1f %%' % (n, 100*c/g))
