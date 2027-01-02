#!/usr/bin/env python3
"""Build-Absicherung: prueft das gebaute Abbild, die RAM-/Flash-Reserve, die Version und die
Grundeinstellung gegen genau die Grenzen des Steuergeraets. Rueckgabe 0 = alles gut, sonst Anzahl Fehler.

Aufruf im Ordner firmware/:  PYTHONPATH=. python3 werkzeug/pruefe_build.py
"""
import ctypes, os, re, sys, base64, subprocess, hashlib

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HIER)
sys.path.insert(0, HIER)
import sim, cal

ELF = 'flash/standalone.elf'
BIN = 'flash/standalone.bin'
HTML = '../MS45.2_Abbild_bauen.html'

RAM_CAP = 0x6000        # 0x3F9800..0x3FF800
TEIL1_CAP = 0xDC00      # .ram + .flash muessen bis 0xFFF80000 passen
TEIL2_CAP = 0x3FE00     # .flash2 ab 0xFFFC0000 bis 0xFFFFFE00
RAM_MIN = 512           # harte Untergrenze freier RAM
RAM_WARN = 1500         # darunter nur ein Hinweis

fehler, warn = [], []
def P(ok, txt):
    print(('  ok   ' if ok else '  FEHL ') + txt)
    if not ok: fehler.append(txt)
def H(txt): print('  Hinweis: ' + txt); warn.append(txt)

def groessen():
    out = subprocess.check_output(['llvm-size', '-A', ELF], text=True)
    g = {}
    for ln in out.splitlines():
        m = re.match(r'^(\.\w+)\s+(\d+)', ln)
        if m: g[m.group(1)] = int(m.group(2))
    return g

print('== Abbild und Reserven ==')
g = groessen()
ram = g.get('.ram', 0) + g.get('.bss', 0)
frei = RAM_CAP - ram
P(ram <= RAM_CAP, 'RAM passt: %d von %d Byte belegt, %d frei' % (ram, RAM_CAP, frei))
if frei < RAM_MIN: P(False, 'RAM-Reserve zu klein: %d Byte (Minimum %d)' % (frei, RAM_MIN))
elif frei < RAM_WARN: H('RAM-Reserve knapp: %d Byte, bei hoher Drehzahl im Auge behalten' % frei)
teil1 = g.get('.ram', 0) + g.get('.flash', 0)
P(teil1 <= TEIL1_CAP, 'Teil 1 (RAM+Flash) %d von %d Byte, %d frei' % (teil1, TEIL1_CAP, TEIL1_CAP - teil1))
P(g.get('.flash2', 0) <= TEIL2_CAP, 'Teil 2 (Flash) %d von %d Byte, %d frei' % (g.get('.flash2', 0), TEIL2_CAP, TEIL2_CAP - g.get('.flash2', 0)))

print('== Firmware in der HTML-Seite ==')
if os.path.exists(HTML) and os.path.exists(BIN):
    s = open(HTML, encoding='utf-8').read()
    m = re.search(r'const TEIL_B64="([^"]*)";', s)
    if m:
        eingebettet = base64.b64decode(m.group(1))
        roh = open(BIN, 'rb').read()
        P(eingebettet == roh, 'Eingebettete Firmware deckt sich mit standalone.bin (%d Byte)' % len(roh))
    else: P(False, 'TEIL_B64 in der HTML-Seite nicht gefunden')
else: H('HTML-Seite oder standalone.bin fehlt, Einbettung nicht geprueft')

print('== Versionen ==')
klv = int(re.search(r'#define KL_VERSION (\d+)', open('hw/kline.h').read()).group(1))
P(True, 'KL_VERSION (Firmware) = %d' % klv)
# Der Flasher nimmt nur genau diese BIN an: Laenge, Pruefsumme und Ausgabestand muessen mitgezogen werden.
cs = open('../flasher/src/Program.cs', encoding='utf-8-sig').read()
cst = lambda n: re.search(n + r'\s*=\s*"?([0-9a-f]+)"?;', cs).group(1)
roh = open(BIN, 'rb').read(); sha = hashlib.sha256(roh).hexdigest()
P(int(cst('TeilLaenge')) == len(roh) and cst('TeilSha256') == sha, 'Flasher passt zur BIN (%d Byte, %s...)' % (len(roh), sha[:8]))
stand = re.search(r'#define KL_STAND (\d+)u', open('hw/kline.h').read()).group(1)
P(cst('TeilStand') == stand, 'Ausgabestand in Flasher und Firmware gleich (%s)' % stand)

print('== Grundeinstellung ==')
L = ctypes.CDLL('./hw/libfw.so')
L.kl_plausibel.restype = ctypes.c_int; L.kl_plausibel.argtypes = [ctypes.c_void_p]
L.kl_erste_verletzung.restype = ctypes.c_int
L.kl_erste_verletzung.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_int32)] * 3
namen = {}; off = 0
for n, t in sim.Cfg._fields_: namen[off] = n; off += ctypes.sizeof(t)
def feld(o):
    best = None
    for k in sorted(namen):
        if k <= o: best = (namen[k], o - k)
    return '%s +%d' % best if best else '?'
groesse = ctypes.sizeof(sim.Cfg)
for e, r in (('Vorgabe 36-1, 4 Zylinder', sim.config()), ('Vorgabe 60-2', sim.config(60, 2))):
    b = cal.to_bytes(r)
    P(len(b) == groesse, '%s: Groesse %d Byte = sizeof(cfg_t)' % (e, len(b)))
    cfg = cal.from_bytes(b); raw = bytes(cfg); buf = ctypes.create_string_buffer(raw, len(raw))
    if L.kl_plausibel(buf): P(True, '%s: haelt alle Grenzen des Steuergeraets ein' % e)
    else:
        w = ctypes.c_int32(); lo = ctypes.c_int32(); hi = ctypes.c_int32()
        o = L.kl_erste_verletzung(buf, w, lo, hi)
        P(False, '%s: wuerde abgelehnt, %s = %d (erlaubt %d..%d)' % (e, feld(o) if o >= 0 else 'Sonderregel', w.value, lo.value, hi.value))

print('\n== GESAMT: %s ==' % ('ok' if not fehler else '%d FEHLER' % len(fehler)))
sys.exit(len(fehler))
