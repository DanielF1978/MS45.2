"""CAN-Belegung: Namen, Vorlage BMW E46 und Befehle fuer tune.py."""
import ctypes as C, cal, sim
# Name -> (Nummer, Einheit des Werts)
GROESSEN = {n: i for i, n in enumerate(('none const rpm map tps clt iat vbat adv pw duty lam1 lam2 kgh load boost pedal knock '
                                        'flags error tq tqpct run brake counter checksum gate gateup').split())}
GROESSEN.update({n: 32 + i for i, n in enumerate('vss wfl wfr wrl wrr gear egt oilt oilp eth switch tqred aux1 aux2 aux3 tqup wahl wprog'.split())})
GROESSEN.update({n: 50 + i for i, n in enumerate('tqk tqv klst fahrt vkmh wsfl wsfr wsrl wsrr anzg anz anzp led mil ac gra kl61 tqwun tqo tqi tqio'.split())})
GROESSEN.update({n: 71 + i for i, n in enumerate('tqair nturb nabtr nganz'.split())})     # nur Empfang
GROESSEN['nmax'] = 75     # nur Senden: wirksame Drehzahlgrenze
EINHEIT = dict(rpm='1/min', map='kPa', tps='%', clt='Grad C', iat='Grad C', vbat='0,1 V', adv='0,1 Grad', pw='0,01 ms', duty='%',
               lam1='0,001', lam2='0,001', kgh='0,1 kg/h', load='% / kPa', boost='0,1 %', pedal='0,1 %', knock='0,1 Grad', tq='Nm', tqpct='%')
FORMATE = {n: i for i, n in enumerate('u8 s8 u16be u16le s16be s16le bit u12 u12h lo4 lo3 lo7 r12 r12h'.split())}
NF, NS = 16, 72
# BMW-Kombi E46 (CAN11H): IDs und Skalierung aus oeffentlichen Forenangaben, NICHT am Fahrzeug geprueft.
# 0x316 Drehzahl = Bytes 2/3 (LE) / 6,4; 0x329 Byte 1: Grad C = 0,75 x - 48; 0x545 Byte 0 Bit 1 = Motorkontrollleuchte.
E46 = (  # (ID, ms, [(Byte/Bit, Format, Groesse, mul, div, ofs)])
    (0x316, 10, [(0, 'u8', 'const', 1, 1, 5), (2, 'u16le', 'rpm', 32, 5, 0)]),
    (0x329, 10, [(1, 'u8', 'clt', 4, 3, 48)]),
    (0x545, 100, [(1, 'bit', 'error', 1, 1, 0)]),
)

def e46(cfg_or_ecu, bus=0, first_frame=0, first_sig=0):
    """Traegt die Vorlage in ein sim.Cfg oder ueber die K-Line in das Steuergeraet ein."""
    f, s = first_frame, first_sig
    for cid, ms, sigs in E46:
        set_frame(cfg_or_ecu, f, 'tx', cid, bus, ms, 8)
        for pos, fmt, name, mul, div, ofs in sigs:
            set_sig(cfg_or_ecu, s, f, pos, fmt, name, mul, div, ofs); s += 1
        f += 1

# Tankinhalt vom Kombi (E46): Botschaft 0x613, Byte 2,
# untere 7 Bit in Litern, 0x7F = ungueltig, Bit 7 wird ausgeblendet. Letzter Botschafts- und Signalplatz, damit Vorlagen davor passen.
TANK = (15, 71)

def tank(ziel, bus=0):
    set_frame(ziel, TANK[0], 'rx', 0x613, bus, 2000, 8)
    set_sig(ziel, TANK[1], TANK[0], 2, 'lo7', 'aux1')
    _wert(ziel, 'aus_tank_ch', GROESSEN['aux1'])

def _tank_bus(ziel):
    """Bus, auf dem tank() eingerichtet ist, sonst None"""
    f = list(ziel.get('canf'))[TANK[0]] if hasattr(ziel, 'write') else ziel.canf[TANK[0]]
    ch = _wert(ziel, 'aus_tank_ch')
    return f.bus if (ch[0] if isinstance(ch, list) else ch) == GROESSEN['aux1'] and f.id == 0x613 and f.dir == 2 else None

