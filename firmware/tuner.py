"""Tuning-Oberfläche im Browser mit Autotune (Seite: ui.html, Ordnung der Felder: params.py).

    python tuner.py COM3              (braucht pyserial)
    python tuner.py COM3 --port 8765
    python tuner.py --demo            (ohne Steuergerät, gegen das eigene Modell; braucht einen
                                        C-Compiler zum einmaligen Bauen, siehe demo_sim.py)

Danach http://127.0.0.1:8765 im Browser oeffnen. Der Server hoert nur auf diesem Rechner.
"""
import argparse, atexit, ctypes as C, glob, json, os, re, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _fenster_warten():
    try:
        import msvcrt
        msvcrt.getwch()
    except ImportError:
        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass


# Die Startdateien oeffnen ein eigenes Fenster und beenden sich sofort (sonst fragt Windows nach Strg+C "Batchvorgang
# abbrechen?" in der Systemsprache). Deshalb haelt das Programm sein Fenster selbst offen, auch nach einem Fehler beim Start.
if __name__ == '__main__' and '--fenster' in sys.argv:
    atexit.register(_fenster_warten)
if '--demo' in sys.argv:
    import demo_sim                 # baut libengine.so/libfw.so bei Bedarf, vor "import cal" noetig
import cal, sim, candef, tune, params, grenzen, hfm_kennlinien, sprache
from sprache import _

MAPS = {'ve': 'Füllung VE (%)', 'lam_map': 'Lambda-Sollwert', 'adv': 'Zündwinkel (Grad v. OT)', 'adv2': 'Zündwinkel Kennfeld 2',
        'vvt_map_in': 'VANOS Einlass', 'vvt_map_ex': 'VANOS Auslass', 'hfm_corr': 'HFM-Korrektur (%)', 'hfm_fb': 'HFM-Ersatzkennfeld',
        've_ruhe': 'Füllung in Ruhelage der Nockenwellen (%)',
        've2': 'Füllung der zweiten Lastquelle (%)', 'tev_kf': 'Tankentlüftung (%)', 'mf_pedal': 'Pedal -> Wunschmoment (%)',
        'mf_dk': 'Moment -> Drosselklappe (%)', 'bt_kf': 'Abgastemperaturmodell (Grad / 4)',
        'knk_thr_kf': 'Klopfschwelle (2 %)', 'gst_zw': 'Rücknahme beim Gasstoß (0,1°)', 'crank_kf': 'Einspritzzeit beim Anlassen', 'wue_kf': 'Warmlaufanreicherung (%)'}
FIELDS = dict(cal.Cfg._fields_)
CURVES = [n for n, t in cal.Cfg._fields_ if hasattr(t, '_fields_') and [f for f, _ in t._fields_] == ['x', 'y']]
SCALARS = [n for n, t in cal.Cfg._fields_ if issubclass(t, C._SimpleCData)]
SPEICHER = ['Werksstand', 'aus dem Speicher geladen', 'speichert ...', 'gespeichert', 'zu viel geändert', 'fremde Daten im Speicher',
            'Speicherfehler', 'Gespeichertes passt nicht zum Abbild', 'Speicher voll, Speichern mit stehendem Motor']


class Zugriff:
    """Kalibrierfelder lesen und schreiben, passend zur Byte-Reihenfolge der Gegenseite."""
    def __init__(self, ecu):
        self.ecu = ecu
        self.order = 'big' if getattr(ecu, 'big', True) else 'little'

    def _nums(self, off, typ, n):
        k = C.sizeof(typ); d = self.ecu.read(off, k * n); s = typ(-1).value < 0
        return [int.from_bytes(d[i * k:(i + 1) * k], self.order, signed=s) for i in range(n)]

    def _write(self, off, typ, v):
        k = C.sizeof(typ); s = typ(-1).value < 0
        lo, hi = (-(1 << 8 * k - 1), (1 << 8 * k - 1) - 1) if s else (0, (1 << 8 * k) - 1)
        if not lo <= v <= hi:
            raise ValueError(_('Wert %d passt nicht (%d..%d)') % (v, lo, hi))
        self.ecu.write(off, int(v).to_bytes(k, self.order, signed=s))

    def _part(self, name, sub):
        off, t = cal.field(name + '.' + sub)
        return off, t._type_, t._length_

    def map(self, name):
        r = {}
        for key, sub in (('rpm', 'rpm'), ('load', 'load')):
            off, t, n = self._part(name, sub); r[key] = self._nums(off, t, n)
        off, row, n = self._part(name, 'v')
        flat = self._nums(off, row._type_, n * row._length_)
        r['v'] = [flat[i * row._length_:(i + 1) * row._length_] for i in range(n)]
        return r

    def set_cell(self, name, l, r, v):
        off, row, n = self._part(name, 'v')
        if not (0 <= l < n and 0 <= r < row._length_):
            raise ValueError('Zelle ausserhalb')
        self._write(off + (l * row._length_ + r) * C.sizeof(row._type_), row._type_, v)

    def curve(self, name):
        r = {}
        for sub in ('x', 'y'):
            off, t, n = self._part(name, sub); r[sub] = self._nums(off, t, n)
        return r

    def set_point(self, name, sub, i, v):
        off, t, n = self._part(name, sub)
        if not 0 <= i < n:
            raise ValueError('Punkt ausserhalb')
        self._write(off + i * C.sizeof(t), t, v)

    def scalar(self, name):
        off, t = cal.field(name); return self._nums(off, t, 1)[0]

    def set_scalar(self, name, v):
        off, t = cal.field(name); self._write(off, t, v)


def lage(pfad):
    """['ve', 'v', 3, 4] -> (Offset, Zahlentyp) in der Kalibrierung; alles ausserhalb wird abgelehnt."""
    off, typ = 0, cal.Cfg
    for teil in pfad:
        if isinstance(teil, str) and hasattr(typ, '_fields_'):
            felder = dict(typ._fields_)
            if teil not in felder:
                raise ValueError(_('unbekanntes Feld ') + teil)
            off += getattr(typ, teil).offset
            typ = felder[teil]
        elif type(teil) is int and hasattr(typ, '_length_') and 0 <= teil < typ._length_:
            typ = typ._type_
            off += teil * C.sizeof(typ)
        else:
            raise ValueError(_('Pfad passt nicht: %r') % (pfad,))
    if not issubclass(typ, C._SimpleCData):
        raise ValueError(_('kein Einzelwert: %r') % (pfad,))
    return off, typ


def dekodiere(typ, d, order):
    """Speicherbild -> Zahlen, Listen, Woerterbuecher."""
    if hasattr(typ, '_fields_'):
        return {n: dekodiere(t, d[getattr(typ, n).offset:], order) for n, t in typ._fields_}
    if hasattr(typ, '_length_'):
        k = C.sizeof(typ._type_)
        return [dekodiere(typ._type_, d[i * k:], order) for i in range(typ._length_)]
    return int.from_bytes(d[:C.sizeof(typ)], order, signed=typ(-1).value < 0)


