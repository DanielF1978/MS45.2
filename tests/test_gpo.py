"""Frei programmierbare Ausgaenge und Drehzahlmesser. Nur Modell. Author: DanielF1978"""
import ctypes as C, test_hw as T, sim, gpo, tune, cal
class Modell(tune.Ecu): big = False
class Draht:
    def __init__(self): self.buf = b''
    def reset_input_buffer(self): self._hole(); self.buf = b''
    def write(self, d): a = (C.c_uint8 * len(d))(*d); L.sim_sci_send(a, len(d))
    def _hole(self): a = (C.c_uint8 * 4096)(); n = L.sim_sci_recv(a); self.buf += bytes(a[:n])
    def read(self, n): L.sim_go(5.0); self._hole(); r, self.buf = self.buf[:n], self.buf[n:]; return r
L = T.L; D = C.c_double
ok = True
L.sim_begin.argtypes = [C.c_void_p]; L.sim_go.argtypes = [D]; L.sim_time.restype = D
def check(name, cond, text=''):
    global ok; ok &= bool(cond); print('%-4s %-58s %s' % ('ok' if cond else 'FEHL', name, text))
def start(rpm, *slots, mod=None, warte=500, tps=90, mapk=60, clt=80, iat=20):
    cfg = sim.config(); cfg.ase_ms = 0; cfg.dfco_rpm = 9000
    for i, s in enumerate(slots): gpo.setzen(cfg, i, s.split())
    if mod: mod(cfg)
    pts = [(0, rpm)]; t = (D * 1)(0); r = (D * 1)(rpm); start.keep = (t, r, cfg)
    L.sim_reset(t, r, 1, 0, 0, 1); T.apply(cfg, tps, mapk, clt, iat)
    L.sim_begin(C.byref(cfg)); L.sim_go(warte); return cfg, Modell(Draht())
def ev(mod, ch, ms):
    """Ereignisse eines TPU-Kanals in den naechsten ms."""
    t0 = L.sim_time(); L.sim_go(ms); n = C.c_int.in_dll(L, 'nev').value; a = (T.Ev * n).in_dll(L, 'ev')
    return [(e.us, e.level, e.angle) for e in a if e.us >= t0 and e.mod == mod and e.ch == ch]
def mittel(mod, ch, ms=300):
    a = ev(mod, ch, ms); on = None; dur = []
    for us, lv, _ in a:
        if lv: on = us
        elif on: dur.append((us - on) / 1000)
    return sum(dur) / len(dur) if dur else 0
def funke(ms=200):
    a = [w for _, lv, w in ev(1, 0, ms) if not lv]
    return sum((w % 360) for w in a) / len(a) if a else -1
def aktiv(e): return e.live()['gpo_aktiv']

L.sim_size_engine.restype = L.sim_size_cfg.restype = C.c_uint
check('Python-Nachbildung so gross wie im C-Code', L.sim_size_engine() == C.sizeof(sim.Eng) and L.sim_size_cfg() == C.sizeof(sim.Cfg),
      'Motor %d/%d, Einstellungen %d/%d' % (L.sim_size_engine(), C.sizeof(sim.Eng), L.sim_size_cfg(), C.sizeof(sim.Cfg)))

c, e = start(4500, 'wenn=rpm>4000 und=tps>80')
check('beide Bedingungen erfuellt: ein', aktiv(e) == 1)
c, e = start(4500, 'wenn=rpm>4000 und=tps>80', tps=30)
check('UND: eine fehlt: aus', aktiv(e) == 0)
c, e = start(4500, 'wenn=rpm>4000 oder=tps>80', tps=30)
check('ODER: eine genuegt', aktiv(e) == 1)
c, e = start(4500, 'wenn=rpm<4000')
check('kleiner als', aktiv(e) == 0)
c, e = start(4100, 'wenn=rpm>4000 hys=200')
a = aktiv(e)
gpo.setzen(e, 0, 'wenn=rpm>4200 hys=200'.split()); L.sim_go(100); b = aktiv(e)
gpo.setzen(e, 0, 'wenn=rpm>4400 hys=200'.split()); L.sim_go(100); d = aktiv(e)
check('Hysterese: bleibt 200 unter der Schwelle ein', (a, b, d) == (1, 1, 0), str((a, b, d)))
c, e = start(3000, 'wenn=rpm>2000 ein=1.0', warte=500); a = aktiv(e); L.sim_go(900); b = aktiv(e)
check('Einschaltverzoegerung 1 s', (a, b) == (0, 1), str((a, b)))
c, e = start(3000, 'wenn=rpm>2000 max=1.0', warte=500); a = aktiv(e); L.sim_go(900); b = aktiv(e); L.sim_go(500); d = aktiv(e)
check('Hoechstdauer 1 s, danach gesperrt', (a, b, d) == (1, 0, 0), str((a, b, d)))