def _put(ziel, feld, i, werte):
    if hasattr(ziel, 'write'):                                   # Steuergeraet ueber K-Line
        off, t = cal.field(feld)
        typ = t._type_                                           # big-endian wie im Steuergeraet
        if not getattr(ziel, 'big', True): typ = getattr(sim, typ.__name__[1:])   # Modell im PC
        b = typ(**werte)
        ziel.write(off + i * C.sizeof(t._type_), bytes(b))
    else:
        o = getattr(ziel, feld)[i]
        for k, v in werte.items(): setattr(o, k, v)

def set_frame(ziel, i, art, cid, bus=0, ms=20, dlc=8, ff=False):
    assert 0 <= i < NF
    _put(ziel, 'canf', i, dict(id=cid & 0xFFFF, id_ext=cid >> 16, bus=bus, dir=('off', 'tx', 'rx').index(art), dlc=dlc,
                              flags=(1 if cid > 0x7FF else 0) | (2 if ff else 0), ms=ms))

def set_sig(ziel, i, frame, pos, fmt, name, mul=1, div=1, ofs=0):
    assert 0 <= i < NS and 0 <= frame < NF
    _put(ziel, 'cans', i, dict(frame=frame, pos=pos, fmt=FORMATE[fmt], chan=GROESSEN[name], mul=mul, div=div, ofs=ofs))

def cli(ecu, a):
    kv = {k: int(v, 0) for k, v in (x.split('=') for x in a if '=' in x)}
    a = [x for x in a if '=' not in x]
    if a[0] == 'e46': e46(ecu, int(a[1]) if len(a) > 1 else 0); print('Vorlage E46 gesetzt (nur RAM)')
    elif a[0] == 'tank': tank(ecu, int(a[1]) if len(a) > 1 else 0); print('Tankinhalt vom E46-Kombi eingerichtet (nur RAM)')
    elif a[0] == 'getriebe':
        if len(a) < 2 or a[1] not in GETRIEBE: raise SystemExit('can getriebe ' + '|'.join(GETRIEBE) + ' [bus]')
        getriebe(ecu, a[1], int(a[2]) if len(a) > 2 else 0); print('Getriebevorlage gesetzt (nur RAM)')
    elif a[0] == 'frame': set_frame(ecu, int(a[1]), a[2], int(a[3], 0), **kv); print('Botschaft gesetzt (nur RAM)')
    elif a[0] == 'sig': set_sig(ecu, int(a[1]), int(a[2]), int(a[3]), a[4], a[5], **kv); print('Signal gesetzt (nur RAM)')
    elif a[0] == 'show':
        namen = {v: k for k, v in GROESSEN.items()}; fmts = list(FORMATE)
        frames, sigs = ecu.get('canf'), ecu.get('cans')
        print('Bus ein:', ecu.get('can_on'), 'Takt:', [(1000, 500, 250, 125)[r] for r in ecu.get('can_rate')])
        for i, f in enumerate(frames):
            if not f['dir']: continue
            print('%2d %s Bus %d ID 0x%X %d ms dlc %d' % (i, ('', 'TX', 'RX')[f['dir']], f['bus'], f['id_ext'] << 16 | f['id'], f['ms'], f['dlc']))
            for j, s in enumerate(sigs):
                if s['frame'] == i and s['chan']:
                    print('     Signal %2d: Byte %d %-6s %-8s mul %d div %d ofs %d' % (j, s['pos'], fmts[s['fmt']], namen[s['chan']], s['mul'], s['div'], s['ofs']))
    else: raise SystemExit('can show | e46 | getriebe | frame | sig')

# ---- Getriebe-Vorlagen -------------------------------------------------------------------------
# Nichts davon an einem Getriebesteuergeraet geprueft.
# Signale: (Byte, Format, Groesse, mul, div, ofs)
def _c(pos, wert, fmt='u8'): return (pos, fmt, 'const', 1, 1, wert)
def _xs(art, ident=0): return (0, 'u8', 'checksum', art, 1, ident)
def _alive(): return (1, 'u8', 'counter', 1, 1, 14)
def _zaehl(pos, maske, ungueltig=0): return (pos, 'u8', 'counter', maske, 1, ungueltig)     # Empfang: muss sich aendern
def _mux(pos, *werte): return tuple((pos, 'u8', 'const', i, len(werte), w) for i, w in enumerate(werte))