def kodiere(typ, w, order, wo='Datei'):
    """Umkehrung von dekodiere. Alles muss da sein und passen, sonst ist es keine vollständige Konfiguration."""
    if hasattr(typ, '_fields_'):
        if not isinstance(w, dict) or set(w) != {n for n, _ in typ._fields_}:
            raise ValueError(_('%s: Felder fehlen oder sind unbekannt (Datei einer anderen Version?)') % wo)
        d = bytearray(C.sizeof(typ))
        for n, t in typ._fields_:
            o = getattr(typ, n).offset; d[o:o + C.sizeof(t)] = kodiere(t, w[n], order, n)
        return bytes(d)
    if hasattr(typ, '_length_'):
        if not isinstance(w, list) or len(w) != typ._length_:
            raise ValueError(_('%s: falsche Anzahl Werte') % wo)
        return b''.join(kodiere(typ._type_, x, order, wo) for x in w)
    if type(w) is not int:
        raise ValueError(_('%s: keine ganze Zahl') % wo)
    try:
        return w.to_bytes(C.sizeof(typ), order, signed=typ(-1).value < 0)
    except OverflowError:
        raise ValueError(_('%s: Wert %d passt nicht') % (wo, w))


def interp(x, y, v):
    if v <= x[0]:
        return y[0]
    for i in range(1, len(x)):
        if v <= x[i]:
            return y[i - 1] + (y[i] - y[i - 1]) * (v - x[i - 1]) / ((x[i] - x[i - 1]) or 1)
    return y[-1]


def weights(axis, v):
    """Die zwei Stuetzstellen um v mit ihrem Anteil."""
    if v <= axis[0]:
        return ((0, 1.0),)
    for i in range(1, len(axis)):
        if v <= axis[i]:
            a = (v - axis[i - 1]) / ((axis[i] - axis[i - 1]) or 1)
            return ((i - 1, 1 - a), (i, a))
    return ((len(axis) - 1, 1.0),)


LAENGEN = {6928: 20, 6968: 21, 7164: 22, 7184: 23, 7188: 24, 7212: 25, 7216: 26, 7384: 27, 7692: 29, 7700: 30, 7788: 31, cal.SIZE: 33}          # .bin-Dateien haben keine Versionsangabe, nur ihre Laenge
# Seit Version 26 kommen Felder nur am Ende dazu. Aeltere Dateien passen deshalb: {Dateiversion: (Laenge, erstes fehlendes Feld)}.
# Die neuen Felder bekommen Werte, mit denen sich nichts aendert (ergaenze).
VORGAENGER = {25: (7212, 'tq_up_nm'), 26: (7216, 'knk_kf'), 27: (7384, 'knk_gp'), 28: (7692, 'gear_rpm78'), 29: (7692, 'gear_rpm78'), 30: (7700, 'tq_adv_on'), 31: (7788, 'tq_up_lim')}


GLEICH = (32,)             # Versionen mit genau denselben Feldern wie heute


def ergaenze(b, erstes):
    """Speicherbild (big-endian) einer aelteren Version ab dem Feld erstes mit neutralen Werten auffuellen."""
    o = getattr(cal.Cfg, erstes).offset
    c = sim.Cfg.from_buffer_copy(kodiere(cal.Cfg, dekodiere(cal.Cfg, b[:o] + bytes(cal.SIZE - o), 'big'), 'little'))
    if erstes in ('tq_up_nm', 'knk_kf', 'knk_gp'):
        (sim.serie_vorgabe if erstes == 'knk_gp' else sim.klopf_vorgabe)(c)
    if erstes not in ('tq_adv_on', 'tq_up_lim'):
        sim.gang_vorgabe(c)
        c.rm_gaenge = {31: 127, 30: 126}.get(c.rm_gaenge, c.rm_gaenge)     # 'alle' gilt jetzt bis 8 -> 7
    if erstes != 'tq_up_lim':
        sim.tq_vorgabe(c)
    sim.zg_vorgabe(c)
    return kodiere(cal.Cfg, dekodiere(cal.Cfg, bytes(c), 'little'), 'big')
MOTOR = {2171: 'M54B22', 2494: 'M54B25', 2979: 'M54B30'}


def basis():
    return getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.abspath(__file__))


def mitgeliefert():
    """Motorkonfigurationen im Ordner Konfigurationen neben dem Tuner: {Dateiname: Pfad}"""
    orte = [basis(), os.path.dirname(os.path.abspath(sys.argv[0]))]
    r = {}
    for o in orte + [os.path.dirname(x) for x in orte]:
        for f in sorted(glob.glob(os.path.join(o, 'Konfigurationen', '*', '*_Serie.bin'))):
            r.setdefault(os.path.basename(f), f)
    return r


ordner = sprache.ordner          # selbst gespeicherte Motoren, siehe sprache.py


def zahl(p, v):
    x = v * p['f'] + p['off']
    return ('%.3f' % x).rstrip('0').rstrip('.').replace('.', ',' if sprache.aktuell == 'de' else '.') + (' ' + _(p['unit']) if p['unit'] else '')


def blaetter(w):
    if isinstance(w, dict):
        for x in w.values(): yield from blaetter(x)
    elif isinstance(w, list):
        for x in w: yield from blaetter(x)
    else:
        yield w


def verstoesse(werte, schema):
    """Welche Werte lehnt das Steuergeraet ab? Klartext je Feld. Sonderregeln prueft es selbst noch einmal."""
    r = []
    for p in schema:
        w = werte[p['name']]
        if isinstance(w, dict):
            for a in ('rpm', 'load'):
                if a in w and any(y < x for x, y in zip(w[a], w[a][1:])) and (p['name'][:7] != 'vvt_map' or any(werte['vvt_out']) or werte['vvt_ch'][0]):
                    r.append(_('%s: die Achswerte müssen ansteigen') % _(p['label']))
            w = w.get('y', w.get('v'))
        if 'lim' not in p or w is None:
            continue
        lo, hi = p['lim']; falsch = [x for x in blaetter(w) if not lo <= x <= hi]
        if falsch:
            r.append(_('%s: %s, erlaubt %s bis %s') % (_(p['label']), zahl(p, falsch[0]), zahl(p, lo), zahl(p, hi)))
    return r + sonderregeln(werte)


