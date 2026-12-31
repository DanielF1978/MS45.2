#!/usr/bin/env python3
"""Baut aus dem eigenen Dump (F.bin, 1 MB) und dem gebauten standalone.bin ein flashfertiges Abbild fuer BDM:
ab 0xFFF717B4 (Einsprung + 13 Ausnahme-Einsprungpunkte) steht die eigene Firmware, 0x80000..0xBFFFF ist der leere
Kennfeldspeicher, Bootbereich, Pruefung, Programmiermodus und Kalibrierbereich bleiben aus dem eigenen Dump.
Nur Programmstand 0044570LO02S: Einsprung und Ausnahmetabelle liegen im internen MPC-Flash und gehoeren zu diesem Stand.
Fehlende Endmarken werden ergaenzt (ueber Diagnose gelesene Dumps enthalten sie nicht, ohne sie bleibt das
Steuergeraet im Programmiermodus stehen).
  python3 make_standalone_image.py DUMP_F.bin standalone.bin AUSGABE.bin
  python3 make_standalone_image.py --html standalone.bin MS45.2_Abbild_bauen.html    Firmware in die Seite einsetzen"""
import sys, re, base64

HOOK = 0xFFF717B4 - 0xFFF00000
WRITE_LIMIT = 0xFFF00       # Schreibgrenze des MS45-Flashers (siehe standalone.ld)
STAND, STAND_AN = b'0044570LO02S', 0x6031C
SPEICHER = (0x80000, 0xC0000)
MARKEN = {0x5FF80: 0x48249042, 0x5FFC0: 0x90482442, 0xFFF80: 0x42902448, 0xFFFC0: 0x42244890}

def apply(dump, teil):
    """-> (Abbild, ergaenzte Marken)"""
    if len(dump) != 0x100000: raise SystemExit('Erwartet: ganzer Flash-Dump, 1 MB (F.bin)')
    ist = dump[STAND_AN:STAND_AN + 12]
    if ist.startswith(b'004456'):
        raise SystemExit('Dump einer MS45.0 (%s): Einsprung und Bootbereich liegen dort an anderen Adressen, das Steuergeraet wuerde nicht '
                         'starten. Abbild aus einem MS45.1-Dump %s bauen und zusammen mit dessen internem Flash per BDM schreiben.' % (ist.decode('latin1'), STAND.decode()))
    if ist != STAND:
        raise SystemExit('Falscher Programmstand: %s statt %s. Mit diesem Dump wuerde das Steuergeraet nicht starten.' % (
            ist.decode('latin1') if ist.isalnum() else 'nicht lesbar', STAND.decode()))
    if HOOK + len(teil) > WRITE_LIMIT: raise SystemExit('Abbild reicht ueber die Schreibgrenze des Flashers hinaus')
    a, b = SPEICHER
    if HOOK + len(teil) < b or teil[a - HOOK:b - HOOK].strip(b'\xFF'): raise SystemExit('standalone.bin passt nicht: Kennfeldspeicher nicht leer')
    out = bytearray(dump); neu = []
    out[HOOK:HOOK + len(teil)] = teil
    for o, m in MARKEN.items():
        if out[o:o+4] == b'\xFF' * 4: out[o:o+4] = m.to_bytes(4, 'big'); neu.append(o)
        elif out[o:o+4] != m.to_bytes(4, 'big'): raise SystemExit('Unbekannter Inhalt an der Endmarke 0x%X' % o)
    return bytes(out), neu

if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    if sys.argv[1] == '--html':
        t = open(sys.argv[2], 'rb').read(); s = open(sys.argv[3], encoding='utf-8').read()
        s = re.sub(r'const TEIL_LEN=\d+;', 'const TEIL_LEN=%d;' % len(t), s)
        s = re.sub(r'const TEIL_B64="[^"]*";', lambda m: 'const TEIL_B64="%s";' % base64.b64encode(t).decode(), s)
        open(sys.argv[3], 'w', encoding='utf-8').write(s); print('eingesetzt:', len(t), 'Byte'); sys.exit()
    dump_path, bin_path, out_path = sys.argv[1:]
    teil = open(bin_path, 'rb').read()
    out, neu = apply(open(dump_path, 'rb').read(), teil)
    open(out_path, 'wb').write(out)
    print('geschrieben:', out_path, '(%d Byte ab 0x%X ersetzt, %d Endmarken ergaenzt)' % (len(teil), 0xFFF00000 + HOOK, len(neu)))