def _can11h(tq_max):
    return ((0x316, 'tx', 10, 8, (_c(0, 5), (1, 'u8', 'tqpct', 255, 100, 0), (2, 'u16le', 'rpm', 32, 5, 0),
                                  (4, 'u8', 'tqpct', 255, 100, 0), _c(5, 20), (7, 'u8', 'tqpct', 255, 100, 0))),
            (0x329, 'tx', 10, 8, (_c(0, 0x11), (1, 'u8', 'clt', 4, 3, 48), _c(2, 0xC5), (3, 'u8', 'run', 16, 1, 0),
                                  (5, 'u8', 'pedal', 255, 1000, 0), (6, 'u8', 'brake', 1, 1, 0))),
            (0x545, 'tx', 10, 8, ((1, 'bit', 'error', 1, 1, 0), (4, 'u8', 'clt', 1, 1, 48))),
            (0x43F, 'rx', 100, 8, ((0, 'lo3', 'gear', 1, 1, 0), (3, 'u8', 'tqred', tq_max, 256, 0),
                                   (3, 's8', 'gate', 255, 1, 255))))

def _bn_motor(tq_max):
    return ((0x0A8, 'tx', 10, 8, (_xs(2), _alive(), (1, 'u12h', 'tqk', 2, 1, 0), (3, 'u12h', 'tqo', 2, 1, 0),
                                  _c(5, 0x0F), _c(6, 0x0F), (61, 'bit', 'brake', 1, 1, 0), (62, 'bit', 'brake', 1, 1, 0))),
            (0x0A9, 'tx', 10, 8, (_xs(2), _alive(), _c(1, 0x10), (2, 'u12', 'tqv', 2, 1, 0), _c(3, 2 * tq_max, 'u12h'),
                                  (5, 'u12', 'tqv', 2, 1, 0), (6, 'u12h', 'tqo', 2, 1, 0))),
            (0x0AA, 'tx', 10, 8, (_xs(2), _alive(), (1, 'u12h', 'tqo', 2, 1, 0), (3, 'u8', 'pedal', 255, 1000, 0),
                                  (4, 'u16le', 'rpm', 4, 1, 0), _c(6, 0x80), (50, 'bit', 'pedal', 1, 20, 0), (52, 'bit', 'pedal', 1, 20, 0))),
            (0x1D0, 'tx', 100, 8, ((0, 'u8', 'clt', 1, 1, 48), (1, 'u8', 'clt', 1, 1, 48), (2, 'u8', 'counter', 1, 1, 14),
                                   (2, 'u8', 'run', 32, 1, 0), _c(3, 0xC5), _c(7, 170))))

def _bn6hp(tq_max):
    """6HP an BN2000: Motor- und Momentenbotschaften, dazu was das Getriebe sonst von CAS und DSC erwartet."""
    return _bn_motor(tq_max) + (
            (0x0B5, 'rx', 100, 8, (_xs(2), _zaehl(1, 0x0F, 15), (1, 'u12h', 'tqred', 1, 2, 0), (4, 'u8', 'gate', 0x30, 1, 0x20),
                                   (1, 'u12h', 'tqup', 1, 2, 0), (3, 'u12', 'tqup', 1, 2, 0), (4, 'u8', 'gateup', 0x30, 1, 0x10))),
            (0x0BA, 'rx', 100, 8, ((0, 'lo4', 'gear', 1, 1, -4),)),
            (0x130, 'tx', 100, 5, ((0, 'u8', 'klst', 1, 1, 0x40), (4, 'u8', 'counter', 1, 1, 14), (4, 'u8', 'checksum', 5, 1, 0))),
            (0x1A0, 'tx', 20, 8, ((0, 'u12', 'vkmh', 10, 1, 0), (1, 'u8', 'fahrt', 16, 1, 0),
                                  (6, 'u8', 'counter', 16, 1, 14), (7, 'u8', 'checksum', 2, 1, 0))),
            (0x0CE, 'tx', 20, 8, ((0, 'u16le', 'wsfl', 16, 1, 0), (2, 'u16le', 'wsfr', 16, 1, 0),
                                  (4, 'u16le', 'wsrl', 16, 1, 0), (6, 'u16le', 'wsrr', 16, 1, 0))),
            (0x3B4, 'tx', 100, 8, ((0, 'u12', 'vbat', 20, 3, 0), _c(1, 0xF0), _c(2, 0)), 'ff'),
            (0x153, 'rx', 100, 8, ((1, 'u16le', 'vss', 1, 128, 0),), 'fahrzeug'),     # DSC auf dem anderen Bus
            (0x1D2, 'rx', 500, 6, ((0, 'u8', 'wahl', 1, 1, 0), (4, 'u8', 'wprog', 1, 1, 0))),
            (0x43F, 'tx', 10, 8, ((0, 'lo3', 'anzg', 1, 1, 0), (1, 'u8', 'anz', 1, 1, 0), (2, 'u8', 'anzp', 1, 1, 0),
                                  _c(3, 0xFF)), 'fahrzeug')) + tuple(r + ('fahrzeug',) for r in _can11h(tq_max)[:3])  # E46-Kombi

