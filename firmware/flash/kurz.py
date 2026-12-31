#!/usr/bin/env python3
"""Verkleinert den Assemblertext von clang um rund ein Zehntel.
  python3 kurz.py EIN.s AUS.s [flash]     flash = die ganze Datei laeuft aus dem Flash
  python3 kurz.py --ende AUS.s DATEI.s... gemeinsame Funktionsenden, die in den Dateien gebraucht werden
1. Register sichern und zurueckholen in einem Befehl (stmw/lmw), clang nimmt je Register einen eigenen.
   clang legt rN immer an Rahmengroesse - 4 * (32 - N). Nicht gesicherte Register dazwischen haben dort einen freien
   Platz; stmw schreibt sie mit, lmw holt denselben Wert zurueck. Wird ein solcher Platz benutzt, bleibt alles wie es ist.
   Sichern: an der Stelle des ersten Befehls (bis dahin ist keines der Register veraendert).
   Zurueckholen: an der Stelle des letzten (danach schreibt sie niemand mehr, gelesen wurden sie schon vorher).
2. Nur Code im Flash: das Funktionsende (Register, Ruecksprungadresse, Stack) steht je Rahmenform einmal,
   die Funktionen springen dorthin."""
import sys, re
STWU = re.compile(r'\s+stwu 1, -(\d+)\(1\)')
STW = re.compile(r'\s+stw (\d+), (\d+)\(1\)')
LWZ = re.compile(r'\s+lwz (\d+), (\d+)\(1\)')
ABBAU = re.compile(r'\s+addi 1, 1, ')
GRENZE = re.compile(r'[.\w$]+:|\s+b|\s+(sc|rfi)\b|\s+stwu 1|\s+addi 1,')

def leer(s): return re.match(r'\s*($|#|\.)', s)

def ende_teilen(z, a, j, fs, lmw):
    """Zeile j baut den Rahmen ab: holt davor nur noch lmw und r0, danach mtlr und blr -> Sprung zum gemeinsamen Ende"""
    nach = []; i = j + 1
    while i < len(z) and len(nach) < 2:
        if not leer(z[i]): nach.append(i)
        i += 1
    if [z[k].split('#')[0].split() for k in nach] != [['mtlr', '0'], ['blr']]: return 0
    vor = []; i = j - 1; soll = 1 + (lmw is not None)
    while i > a and len(vor) < soll:
        if not leer(z[i]): vor.append(i)
        i -= 1
    arten = set()
    for k in vor:
        m = LWZ.match(z[k])
        if m and int(m.group(1)) == 0 and int(m.group(2)) == fs + 4: arten.add('lr')
        elif lmw is not None and z[k].startswith('\tlmw %d,' % lmw): arten.add('lmw')
    if len(arten) != soll: return 0
    for k in vor + nach: z[k] = ''
    z[j] = '\tb __ende_%d_%d\n' % (fs, 32 if lmw is None else lmw)
    return soll + 2

def funktion(z, a, e, flash):
    """Zeilen a..e-1 einer Funktion; -> gesparte Befehle"""
    kopf = [i for i in range(a, e) if STWU.match(z[i])]
    if len(kopf) != 1: return 0
    fs = int(STWU.match(z[kopf[0]]).group(1))
    platz = lambda r: fs - 4 * (32 - r)
    def treffer(i, muster):
        m = muster.match(z[i])
        return int(m.group(1)) if m and int(m.group(1)) >= 14 and int(m.group(2)) == platz(int(m.group(1))) else None
    sichern = {}
    for i in range(kopf[0] + 1, e):
        if GRENZE.match(z[i]): break
        r = treffer(i, STW)
        if r: sichern[r] = i
    abbau = [j for j in range(a, e) if ABBAU.match(z[j])]
    if not sichern: return sum(ende_teilen(z, a, j, fs, None) for j in abbau) if flash else 0
    if len(sichern) < 2 and not flash: return 0
    r0 = min(sichern)
    frei = {platz(r) for r in range(r0, 32) if r not in sichern}
    for i in range(a, e):
        if any(int(x) in frei for x in re.findall(r'\b(\d+)\(1\)', z[i])): return 0
        m = re.match(r'\s+addi (?!1,)\d+, 1, (\d+)', z[i])               # Adresse eines Feldes auf dem Stack
        if m and int(m.group(1)) >= platz(r0): return 0
    n = len(sichern) - 1
    for r, i in list(sichern.items()): z[i] = '\tstmw %d, %d(1)\n' % (r0, platz(r0)) if i == min(sichern.values()) else ''
    for j in abbau:
        holen = {}; i = j - 1
        while i > a and not GRENZE.match(z[i]):
            r = treffer(i, LWZ)
            if r and r not in holen: holen[r] = i
            i -= 1
        if set(holen) != set(sichern): continue
        for r, i in list(holen.items()): z[i] = '\tlmw %d, %d(1)\n' % (r0, platz(r0)) if i == max(holen.values()) else ''
        n += len(holen) - 1
        if flash: n += ende_teilen(z, a, j, fs, r0)
    return n

def ersetzen(z, flash=False):
    n = 0; a = None; teil = '.text'
    for i, s in enumerate(z):
        m = re.match(r'\s+\.(?:section\s+)?(\.?\w+)', s)
        if re.match(r'\s+\.section\s', s): teil = s.split()[1].split(',')[0]
        elif re.match(r'\s+\.text\b', s): teil = '.text'
        if re.match(r'\s+\.type\s+\S+,@function', s): a = i
        elif s.startswith('.Lfunc_end') and a is not None:
            n += funktion(z, a, i, teil == '.ftext' or (flash and teil == '.text')); a = None
    return n

def enden(dateien):
    formen = set()
    for d in dateien: formen |= {(int(x), int(y)) for x, y in re.findall(r'\bb __ende_(\d+)_(\d+)', open(d).read())}
    t = '\t.section .ftext,"ax",@progbits\n'
    for fs, r in sorted(formen):
        t += '\t.globl __ende_%d_%d\n__ende_%d_%d:\n' % (fs, r, fs, r)
        if r < 32: t += '\tlmw %d, %d(1)\n' % (r, fs - 4 * (32 - r))
        t += '\tlwz 0, %d(1)\n\taddi 1, 1, %d\n\tmtlr 0\n\tblr\n' % (fs + 4, fs)
    return t

if __name__ == '__main__':
    if sys.argv[1] == '--ende': open(sys.argv[2], 'w').write(enden(sys.argv[3:]))
    else:
        z = open(sys.argv[1]).readlines()
        ersetzen(z, 'flash' in sys.argv[3:])
        open(sys.argv[2], 'w').writelines(z)