def sonderregeln(w):
    """Regeln, die mehrere Felder verbinden: dieselben wie plausible() in hw/kline.c (geprueft in hw/test_ui.py)."""
    r = []

    def wenn(falsch, text):
        if falsch:
            r.append(_(text))
    wenn(w['dwell_min_us'] > w['dwell_max_us'], 'Ladezeit der Zündspule: Minimum ist größer als Maximum')
    wenn(w['idle_min'] > w['idle_max'], 'Leerlaufsteller: Stellgrenze unten ist größer als oben')
    wenn(w['vvt_min'] > w['vvt_max'], 'VANOS: Tastgrad min ist größer als max')
    wenn(w['lam_ri_ready'] < w['lam_ri_target'], 'Lambda: Ri betriebsbereit ist kleiner als der Ri Sollwert')
    wenn(w['knk_start'] + w['knk_len'] > 900, 'Klopffenster endet später als 90° nach OT')
    wenn(w['knk_kf'] and min(x for z in w['knk_thr_kf']['v'] for x in z) < 55, 'Klopfschwelle: im Kennfeld sind mindestens 110 % nötig')
    wenn(w['knk_win'] and not all(100 <= y <= 700 for y in w['knk_win_l']['y']), 'Klopffenster: Länge über der Drehzahl muss 10° bis 70° sein')
    wenn(w['knk_gp'] and not (w['knk_gp_n'] and w['knk_gp_dyn']), 'Grundpegel wie Serie: das Tempo darf nicht 0 sein')
    wenn(w['hfm_raw_min'] >= w['hfm_raw_max'], 'HFM: Fehlergrenze unten ist nicht kleiner als oben')
    wenn(w['boost_out'] and (not w['boost_cut_kpa'] or w['boost_cut_kpa'] + 5 > w['map_kpa1023']), 'Ladedruck: Abschaltung fehlt oder liegt über dem Messbereich des MAP-Sensors')
    wenn(w['map2_rev'] and not 1000 <= w['map2_rev'] <= 10000, 'Kennfeld 2: Drehzahlgrenze muss 0 oder 1000 bis 10000 sein')
    if w['inj_flow']:
        wenn(not 50 <= w['inj_flow'] <= 3000, 'Düsendurchfluss: erlaubt 50 bis 3000 cm³/min')
        wenn(not 500 <= w['stoich'] <= 1800, 'Stöchiometrisches Verhältnis: erlaubt 5 bis 18')
        wenn(not 500 <= w['fuel_dens'] <= 1000, 'Kraftstoffdichte: erlaubt 500 bis 1000 g/l')
        wenn(not 50 <= w['disp_ccm'] <= 8000, 'Hubraum: erlaubt 50 bis 8000 cm³')
    wenn(w['tq_up_on'] and (w['tq_up_rpm_min'] < 900 or w['tq_up_rpm_max'] > 9000), 'Zwischengas: erlaubt 900 bis 9000 1/min')
    wenn(any(f['bus'] > 1 or f['dir'] > 2 or f['dlc'] > 8 or (f['dir'] == 1 and 0 < f['ms'] < 5) for f in w['canf']), 'CAN-Botschaften: Bus, Richtung, Länge oder Abstand unzulässig')
    wenn(any(s['frame'] >= len(w['canf']) or s['fmt'] > max(candef.FORMATE.values()) or s['pos'] > (63 if s['fmt'] == candef.FORMATE['bit'] else 7) for s in w['cans']), 'CAN-Signale: Botschaft, Format oder Position unzulässig')
    wenn(w['sl_last'] and not w['sl_rpm'], 'Sekundärluft: Drehzahlgrenze fehlt')
    wenn(w['sm_on'] and w['load_mode'] != 2, 'Das Saugrohrmodell geht nur mit HFM als Lastquelle')
    schalter = [w[n] for n in ('sw_lc', 'sw_pit', 'sw_fs', 'sw_map', 'sw_tc', 'sw_als', 'sw_aux', 'sw_ron')] + w['sw_neu']
    wenn(any(s['src'] > 9 or s['inv'] > 1 or s['arg'] > 15 for s in schalter), 'Schalter: unzulässige Zuordnung')
    wenn(any(g['out'] >= len(params.AUS) or g['duty'] > 100 or not -300 <= g['adv'] <= 100 or not -30 <= g['fuel'] <= 50 or max(g['dy']) > 100
             or g['dx'] != sorted(g['dx']) for g in w['gpo']), 'Frei programmierbare Ausgänge: unzulässiger Wert')
    return r


# Getriebevorlagen aus candef.py fuer die Auswahl: (Name, was sie kann). Fehlt eine hier, erscheint sie mit ihrem Schluessel.
GETRIEBE = {
    '6hp-bn2000': ('ZF 6HP an BN2000 (z. B. 6HP19, 6HP26)', 'Momentenrücknahme und Zwischengas. Braucht beide CAN-Busse: Getriebe auf dem gewählten, Fahrzeug auf dem anderen.'),
    'dsg-dq250-pq35': ('VW DSG DQ250 (PQ35, PQ46)', 'Momentenrücknahme und Zwischengas auf eine Zieldrehzahl. Es fehlen noch Botschaften von Bremse, Lenkung, Kombi, Airbag und Gateway sowie die Wegfahrsperre, das Getriebe kann deshalb in den Notlauf gehen. Nicht für DQ500 und MQB.'),
    '6hp-can11h': ('ZF 6HP am alten E46-CAN (CAN11H)', 'Nur Momentenrücknahme. Zwischengas kann das Getriebe über diese Botschaft nicht anfordern.'),
    'gs860': ('ZF 5HP, Steuerung GS8.60', 'Nur Momentenrücknahme. Zwischengas kann das Getriebe über diese Botschaft nicht anfordern.'),
    'gs860-smg': ('ZF 5HP, Steuerung meldet sich als SMG', 'Momentenrücknahme und Zwischengas.'),
    'gs20': ('GM 5L40E, Steuerung GS20', 'Nur Momentenrücknahme. Zwischengas kann das Getriebe über diese Botschaft nicht anfordern.'),
    'ssg': ('BMW SMG im E46, nicht M3', 'Momentenrücknahme und Zwischengas.'),
    'dkg': ('BMW DKG (Doppelkupplung)', 'Nur Anzeige. Wie das Getriebe Moment anfordert, ist noch nicht belegt.'),
    '8hp': ('ZF 8HP, F-Serie', 'Unerprobt. Momentenanforderung beim Schalten (0x0B0) und Gang aus den Drehzahlen (0x1AF). Dem Getriebe fehlen noch weitere Botschaften, damit fährt es noch nicht.'),
}


def getriebe_liste():
    return [{'k': k, 'name': GETRIEBE.get(k, (k, ''))[0], 'text': GETRIEBE.get(k, (k, ''))[1]} for k in sorted(candef.GETRIEBE, key=lambda k: (list(GETRIEBE) + [k]).index(k))]


# Anzeige "CAN-Belegung": welches Bit traegt was. Die Formeln folgen hw/can.c (put, take, send, receive).
CAN_NAMEN = dict(const='Konstante', rpm='Drehzahl', map='Saugrohrdruck', tps='Drosselklappe', clt='Wassertemperatur', iat='Ansauglufttemperatur', vbat='Bordspannung',
    adv='Zündwinkel', pw='Einspritzzeit', duty='Düsenauslastung', lam1='Lambda 1', lam2='Lambda 2', kgh='Luftmasse', load='Last', boost='Ladedruckventil',
    pedal='Fahrpedal', knock='Klopfrücknahme', flags='Zustandsbits', error='Fehler vorhanden', tq='Motormoment', tqpct='Moment in Prozent', run='Motor läuft',
    brake='Bremse', counter='Botschaftszähler', checksum='Prüfsumme', gate='Freigabe Rücknahme', gateup='Freigabe Zwischengas', vss='Geschwindigkeit',
    wfl='Rad vorn links', wfr='Rad vorn rechts', wrl='Rad hinten links', wrr='Rad hinten rechts', gear='Gang', egt='Abgastemperatur', oilt='Öltemperatur',
    oilp='Öldruck', eth='Ethanolanteil', switch='Schalter', tqred='Momentenrücknahme', aux1='Zusatzwert 1', aux2='Zusatzwert 2', aux3='Zusatzwert 3',
    tqup='Zwischengas-Anforderung', wahl='Wählhebel', wprog='Fahrprogramm', tqk='Kupplungsmoment', tqv='Verlustmoment', klst='Klemmenstatus',
    fahrt='Fahrtrichtung', vkmh='Fahrzeuggeschwindigkeit', wsfl='Rad vorn links', wsfr='Rad vorn rechts', wsrl='Rad hinten links', wsrr='Rad hinten rechts',
    anzg='Ganganzeige', anz='Anzeige', anzp='Programmanzeige', led='Warmlaufanzeige', mil='Motorkontrollleuchte', ac='Klimakompressor', gra='Tempomat',
    kl61='Generator lädt', tqwun='Wunschmoment', tqo='Moment ohne Eingriff', tqi='Indiziertes Moment', tqio='Indiziertes Moment ohne Eingriff',
    tqair='Momentenanforderung Luft', nturb='Turbinendrehzahl', nabtr='Abtriebsdrehzahl', nganz='Angezeigter Gang', nmax='Drehzahlgrenze')