def _ssg(tq_max):
    """Nicht-M3 SMG (0x43D): ein Sollmoment in B3; darunter = Ruecknahme, darueber = Zwischengas."""
    return _can11h(tq_max)[:3] + (
            (0x43D, 'rx', 100, 8, ((6, 'u8', 'checksum', 4, 1, 0),
                                   (3, 'u8', 'tqred', tq_max, 256, 0), (3, 'u8', 'tqup', tq_max, 256, 0),
                                   (0, 'u8', 'gate', 0x08, 1, 0x08), (3, 's8', 'gate', 255, 1, 255),
                                   (0, 'u8', 'gateup', 0x08, 1, 0x08), (3, 's8', 'gateup', 255, 1, 255))),
            (0x43F, 'rx', 100, 8, ((0, 'lo3', 'gear', 1, 1, 0),)))

def _dkg(tq_max):
    return _bn_motor(tq_max) + (
            (0x0B8, 'rx', 100, 8, (_xs(2), (1, 'u12h', 'tqred', 1, 2, 0))),
            (0x0BA, 'rx', 100, 8, ((0, 'lo4', 'gear', 1, 1, -4),)))

def _f8hp(tq_max):
    kopf = lambda ident: (_xs(3, ident), _alive())
    return ((0x0A5, 'tx', 20, 8, kopf(0x09) + (_c(1, 0xF0), (2, 'u12', 'tq', 2, 1, 1023), (3, 'u12h', 'tq', 2, 1, 1023),
                                               (5, 'u16le', 'rpm', 4, 1, 0), _c(7, 0xF1))),
            (0x0D9, 'tx', 20, 8, kopf(0x43) + (_c(1, 0x10), (2, 'u12', 'pedal', 4, 1, 0), _c(3, 0x10),
                                               (4, 'u12', 'pedal', 4, 1, 0), _c(5, 0xE0), _c(6, 0x7F), _c(7, 0xC0))),
            (0x0F3, 'tx', 20, 8, kopf(0xA6) + ((1, 'u12h', 'rpm', 1, 10, 0), _c(3, 0xC0), _c(4, 0xF0),
                                               _c(5, 0xFF), _c(6, 0xFF), _c(7, 0xFF))),
            (0x3F9, 'tx', 1000, 8, kopf(0x37) + (_c(1, 0x10), _c(2, 0x80), (2, 'u8', 'run', 2, 1, 0), _c(3, 0x26),
                                                 (4, 'u8', 'clt', 1, 1, 48), (5, 'u8', 'clt', 1, 1, 48),
                                                 _c(6, 0x01), (7, 'u8', 'nmax', 1, 50, 0))),
            # Gang: Rohwert 5..12 = 1. bis 8. Gang (11/12 nach github.com/MagicOnioNn/ms45.1-4570LN00S-8hp-patch)
            (0x0BA, 'rx', 100, 8, ((0, 'lo4', 'gear', 1, 1, -4),)),
            # Momentenanforderung 0x0B0 (PT-CAN2), Aufbau nach github.com/damienmaguire/8HP-TCU CAN/egs_8hp_map.md:
            # Nm = roh * 0,5 - 1023,5; Bytes 1/2 langsam (Luft), 3/4 schnell (Zuendung); Art in Byte 6 unten:
            # 2, 8, 9 Reduzierung, 1 Erhoehung (Luft und Zuendung), 7 Erhoehung (nur Luft)
            (0x0B0, 'rx', 100, 8, (_xs(3, 0x01), _zaehl(1, 0x0F, 15),
                                   (3, 'r12', 'tqred', 1, 2, -1023), (1, 'r12h', 'tqair', 1, 2, -1023),
                                   _art(0x0F, 0, nicht=True), _art(0x0F, 1, nicht=True), _art(0x04, 0), _art(0x0F, 3, nicht=True),
                                   _art(0x0A, 0x0A, nicht=True),
                                   (3, 'r12', 'tqup', 1, 2, -1023), (1, 'r12h', 'tqup', 1, 2, -1023),
                                   _art(0x09, 0x01, 'gateup'), _art(0x0F, 3, 'gateup', True), _art(0x0F, 5, 'gateup', True))),
            (0x1AF, 'rx', 100, 8, (_xs(3, 0x06), _zaehl(1, 0x0F, 15), (3, 'u16le', 'nturb', 1, 1, -2000), (5, 'u16le', 'nabtr', 1, 1, -2000))),
            (0x3FD, 'rx', 500, 5, (_xs(3, 0x39), _zaehl(1, 0x0F, 15), (2, 'u8', 'wahl', 1, 1, 0),
                                   # angezeigter Gang 1..8, sonst 0 (Byte 1 oben; nach einer rekonstruierten DBC des TCU)
                                   (1, 'u8', 'nganz', 1, 16, 0))))