# Wirkung auf den Motor
c, e = start(3000, 'wenn=rpm>9000 zuend=-5 menge=20'); w0 = funke(); t0 = mittel(0, 0)
c, e = start(3000, 'wenn=rpm>2000 zuend=-5 menge=20'); w1 = funke(); t1 = mittel(0, 0); lv = e.live()
tot = c.dead_vbat.y[0] / 1000
check('Zuendung 5 Grad spaeter', 4.5 < w1 - w0 < 5.5, '%.1f Grad' % (w1 - w0))
check('Menge +20 %', 1.12 < t1 / t0 < 1.21 and (lv['gpo_adv_05'], lv['gpo_fuel_pct']) == (-10, 20), '%.2f -> %.2f ms' % (t0, t1))
c, e = start(3000, 'wenn=rpm>2000 zuend=-5 menge=20', mod=lambda c: setattr(c, 'rev_limit', 2500))
check('am Begrenzer keine Wirkung', aktiv(e) == 0 and e.live()['gpo_fuel_pct'] == 0)
c, e = start(3000, 'wenn=tps>50 zuend=-5', warte=500)
L.sim_go(100); a = aktiv(e); T.set_an(c, c.ch_tps, 1023); L.sim_go(600); b = aktiv(e)
check('Fuehlerfehler: Bedingung gilt nicht', (a, b) == (1, 0), str((a, b)))
c, e = start(3000, 'wenn=vss>30')
check('nie empfangene CAN-Groesse: aus', aktiv(e) == 0)

# Ausgaenge am Stecker: X4_3 = TPU A Kanal 8
c, e = start(3000, 'wenn=rpm>2000 out=X4_3 pwm=100 duty=30')
a = ev(0, 8, 300); n = len(a) // 2
hoch = [a[i+1][0] - a[i][0] for i in range(len(a) - 1) if a[i][1] == 0]      # low = ein (Endstufe invertiert)
check('PWM 100 Hz, 30 %', 27 <= n <= 31 and hoch and 2.8 < sum(hoch) / len(hoch) / 1000 < 3.2,
      '%d Perioden in 0,3 s, ein %.2f ms' % (n, sum(hoch) / max(1, len(hoch)) / 1000))
c, e = start(3000, 'wenn=rpm>2000 out=X4_3 pwm=100 kurve=iat:0,20,60,80/0,40,60,100', iat=40)
a = ev(0, 8, 300); hoch = [a[i+1][0] - a[i][0] for i in range(len(a) - 1) if a[i][1] == 0]
check('Tastgrad aus Kennlinie (IAT 40 -> 50 %)', hoch and 4.6 < sum(hoch) / len(hoch) / 1000 < 5.4, '%.2f ms' % (sum(hoch) / max(1, len(hoch)) / 1000))
def pumpe(c): c.gpo[0].out = c.fp_out
c, e = start(3000, 'wenn=rpm>2000 zuend=-5', mod=pumpe)
check('Ausgang schon vergeben: auch keine Wirkung', aktiv(e) == 0 and e.live()['cfg_err'] & 0x40)

# Drehzahlmesser auf X3_6 = TPU A Kanal 4 (bei 4 Zylindern frei)
def tacho(c): c.tacho_out = gpo.AUS.index('X3_6'); c.tacho_ppr = 2
for rpm in (900, 3000, 7000):
    c, e = start(rpm, mod=tacho, warte=600); a = [us for us, lv, _ in ev(0, 4, 500) if lv]
    hz = (len(a) - 1) / (a[-1] - a[0]) * 1e6 if len(a) > 2 else 0
    check('Drehzahlmesser %d/min, 2 Impulse je Umdrehung' % rpm, abs(hz - rpm / 30) < rpm / 30 * 0.02, '%.1f Hz (Soll %.1f)' % (hz, rpm / 30))

# ueber die K-Line verstellen
c, e = start(3000)
gpo.setzen(e, 2, 'wenn=clt>70 zuend=-2'.split()); L.sim_go(100)
off, t = cal.field('gpo'); g = sim.Gpo.from_buffer_copy(e.read(off + 2 * C.sizeof(sim.Gpo), C.sizeof(sim.Gpo)))   # PC: kleines Ende
check('setzen ueber K-Line wirkt im Lauf', aktiv(e) == 4 and g.adv == -20 and g.val1 == 70)
try: gpo.setzen(e, 2, 'wenn=clt>70 zuend=-90'.split()); abgelehnt = False
except Exception: abgelehnt = True
check('unzulaessiger Wert wird abgelehnt', abgelehnt)
import io, contextlib
class Attrappe:                                   # liefert, was Ecu.get am Geraet liefert
    def get(self, name): return [{n: getattr(c.gpo[k], n) for n, _ in sim.Gpo._fields_} for k in range(6)]
c = sim.config(); gpo.setzen(c, 1, 'wenn=rpm>4000 und=tps>80 out=X4_3 pwm=100 duty=50 zuend=-3 menge=10'.split())
txt = io.StringIO()
with contextlib.redirect_stdout(txt): gpo.cli(Attrappe(), ['show'])
check('Anzeige der Belegung', txt.getvalue().startswith('1: X4_3   wenn rpm>4000 und tps>80 pwm 100 Hz 50 % | zuend -3.0 menge 10'), txt.getvalue().strip())
print('GESAMT', 'ok' if ok else 'FEHL')