CAN_EINHEIT = dict(candef.EINHEIT, vss='km/h', wsfl='km/h', wsfr='km/h', wsrl='km/h', wsrr='km/h', vkmh='km/h', tqk='Nm', tqv='Nm', tqo='Nm', tqi='Nm',
    tqio='Nm', tqwun='Nm', tqred='Nm', tqup='Nm', tqair='Nm', nturb='1/min', nabtr='1/min', nmax='1/min', pedal='0,1 %')
CAN_MERKER = dict(run=(0, 1), brake=(0, 1), error=(0, 1), mil=(0, 1), ac=(0, 1), kl61=(0, 1), fahrt=(1, 2), klst=(0x05, 0x15))


def _can_bits(fmt, pos):
    """Belegte Bits, Bit = Byte * 8 + Bitnummer."""
    if fmt == 'bit':
        return [pos] if pos < 64 else []
    byte = lambda p, von=0, bis=8: [p * 8 + i for i in range(von, bis)] if p < 8 else []
    if fmt in ('u8', 's8'):
        return byte(pos)
    if fmt.startswith('lo'):
        return byte(pos, 0, int(fmt[2:]))
    if pos > 6:
        return []
    if fmt in ('u12', 'r12'):
        return byte(pos) + byte(pos + 1, 0, 4)
    if fmt in ('u12h', 'r12h'):
        return byte(pos, 4) + byte(pos + 1)
    return byte(pos) + byte(pos + 1)


def _can_werte(chan, fmt, mul, div, ofs, rx, cid):
    """Bedeutung der Rohwerte auf dem Bus, nur wo die Firmware sie so auswertet oder sendet (can.c anzeige, serie.c, fw.c)."""
    if chan == 'gear' and rx and mul == div:
        r = [['%d' % (1 - ofs), '1. Gang'], ['%d' % (2 - ofs), '2. Gang usw.']]
        if -2 - ofs >= 0:
            r.insert(0, ['%d' % (-2 - ofs), 'R'])
        if cid == 0x0BA and ofs == -4:
            r.insert(1, ['3', 'kein Gang (so im Log bei Hebel P)'])
        return r
    if mul != div or ofs and chan not in ('klst', 'fahrt'):
        return []
    if rx and chan == 'wahl' and cid == 0x1D2:
        return [['0xE1', 'P'], ['0xD2', 'R'], ['0xB4', 'N'], ['0x78', 'D']]
    if rx and chan == 'wahl' and cid == 0x3FD:
        return [['0x80–0x9F', 'D']]
    if rx and chan == 'wprog':
        return [['0', 'Normal'], ['1', 'Sport'], ['2', 'Manuell']]
    if rx:
        return []
    if chan == 'anzg':
        return [['0', 'kein Gang'], ['1–6', 'Gang']]
    if chan == 'anz':
        return [['8', 'P'], ['7', 'R'], ['6', 'N'], ['5', 'D'], ['1–4, 9, 10', 'Gang 1 bis 6 im manuellen Modus']]
    if chan == 'anzp':
        return [['0x00', 'Normal'], ['0x20', 'Manuell'], ['0x40', 'Sport']]
    return []


def _can_signal(s, rx, cid):
    chan = {v: k for k, v in candef.GROESSEN.items()}.get(s['chan'], str(s['chan']))
    fmt = {v: k for k, v in candef.FORMATE.items()}.get(s['fmt'], 'u8')
    mul, div, ofs, pos = s['mul'], s['div'] or 1, s['ofs'], s['pos']
    bits, art, regel = _can_bits(fmt, pos), 'wert', []
    werte = _can_werte(chan, fmt, mul, div, s['ofs'], rx, cid)
    maske = lambda werte: [pos * 8 + i for i in range(8) if any(w >> i & 1 for w in werte) and pos < 8]
    if chan == 'const':
        art = 'fest'
        regel = [LS('fester Wert {0}', '0x%02X' % (ofs & 0xFFFF))]
        if s['div'] > 1:
            regel = [LS('wechselt reihum, hier {0} von {1}: {2}', str(mul + 1), str(s['div']), '0x%02X' % (ofs & 0xFF))]
    elif chan == 'checksum':
        art = 'pruef'
        if mul == 5:
            bits = bits[4:]
    elif chan == 'counter':
        art = 'pruef'
        if rx:
            bits = maske([mul])
        else:
            bits = maske([n * (mul if mul > 0 else 1) for n in range((ofs or 255) + 1)])
            regel = [LS('zählt 0 bis {0}', str(ofs or 255))]
    elif chan in ('gate', 'gateup'):
        art = 'frei'
        bits = maske([mul])
        regel = [LS('gültig, wenn (Byte & {0}) ungleich {1}' if fmt == 's8' else 'gültig, wenn (Byte & {0}) gleich {1}', '0x%02X' % (mul & 0xFF), '0x%02X' % (ofs & 0xFF))]
    else:
        if chan.startswith('tq'):
            art = 'moment'
        if rx:
            if fmt != 'bit':
                f = 'Rohwert' + ('' if mul == div else ' × %d' % mul if div == 1 else ' × %d / %d' % (mul, div)) + ('' if not ofs else ' %s %d' % ('+' if ofs > 0 else '−', abs(ofs)))
                regel = [LS('Wert = {0}', LS(f.replace('Rohwert', '{0}', 1), 'Rohwert'))]
        else:
            if fmt == 'u8' and chan in CAN_MERKER:
                roh = [int((w + ofs) * mul / div) for w in CAN_MERKER[chan]]
                if chan != 'klst':
                    bits = maske(roh)
                texte = dict(klst=('Klemme R + 15', 'beim Start (+ Klemme 50)'), fahrt=('vorwärts', 'rückwärts')).get(chan)
                if texte:
                    werte = [['0x%02X' % (r & 0xFF), x] for r, x in zip(roh, texte)]
                else:
                    regel = [LS('sendet {0} oder {1}', '0x%02X' % (roh[0] & 0xFF), '0x%02X' % (roh[1] & 0xFF))]
            else:
                f = '{0}' if not ofs else '({0} %s %d)' % ('+' if ofs > 0 else '−', abs(ofs))
                f += '' if mul == div else ' × %d' % mul if div == 1 else ' × %d / %d' % (mul, div)
                regel = [LS('Rohwert = {0}', LS(f, 'Wert'))]
        if chan in CAN_EINHEIT:
            regel.append(LS('Wert in {0}', CAN_EINHEIT[chan]))
    return {'name': CAN_NAMEN.get(chan, ''), 'chan': chan, 'art': art, 'bits': bits, 'regel': regel, 'werte': werte}


def LS(*a):
    """Text mit Luecken, den die Oberflaeche uebersetzt (wie LS in ui.html)."""
    return '\u0001' + json.dumps(a)