def _art(maske, wert, was='gate', nicht=False):
    """Freigabe nach der Eingriffsart in Byte 6 von 0x0B0"""
    return (6, 's8' if nicht else 'u8', was, maske, 1, wert)

def _dsg_pq35(tq_max):
    """DQ250 im PQ35/PQ46-CAN: Motorbotschaften und Getriebe 1/2 (Zwischengas als Zieldrehzahl). Aufbau nach opendbc vw_pq.dbc und
    MED9.1-Funktionsrahmen PQ35 (CANECU, CANECUR, MDASG), feste Werte teils aus einem Mitschnitt im Stand. Es fehlen alle
    Botschaften von Bremse, Lenkung, Kombi, Airbag und Gateway."""
    mdi = min(630, (tq_max * 5 // 4 + 9) // 10 * 10)         # Bezugsmoment (indiziert) in 10 Nm
    ind = lambda pos, was: (pos, 'u8', was, 256, mdi, 0)
    return ((0x280, 'tx', 10, 8, ((0, 'bit', 'pedal', 1, 981, -1000), ind(1, 'tqi'), (2, 'u16le', 'rpm', 4, 1, 0), ind(4, 'tqio'),
                                  (5, 'u8', 'pedal', 1, 4, 0), (6, 'u8', 'tqv', -256, mdi, 0), ind(7, 'tqio'))),
            (0x288, 'tx', 10, 8, _mux(0, 0x2C, 0x40, 0x80 | 0x0B, 0xC0 | mdi // 10) +
                                 ((1, 'u8', 'clt', 4, 3, 48), (16, 'bit', 'brake', 1, 1, 0), (17, 'bit', 'brake', 1, 1, 0),
                                  (20, 'bit', 'run', 1, 1, 0), _c(5, 80), _c(6, 0xFE))),
            (0x380, 'tx', 10, 8, ((1, 'u8', 'iat', 4, 3, 48), (2, 'u8', 'pedal', 1, 4, 0), _c(3, 0x6C), _c(4, 0xB0),
                                  (6, 'u8', 'rpm', 1, 25, 0), (7, 'u8', 'tps', 5, 2, 0))),
            (0x480, 'tx', 20, 8, _mux(0, mdi // 10, 0x40 | 50, 0x80 | 0x16, 0xC1) + (_c(6, 0x02), (7, 'u8', 'checksum', 1, 1, 0))),
            (0x488, 'tx', 10, 8, ((0, 'u8', 'checksum', 1, 1, 0), ind(1, 'tqio'), ind(2, 'tqio'), _c(3, 0x80), _c(4, 0xA6),
                                  _c(5, 0xFF), _c(6, 0xFF), (7, 'u8', 'counter', 16, 1, 15))),
            (0x588, 'tx', 20, 8, (_c(2, 0x80), _c(7, 0x01))),
            (0x440, 'rx', 100, 8, (_zaehl(6, 0x78), (0, 'u8', 'aux1', 1, 1, 0), (1, 'lo4', 'gear', 1, 1, 0), (3, 'u8', 'tqred', mdi, 256, 0),
                                   (0, 'u8', 'gate', 0x80, 1, 0x80), (3, 's8', 'gate', 255, 1, 255))),
            (0x540, 'rx', 100, 8, (_zaehl(0, 0xF0), (4, 'u8', 'checksum', 6, 1, 3), (3, 'u8', 'tqup', 25, 1, 0),
                                   (0, 'u8', 'gateup', 0x08, 1, 0x08), (3, 's8', 'gateup', 255, 1, 255))))

# Name -> (Botschaften, Momentenanforderung: 0 aus, 2 Obergrenze in Nm)
GETRIEBE = {'gs20': (_can11h, 2), 'gs860': (_can11h, 2), '6hp-can11h': (_can11h, 2),
            '6hp-bn2000': (_bn6hp, 2), 'ssg': (_ssg, 2), 'gs860-smg': (_ssg, 2), 'dkg': (_dkg, 0), 'dsg-dq250-pq35': (_dsg_pq35, 2), '8hp': (_f8hp, 2)}

def _wert(ziel, name, wert=None):
    if hasattr(ziel, 'write'):
        if wert is None: return ziel.get(name)
        ziel.set(name, [wert])
    else:
        if wert is None: return getattr(ziel, name)
        setattr(ziel, name, wert)

def _serienkurve(ziel):
    """Zwischengas-Grenze nach Drehzahl auf die Serienwerte setzen, solange noch keine eigene eingetragen ist."""
    geraet = hasattr(ziel, 'write')
    y = ziel.get('tq_up_lim.y') if geraet else list(ziel.tq_up_lim.y)
    if min(y) < 250: return
    neu = sim.curve(sim.ZG_SERIE)
    for teil in ('x', 'y'):
        if geraet: ziel.set('tq_up_lim.' + teil, list(getattr(neu, teil)))
        else: getattr(ziel.tq_up_lim, teil)[:] = list(getattr(neu, teil))

def getriebe(ziel, name, bus=0):
    """Ersetzt die ganze CAN-Belegung durch die Vorlage und schaltet Momentenschaetzung bzw. -anforderung ein."""
    bau, req = GETRIEBE[name]
    tq_max = _wert(ziel, 'tq_max_nm')
    if isinstance(tq_max, list): tq_max = tq_max[0]
    _wert(ziel, 'tq_req', 0)
    tank_bus = _tank_bus(ziel)
    for i in range(NF): set_frame(ziel, i, 'off', 0, 0, 0, 8)
    for i in range(NS): set_sig(ziel, i, 0, 0, 'u8', 'none')
    s = 0
    for f, (cid, art, ms, dlc, sigs, *opt) in enumerate(bau(tq_max)):
        for pos, fmt, groesse, mul, div, ofs in sigs:
            set_sig(ziel, s, f, pos, fmt, groesse, mul, div, ofs); s += 1
        set_frame(ziel, f, art, cid, 1 - bus if 'fahrzeug' in opt else bus, ms, dlc, 'ff' in opt)
    # eingerichteten Tankinhalt behalten, wenn die Vorlage Platz laesst und den Kanal nicht selbst braucht
    if tank_bus is not None:
        if f < TANK[0] and s <= TANK[1] and not any(x[2] == 'aux1' for b in bau(tq_max) for x in b[4]): tank(ziel, tank_bus)
        else: _wert(ziel, 'aus_tank_ch', 0)
    an = _wert(ziel, 'tq_on')
    if not (an[0] if isinstance(an, list) else an): _wert(ziel, 'tq_on', 1)     # Modell (2) bleibt
    _wert(ziel, 'tq_req', req)
    # Zwischengas nur, wo das Getriebe es anfordert und die Klappe elektrisch ist
    etc = _wert(ziel, 'etc_on')
    if isinstance(etc, list): etc = etc[0]
    # (DSG: 2 auch mit Gaszug, denn davon haengen auch Gangcode und Momentenbezug ab; Gas gibt es ohne E-Gas nie)
    _wert(ziel, 'tq_up_on', 2 if bau is _dsg_pq35 else {_bn6hp: 1, _ssg: 1, _f8hp: 1}.get(bau, 0) if etc else 0)
    if bau is _f8hp:                     # Hochschalten: Zuendung nach Kennfeld, Rest ueber die Einspritzung
        cut = _wert(ziel, 'tq_cut')
        if not (cut[0] if isinstance(cut, list) else cut): _wert(ziel, 'tq_cut', 2)
        _wert(ziel, 'tq_adv_on', 1)
        _serienkurve(ziel)
    # Konfigurationen der Version 25 haben hier 0 (keine Grenze)
    nm = _wert(ziel, 'tq_up_nm')
    if bau in (_bn6hp, _ssg, _dsg_pq35, _f8hp) and not (nm[0] if isinstance(nm, list) else nm): _wert(ziel, 'tq_up_nm', 50)