# 0x43F der Automatik (EGS1): was laut ms4x.net noch in der Botschaft steht und die DME nicht liest. Nicht am Fahrzeug geprueft.
# (Byte, erstes Bit, Anzahl Bits, Name, Werte)
EGS1_DOKU = (
    (0, 3, 1, 'Schaltvorgang läuft', []), (0, 4, 1, 'Abgasrelevanter Fehler', []), (0, 5, 1, 'Getriebeschutz', []),
    (0, 6, 2, 'Wandlerkupplung', [['0', 'offen'], ['1', 'geregelt'], ['2', 'geschlossen']]),
    (1, 0, 4, 'Wählhebelanzeige', [['8', 'P'], ['7', 'R'], ['6', 'N'], ['5', 'D'], ['1–4, 9, 10', 'Gang 1 bis 6 im manuellen Modus']]),
    (1, 4, 4, 'Status Kontrollleuchte', []),
    (2, 0, 2, 'SMG-Wählhebel', []),
    (2, 5, 3, 'Fahrprogramm', [['0', 'Economy'], ['1', 'Manuell'], ['2', 'Sport'], ['4', 'Automatik']]),
    (4, 0, 8, 'Abtriebsdrehzahl', []),
    (5, 0, 2, 'Störungsanzeige', []), (5, 2, 1, 'Steuergerätetyp (EGS oder SMG)', []), (5, 3, 1, 'Schalter Getriebeöl-Thermostat', []),
    (5, 4, 1, 'Getriebeöl zu heiß', []),
    (5, 6, 10, 'Triebstrang-Verstärkung', []),
    (7, 0, 8, 'Wandler-Momentaufnahme', []),
)


def can_belegung(w):
    aus = []
    for i, f in enumerate(w['canf']):
        if not f['dir']:
            continue
        rx = f['dir'] == 2
        sig = []
        for s in (_can_signal(s, rx, f['id_ext'] << 16 | f['id']) for s in w['cans'] if s['frame'] == i and s['chan']):
            alt = next((x for x in sig if (x['chan'], x['regel']) == (s['chan'], s['regel']) and len(s['bits']) == 1 and all(b >> 3 == s['bits'][0] >> 3 for b in x['bits'])), None)
            if alt:                                          # mehrere einzelne Bits derselben Groesse: eine Zeile
                alt['bits'] = sorted(set(alt['bits'] + s['bits']))
            else:
                sig.append(s)
        if rx and f['id'] == 0x43F and not f['id_ext'] and any(s['chan'] == 'tqred' and s['bits'] == list(range(24, 32)) for s in sig):
            for s in sig:
                if s['chan'] == 'gear' and s['bits'] == [0, 1, 2]:
                    s['werte'] = [['0', 'N'], ['1–6', '1. bis 6. Gang'], ['7', 'R']]
                if s['chan'] == 'tqred':
                    s['werte'] = [['0xFF', 'keine Rücknahme'], ['0x00', 'volle Rücknahme']]
            belegt = {b for s in sig for b in s['bits']}
            for byte, von, n, name, werte in EGS1_DOKU:
                bits = list(range(byte * 8 + von, byte * 8 + von + n))
                if not belegt & set(bits) and bits[-1] < min(f['dlc'], 8) * 8:
                    sig.append({'name': name, 'chan': '', 'art': 'doku', 'bits': bits, 'regel': [], 'werte': werte})
        aus.append({'id': '%03X' % (f['id_ext'] << 16 | f['id']), 'rx': rx, 'bus': f['bus'], 'ms': f['ms'], 'dlc': min(f['dlc'], 8),
                    'ff': bool(f['flags'] & 2) and not rx, 'signale': [s for s in sig if s['bits']]})
    return aus


class AutoTune:
    """Sammelt je VE-Zelle das Verhaeltnis gemessen/Soll und zieht die Zelle schrittweise nach."""
    def __init__(self, ve, target, min_clt=70, gain=0.5, need=12.0, step=4, total=25, stable_s=1.0):
        self.ve, self.target = ve, target                   # ve = Zugriff.map('ve'), target = Zugriff.map('lam_map'), Rohwert * 5 = Lambda*1000
        self.min_clt, self.gain, self.need, self.step, self.total, self.stable_s = min_clt, gain, need, step, total, stable_s
        self.start = [row[:] for row in ve['v']]
        self.acc = {}
        self.hist = []
        self.changes = 0
        self.why = 'wartet'

    def _reason(self, v):
        if not v['sync']:
            return 'keine Synchronisation'
        if v['rpm'] < 600:
            return 'Drehzahl zu niedrig'
        if v['clt_c'] < self.min_clt:
            return 'Motor noch kalt'
        if v['flags'] & (4 | 8 | 16 | 32) or v['lim'] or v['modus'] & 2 or v['fault']:
            return 'Begrenzer, Schub, Anti-Lag oder Fehler'
        if abs(v['wandfilm_pct']) > 3:
            return 'Lastwechsel (Wandfilm)'
        if not self._lambda(v):
            return 'keine gueltige Lambda'
        return None

    @staticmethod
    def _lambda(v):
        werte = [(v['lambda%d_pm' % i] * (1000 + v['lam%d_corr_pm' % i]) / 1000.0) for i in (1, 2)
                 if 650 <= v['lambda%d_pm' % i] <= 1500 and not v['lam%d_fault' % i]]
        return sum(werte) / len(werte) if werte else 0     # inklusive der Regler-Korrektur

    def feed(self, v, now):
        """Ein Satz Live-Werte. Rueckgabe: Liste (Lastindex, Drehzahlindex, neuer Wert) zum Schreiben."""
        why = self._reason(v)
        if why:
            self.why, self.hist = why, []
            return []
        self.hist.append((now, v['rpm'], v['load'], v['tps_pct']))
        while len(self.hist) > 1 and self.hist[1][0] <= now - self.stable_s:
            self.hist.pop(0)
        rpm, load, tps = [h[1] for h in self.hist], [h[2] for h in self.hist], [h[3] for h in self.hist]
        if now - self.hist[0][0] < self.stable_s or max(rpm) - min(rpm) > 200 or max(load) - min(load) > 6 or max(tps) - min(tps) > 4:
            self.why = 'wartet auf ruhigen Betrieb'
            return []
        self.why = 'misst'
        t = self.target
        soll = 5 * sum(wl * wr * t['v'][l][r] for l, wl in weights(t['load'], v['load']) for r, wr in weights(t['rpm'], v['rpm']))
        faktor = self._lambda(v) / soll
        out = []
        for l, wl in weights(self.ve['load'], v['load']):
            for r, wr in weights(self.ve['rpm'], v['rpm']):
                w = wl * wr
                if w < 0.15:                                # weit entfernte Zellen nicht anfassen
                    continue
                s = self.acc.setdefault((l, r), [0.0, 0.0])
                s[0] += w; s[1] += w * faktor
                if s[0] < self.need:
                    continue
                alt, mittel = self.ve['v'][l][r], s[1] / s[0]
                neu = round(alt * (1 + self.gain * (mittel - 1)))
                neu = max(alt - self.step, min(alt + self.step, neu))
                lo, hi = self.start[l][r] * (100 - self.total) / 100.0, self.start[l][r] * (100 + self.total) / 100.0
                neu = int(max(lo, min(hi, neu, 255)))
                del self.acc[(l, r)]
                if neu != alt:
                    self.ve['v'][l][r] = neu
                    self.changes += 1
                    out.append((l, r, neu))
        if out:
            self.hist = []                                  # Wirkung abwarten
        return out


class App:
    def __init__(self, ecu, info=None, demo=False):
        self.ecu, self.z = ecu, Zugriff(ecu)
        self.info = {'name': info[0] if info else '', 'version': info[1] if info else 0, 'demo': demo, 'enums': params.ENUM_FELD, 'getriebe': getriebe_liste()}
        if self.info['version'] and self.info['version'] != grenzen.VERSION:
            raise RuntimeError(_('Das Steuergerät hat Firmwareversion %d, dieser Tuner gehört zu Version %d. Bitte beide aus demselben Paket benutzen.') % (self.info['version'], grenzen.VERSION))
        self.schema = params.schema()
        self.lock = threading.RLock()
        self.gemeldet = ''
        self.live, self.error, self.at, self.laden, self.lesen = {}, '', None, None, None

    def poll(self):
        """Live-Werte holen und Autotune bedienen (einmal je Takt)."""
        with self.lock:
            try:
                v = self.ecu.live()
                self.live, self.error = v, ''; self.gemeldet = ''
                if self.at:
                    for l, r, neu in self.at.feed(v, time.monotonic()):
                        self.z.set_cell('ve', l, r, neu)
            except Exception as x:                          # Kabel ab o. ae.: weiter versuchen
                self.error = str(x)
                if self.info['demo'] and self.error != self.gemeldet:
                    self.gemeldet = self.error; print(_('Fehler in der Demo: %s: %s') % (type(x).__name__, _(str(x))), flush=True)
                if self.at:
                    self.at.hist = []

    def alles(self):
        """Die ganze Kalibrierung auf einmal."""
        with self.lock:
            self.lesen = st = {'anteil': 0.0, 'text': 'Steuergerät wird gelesen'}
            self.ecu.beim_lesen = lambda n: st.update(anteil=min(1.0, st['anteil'] + n / cal.SIZE))
            try:
                d = self.ecu.read(0, cal.SIZE)
            finally:
                self.ecu.beim_lesen = lambda n: None; self.lesen = None
        return {'values': dekodiere(cal.Cfg, d, self.z.order)}

    def fort(self):
        """Fortschritt der laufenden Arbeit fuer den Ladebalken; nr steigt mit jeder Antwort des Steuergeraets."""
        st = self.laden if self.laden and self.laden['laeuft'] else self.lesen
        return {'anteil': st['anteil'] if st else None, 'text': st['text'] if st else '', 'nr': getattr(self.ecu, 'antworten', 0), 'demo': self.info['demo'], 'fehler': self.error}

    def bin(self, d):
        """Ganze Konfiguration als Datei, Bytereihenfolge wie im Steuergeraet."""
        return {'hex': kodiere(cal.Cfg, d['values'], 'big').hex()}

    def lies(self, d):
        """Datei (hex, values oder mitgeliefert) -> Werte. Alles Unpassende mit Klartext ablehnen."""
        v = self.info['version'] or grenzen.VERSION
        if 'datei' in d:
            pfad = mitgeliefert().get(d['datei'])
            if not pfad:
                raise ValueError(_('Datei %s nicht gefunden') % d['datei'])
            with open(pfad, 'rb') as f:
                d = {'hex': f.read().hex()}
        if 'hex' in d:
            b = bytes.fromhex(d['hex'])
            if len(b) in (0x100000, 0x80000, 0x70000):
                raise ValueError(_('Das ist ein Flash-Dump (%d Byte), keine Motorkonfiguration. Für Dumps ist MS45.2_Abbild_bauen.html da.') % len(b))
            for n, erstes in VORGAENGER.values():
                if len(b) == n:
                    b = ergaenze(b, erstes)
            if len(b) != cal.SIZE:
                alt = LAENGEN.get(len(b))
                raise ValueError((_('Die Datei gehört zu Version %d (%d Byte), das Steuergerät hat Version %d (%d Byte).') % (alt, len(b), v, cal.SIZE) if alt else
                                  _('Falsche Länge: die Datei hat %d Byte, Version %d braucht %d Byte. Sie ist beschädigt oder keine Motorkonfiguration.') % (len(b), v, cal.SIZE)))
            return dekodiere(cal.Cfg, b, 'big')
        if d.get('format', 'ms45x-tune') != 'ms45x-tune' or not isinstance(d.get('values'), dict):
            raise ValueError('Keine MS45X-Konfiguration')
        if d.get('version') in VORGAENGER:
            leer, erstes = dekodiere(cal.Cfg, bytes(cal.SIZE), 'big'), VORGAENGER[d['version']][1]
            neu = [n for n, _t in cal.Cfg._fields_][[n for n, _t in cal.Cfg._fields_].index(erstes):]
            alt = dict({n: leer[n] for n in neu}, **d['values'])
            if all(n in alt for n in leer):                  # sonst unten: unvollstaendig
                alt = dekodiere(cal.Cfg, ergaenze(kodiere(cal.Cfg, alt, 'big'), erstes), 'big')
            d = dict(d, version=v, values=alt)
        if d.get('version') in GLEICH and v == grenzen.VERSION:
            d = dict(d, version=v)
        if d.get('version') != v:
            raise ValueError(_('Die Datei gehört zu Version %s, das Steuergerät hat Version %s.') % (d.get('version'), v))
        fehlt = [n for n, _ in cal.Cfg._fields_ if n not in d['values']]
        if fehlt:
            raise ValueError(_('Die Datei ist unvollständig, %d Einstellungen fehlen (z. B. %s).') % (len(fehlt), fehlt[0]))
        kodiere(cal.Cfg, d['values'], 'big')
        return d['values']

    def pruefe(self, d):
        """Datei vor dem Laden ansehen: Motor, Zahl der Abweichungen, Verstoesse gegen die Grenzen. Schreibt nichts."""
        try:
            w = self.lies(d)
        except (ValueError, KeyError, TypeError) as x:
            return {'ok': 0, 'text': str(x), 'alt': int('values' in d and d.get('format') == 'ms45x-tune')}
        ist = self.alles()['values']
        anders = [p['name'] for p in self.schema if w[p['name']] != ist[p['name']]]
        r = verstoesse(w, self.schema)
        return {'ok': int(not r), 'text': _('Das Steuergerät würde diese Datei ablehnen: ') + '; '.join(r[:5]) if r else '', 'motor': MOTOR.get(w['disp_ccm'], ''), 'anders': anders}

    def konfigs(self):
        """Mitgelieferte Konfigurationen mit Inhalt, zugleich Vergleichsstand fuer die Herkunftsanzeige."""
        r = []
        for n in mitgeliefert():
            try:
                w = self.lies({'datei': n}); r.append({'datei': n, 'motor': MOTOR.get(w['disp_ccm'], n), 'values': w})
            except (ValueError, OSError) as x:
                r.append({'datei': n, 'motor': n, 'fehler': str(x)})
        return r

    def eigene(self):
        """Selbst gespeicherte Motoren, zuletzt gespeicherte zuerst."""
        r = []
        dateien = [f for e in ('*.json', '*.bin') for f in glob.glob(os.path.join(glob.escape(ordner()), e))]
        for f in sorted(dateien, key=lambda f: -os.path.getmtime(f))[:50]:
            e = {'datei': os.path.basename(f), 'name': os.path.splitext(os.path.basename(f))[0], 'zeit': int(os.path.getmtime(f))}
            try:
                if os.path.getsize(f) > 2000000:
                    raise ValueError('keine Motorkonfiguration')
                with open(f, 'rb') as h:
                    b = h.read()
                d = {'hex': b.hex()} if f.lower().endswith('.bin') else json.loads(b.decode('utf-8-sig'))
                if not isinstance(d, dict):
                    raise ValueError('keine Motorkonfiguration')
                e.update(values=self.lies(d), demo=bool(d.get('demo')))
            except (ValueError, KeyError, TypeError, OSError) as x:
                e['fehler'] = str(x)
            r.append(e)
        return {'ordner': ordner(), 'motoren': r}

    def merken(self, d):
        """Konfiguration unter einem Namen als Vorlage ablegen. Ueberschreibt nichts, gleiche Namen bekommen eine Nummer."""
        name = re.sub(r'[^\w .,+()-]', '_', str(d.get('name', '')))[:50].strip(' .')
        if not name:
            raise ValueError('Bitte einen Namen eingeben, zum Beispiel VW 2.0 16V ABF')
        if re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?', name):
            name = '_' + name                                  # unter Windows als Dateiname gesperrt
        inhalt = {'format': 'ms45x-tune', 'version': self.info['version'] or grenzen.VERSION, 'name': name, 'values': self.lies(d)}
        if d.get('demo'):
            inhalt['demo'] = True
        os.makedirs(ordner(), exist_ok=True)
        for i in range(1, 1000):
            n = name if i == 1 else '%s (%d)' % (name, i)
            try:
                with open(os.path.join(ordner(), n + '.json'), 'x', encoding='utf-8') as h:
                    json.dump(inhalt, h)
                return {'name': n, 'ordner': ordner()}
            except FileExistsError:
                pass
        raise ValueError('Zu viele Motoren mit diesem Namen')

    def getriebe(self, d):
        """Getriebevorlage in eine ganze Konfiguration rechnen, schreibt nichts. Ersetzt die CAN-Belegung, CAN bleibt ein oder aus wie es ist."""
        if d.get('name') not in candef.GETRIEBE or d.get('bus') not in (0, 1):
            raise ValueError('Getriebevorlage unbekannt')
        alt = self.lies(d)
        c = cal.from_bytes(kodiere(cal.Cfg, alt, 'big'))
        candef.getriebe(c, d['name'], d['bus'])
        neu = dekodiere(cal.Cfg, cal.to_bytes(c), 'big')
        art = {v: k for k, v in candef.GROESSEN.items()}
        bot = [{'id': '%03X' % (f['id_ext'] << 16 | f['id']), 'rx': f['dir'] == 2, 'bus': f['bus'], 'ms': f['ms'],
                'inhalt': sorted({art[x['chan']] for x in neu['cans'] if x['frame'] == i and x['chan']} - {'const', 'checksum', 'counter'})}
               for i, f in enumerate(neu['canf']) if f['dir']]
        return {'werte': {n: neu[n] for n in neu if neu[n] != alt[n]}, 'botschaften': bot, 'busse': sorted({b['bus'] for b in bot}),
                'blip': any('tqup' in b['inhalt'] for b in bot), 'nimmt': any('tqred' in b['inhalt'] for b in bot) and bool(neu['tq_req']), 'leer': not any(f['dir'] for f in alt['canf']),
                'modell': bool(neu['tq_on'] == 2 and neu['sm_on']), 'drehzahl': neu['tq_up_on'] == 2}

    def fehler(self):
        with self.lock:
            f, o = self.ecu.fehler(), self.ecu.obd()
        codes = {n: (c, tune.OBD.get(z, 'Leuchte aus, altert')) for n, z, c in o}
        return [{'text': n, 'anzahl': k, 'rpm': r, 'code': codes.get(n, ('', ''))[0], 'stand': codes.get(n, ('', ''))[1]} for n, k, r in f]

    def klopf(self):
        with self.lock:
            return dict(self.ecu.klopf(), n=tune.KLOPF_N, l=tune.KLOPF_L)

    def konfig(self, d):
        """Ganze Konfiguration (anderer Motor) laden. Prueft die Datei sofort, geladen wird im Hintergrund; Stand in state()."""
        if self.laden and self.laden['laeuft']:
            raise ValueError('Es wird schon geladen')
        werte = self.lies(d)
        r = verstoesse(werte, self.schema)
        if r:
            raise ValueError('; '.join(r[:5]))
        daten = kodiere(cal.Cfg, werte, self.z.order)
        self.laden = st = {'laeuft': True, 'anteil': 0.0, 'text': 'Übertragung läuft'}

        def los():
            halt = getattr(self.ecu.s, 'stehen', lambda an: None)      # Demo: Motor des Modells abstellen
            try:
                with self.lock:
                    self.at = None; halt(True)

                    def gesendet(a):
                        if a + 128 / cal.SIZE < 1:
                            st.update(anteil=0.6 * a)
                        elif a < 1:
                            st.update(anteil=0.6, text='Steuergerät prüft, startet neu, danach wird alles zurückgelesen')
                    self.ecu.beim_lesen = lambda n: st.update(anteil=min(0.99, st['anteil'] + 0.4 * n / cal.SIZE))
                    self.ecu.ersetzen(daten, gesendet)
                    st.update(laeuft=False, text='geladen und Byte für Byte zurückgelesen')
            except Exception as x:
                st.update(laeuft=False, fehler=1, text=str(x))
            finally:
                self.ecu.beim_lesen = lambda n: None
                halt(False)
        threading.Thread(target=los, daemon=True).start()
        return {'ok': 1}

    def schreibe(self, writes):
        """Viele Werte auf einmal: erst alle pruefen, dann in zusammenhaengenden Stuecken schreiben."""
        bytes_ = {}
        for w in writes:
            off, typ = lage(w['p'])
            v, k, s = int(w['v']), C.sizeof(typ), typ(-1).value < 0
            lo, hi = (-(1 << 8 * k - 1), (1 << 8 * k - 1) - 1) if s else (0, (1 << 8 * k) - 1)
            if not lo <= v <= hi:
                raise ValueError(_('Wert %d passt nicht (%d..%d)') % (v, lo, hi))
            p = next((p for p in self.schema if p['name'] == w['p'][0]), None)
            if p and 'lim' in p and (len(w['p']) == 1 or w['p'][1] in ('y', 'v') or type(w['p'][1]) is int) and not p['lim'][0] <= v <= p['lim'][1]:
                raise ValueError(_('%s: %s ist nicht erlaubt (%s bis %s)') % (_(p['label']), zahl(p, v), zahl(p, p['lim'][0]), zahl(p, p['lim'][1])))
            for i, b in enumerate(v.to_bytes(k, self.z.order, signed=s)):
                bytes_[off + i] = b
        with self.lock:
            start, block = None, bytearray()
            anfang = {cal.field(n)[0] for n in ('adv', 'adv2')}     # Achsen der Zuendkennfelder nicht zerteilen
            for off in sorted(bytes_) + [None]:
                if block and (off is None or off != start + len(block) or len(block) >= 72 or off in anfang):
                    self.ecu.write(start, bytes(block)); block = bytearray()
                if off is not None:
                    if not block:
                        start = off
                    block.append(bytes_[off])
            namen = {w['p'][0] for w in writes}
            if self.at and 've' in namen:
                self.at.ve = self.z.map('ve'); self.at.acc.clear()
            if self.at and 'lam_map' in namen:
                self.at.target = self.z.map('lam_map'); self.at.acc.clear()
        return {'ok': 1}

    def state(self):
        v = dict(self.live)
        return {'live': v, 'fehler': self.error, 'laden': self.laden,
                'speicher': SPEICHER[v['speicher']] if v.get('speicher', 0) < len(SPEICHER) else '?',
                'autotune': None if not self.at else {'status': self.at.why, 'aenderungen': self.at.changes}}

    def get(self, what, name):
        with self.lock:
            if what == 'map' and name in MAPS:
                return self.z.map(name)
            if what == 'curve' and name in CURVES:
                return self.z.curve(name)
            if what == 'scalar' and name in SCALARS:
                return {'v': self.z.scalar(name)}
        raise ValueError('unbekannt')

    def post(self, what, d):
        if what == 'sprache':
            sprache.setze(d.get('sprache')); return {'sprache': sprache.aktuell, 'woerter': sprache.woerter()}
        if what == 'konfig':
            return self.konfig(d)
        if what == 'pruefe':
            return self.pruefe(d)
        if what == 'getriebe':
            return self.getriebe(d)
        if what == 'canbelegung':
            return {'botschaften': can_belegung(self.lies(d))}
        if what == 'merken':
            return self.merken(d)
        if what == 'bin':
            return self.bin(d)
        with self.lock:
            if what == 'cell' and d['name'] in MAPS:
                self.z.set_cell(d['name'], int(d['l']), int(d['r']), int(d['v']))
                if self.at and d['name'] == 've':
                    self.at.ve['v'][int(d['l'])][int(d['r'])] = int(d['v']); self.at.acc.clear()
            elif what == 'point' and d['name'] in CURVES and d['sub'] in ('x', 'y'):
                self.z.set_point(d['name'], d['sub'], int(d['i']), int(d['v']))
                if self.at and d['name'] == 'lam_map':
                    self.at.target = self.z.map('lam_map'); self.at.acc.clear()
            elif what == 'scalar' and d['name'] in SCALARS:
                self.z.set_scalar(d['name'], int(d['v']))
            elif what == 'write':
                return self.schreibe(d['writes'])
            elif what == 'autotune':
                if d['ein'] and self.z.scalar('load_mode') == 2:
                    raise ValueError('Autotune arbeitet nur mit MAP oder Alpha-N; mit HFM gleicht das Steuergerät selbst ab')
                self.at = AutoTune(self.z.map('ve'), self.z.map('lam_map')) if d['ein'] else None
            elif what == 'eeprom':
                self.ecu.speichern(erase=bool(d.get('verwerfen')))
            elif what == 'fehler':
                self.ecu.fehler(loeschen=True)
            elif what == 'lernwerte':
                self.ecu.adaption_loeschen()
            elif what == 'oktan':
                self.ecu.oktan_neu()
            elif what == 'programmiermodus':
                self.ecu.programmiermodus()
            else:
                raise ValueError('unbekannt')
        return {'ok': 1}


def seite():
    """ui.html liegt neben diesem Programm (bei tuner.exe im Entpackordner)."""
    with open(os.path.join(basis(), 'ui.html'), 'rb') as f:
        return f.read()


def handler(app, port):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, typ='application/json'):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', typ); self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)

        def _local(self):                                   # fremde Webseiten sollen nichts verstellen koennen
            return self.headers.get('Host') in ('127.0.0.1:%d' % port, 'localhost:%d' % port)

        def do_GET(self):
            if not self._local():
                return self._send(403, {'fehler': 'nur lokal'})
            path, _, q = self.path.partition('?')
            try:
                if path == '/favicon.ico':
                    return self._send(204, b'', 'image/x-icon')
                if path == '/':
                    return self._send(200, seite(), 'text/html; charset=utf-8')
                if path == '/sprache':
                    return self._send(200, {'sprache': sprache.aktuell, 'woerter': sprache.woerter()})
                if path == '/live':
                    return self._send(200, app.state())
                if path == '/schema':
                    return self._send(200, {'params': app.schema, 'info': app.info, 'hfm': hfm_kennlinien.SENSOREN})
                if path == '/all':
                    return self._send(200, app.alles())
                if path == '/konfigs':
                    return self._send(200, app.konfigs())
                if path == '/eigene':
                    return self._send(200, app.eigene())
                if path == '/fort':
                    return self._send(200, app.fort())
                if path == '/fehler':
                    return self._send(200, app.fehler())
                if path == '/klopf':
                    return self._send(200, app.klopf())
                if path == '/meta':
                    return self._send(200, {'maps': MAPS, 'curves': CURVES, 'scalars': SCALARS})
                return self._send(200, app.get(path[1:], q.partition('=')[2]))
            except Exception as x:
                return self._send(400, {'fehler': str(x)})

        def do_POST(self):
            if not self._local() or self.headers.get('X-Tuner') != '1':
                return self._send(403, {'fehler': 'nur lokal'})
            try:
                d = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
                return self._send(200, app.post(self.path[1:], d))
            except Exception as x:
                return self._send(400, {'fehler': str(x)})
    return H


def main():
    sprache.start()
    ap = argparse.ArgumentParser(description=_('Tuning-Oberfläche im Browser'))
    ap.add_argument('com', nargs='?'); ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--demo', action='store_true', help=_('ohne Steuergerät, gegen das eigene Modell'))
    ap.add_argument('--cfg', help=_('nur mit --demo: Abstimmungsdatei (.bin) als Ausgangsstand'))
    ap.add_argument('--fenster', action='store_true', help=_('von den Startdateien benutzt: nach dem COM-Port fragen, am Ende auf eine Taste hinweisen'))
    a = ap.parse_args()
    if a.fenster:
        atexit.register(lambda: print('\n' + _('Beendet. Das Fenster schließt sich mit einer beliebigen Taste.'), flush=True))
        if a.demo:
            print(_('Starte die Tuning-Oberfläche im Demo-Modus (ohne Steuergerät, gegen das eigene Modell) ...'), flush=True)
        elif not a.com:
            print(_('Tuning-Oberfläche für das echte Steuergerät (K-Line-Kabel nötig).'))
            try:
                a.com = input(_('COM-Port eingeben, z. B. COM5 (siehe Geräte-Manager): ')).strip()
            except (EOFError, KeyboardInterrupt):
                a.com = ''
            if not a.com:
                sys.exit(_('Kein COM-Port eingegeben.'))
            if a.com.isdigit():
                a.com = 'COM' + a.com
    if a.demo:
        if not a.cfg:
            a.cfg = mitgeliefert().get('M54B30_Serie.bin')
        ecu = tune.Ecu(demo_sim.SimEcu(cfg=cal.load(a.cfg) if a.cfg else None))
        ecu.big = False                 # das Modell rechnet in der Bytereihenfolge dieses Rechners, nicht wie die echte Hardware
        info = ecu.info()
        print(_('Demo (ohne Steuergerät, gegen das eigene Modell): %s Version %d') % info[:2])
    elif a.com:
        try:
            ecu = tune.Ecu(a.com); info = ecu.info()
        except AssertionError as x:
            sys.exit(_('%s. Tuner und Firmware bitte aus demselben Paket benutzen.') % x)
        except Exception as x:
            sys.exit(_('Keine Verbindung über %s: %s\nZündung an? Kabel und COM-Port richtig?') % (a.com, _(str(x))))
        print(_('Verbunden: %s Version %d') % info[:2])
    else:
        ap.error(_('entweder COM-Port angeben oder --demo'))
    try:
        app = App(ecu, info, a.demo)
    except RuntimeError as x:
        sys.exit(_(str(x)))
    if sys.platform == 'win32':
        ThreadingHTTPServer.allow_reuse_address = False     # Windows liesse sonst zwei Tuner still auf demselben Port laufen
    for port in range(a.port, a.port + 10):
        try:
            srv = ThreadingHTTPServer(('127.0.0.1', port), handler(app, port)); break
        except OSError:
            print(_('Port %d ist belegt, vermutlich läuft noch ein Tuner in einem anderen Fenster.') % port)
    else:
        sys.exit(_('Kein freier Port gefunden. Bitte andere Tuner-Fenster schließen.'))
    a.port = port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d' % a.port
    print(_('Oberfläche: %s  (Ende mit Strg+C)') % url)
    webbrowser.open(url)
    try:
        while True:
            app.poll(); time.sleep(0.05)
    except KeyboardInterrupt:
        srv.shutdown()


if __name__ == '__main__':
    main()
