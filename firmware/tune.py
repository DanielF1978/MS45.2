#!/usr/bin/env python3
"""Live-Werte und Verstellen ueber die K-Line (eigene Firmware). Braucht pyserial und ein K-Line-Kabel.
  python3 tune.py PORT info | live [datei.csv] | get NAME | set NAME WERT [WERT ...] | save cal.bin | load cal.bin
  hfm TEILENUMMER HFM-Kennlinie laden (Motor aus), z. B. 0280218019, Liste: hfm_kennlinien.py
  can show | can e46 [BUS] | can tank [BUS] | can frame NR off|tx|rx ID [bus=0 ms=20 dlc=8]
  moment generisch                          (Momentenmodell, momente.py)
  can sig NR FRAME BYTE FORMAT GROESSE [mul=1 div=1 ofs=0]     (Groessen und Formate: candef.py)
  obd                                        Diagnosezustand je Fehler | adaption loeschen | test AUSGANG [PROZENT]
  gpo ... | tacho OUT [IMPULSE]               (freie Ausgaenge, Drehzahlmesser: gpo.py)
  NAME z. B. rev_limit, fix_on, boost_kp, boost_base.y, ve.v (Kennfeld: set ve.v LAST DREHZAHL WERT)
Aenderungen liegen im RAM. 'speichern' legt sie dauerhaft im Steuergeraet ab, 'verwerfen' loescht das
  Gespeicherte, 'save' sichert in eine Datei. Oberflaeche mit Autotune: tuner.py"""
import sys, time, struct, ctypes as C
import cal, hfm_kennlinien, candef, momente, gpo, sprache

DTC = ('Wasserfuehler', 'Luftfuehler', 'Drosselklappenpoti', 'MAP-Sensor', 'Batteriespannung', 'HFM', 'E-Gas',
       'Lambda Bank 1', 'Lambda Bank 2', 'Klopfsensorik', 'VANOS Einlass', 'VANOS Auslass', 'Gemisch zu mager',
       'Oeldruck zu niedrig', 'Oeltemperatur zu hoch', 'Ueberdruck', 'Oelgeber', 'Konfiguration', 'Nachkatsonde 1', 'Nachkatsonde 2',
       'Aussetzer Zylinder 1', 'Aussetzer Zylinder 2', 'Aussetzer Zylinder 3', 'Aussetzer Zylinder 4', 'Aussetzer Zylinder 5', 'Aussetzer Zylinder 6',
       'Aussetzer', 'Katalysator Bank 1', 'Katalysator Bank 2', 'Sekundaerluft', 'Tankentlueftung', 'Thermostat', 'Wasserfuehler springt',
       'Bremsschalter', 'Kupplungsschalter', 'Geschwindigkeitssignal', 'CAN-Botschaft fehlt', 'Gemisch Bank 1 am Anschlag', 'Gemisch Bank 2 am Anschlag',
       'Leerlaufdrehzahl', 'Moment groesser als verlangt', 'Drosselklappe Nullpunkt oder Feder', 'Nockenwellengeber', 'Kurbelwellengeber',
       'HFM gegen Ersatzkennfeld', 'Wegfahrsperre nicht freigegeben', 'Ladespannung oder Lichtmaschine', 'Schaltendstufe: Kurzschluss oder offen',
       'Lambdasonden vertauscht')
OBD = {0: 'kein', 1: 'anstehend', 2: 'bestaetigt, Leuchte an', 3: 'bestaetigt, 1 guter Zyklus', 4: 'bestaetigt, 2 gute Zyklen'}
KLOPF_N = (1500, 2000, 2500, 3000, 3800, 4500, 5500, 6500); KLOPF_L = (30, 45, 60, 75, 90, 120)    # Stuetzstellen der feinen Adaption, wie klopf_n und klopf_l in serie.c
LIVE = (('rpm','H'),('map_kpa','H'),('tps_pct','B'),('clt_c','h'),('iat_c','h'),('vbat_mv','H'),('adv_01','h'),('pw_us','H'),
        ('dwell_us','H'),('duty_pct','B'),('sync','B'),('sync_losses','H'),('noise','H'),('fault','B'),('flags','B'),('cfg_err','B'),
        ('boost_pm','H'),('boost_kpa','H'),('idle_pm','H'),('fan_pm','H'),('late','H'),
        ('pedal_pm','H'),('etc_target_pm','H'),('etc_pos_pm','H'),('etc_duty_pm','h'),('etc_fault','B'),('etc_state','B'),
        ('tps1_raw','H'),('tps2_raw','H'),('pps1_raw','H'),('pps2_raw','H'),
        ('lambda1_pm','H'),('lambda2_pm','H'),('ri1_ohm','H'),('ri2_ohm','H'),('lh1_state','B'),('lh2_state','B'),
        ('lam1_fault','B'),('lam2_fault','B'),('lam1_corr_pm','h'),('lam2_corr_pm','h'),
        ('kr1','B'),('kr2','B'),('kr3','B'),('kr4','B'),('kr5','B'),('kr6','B'),('knk_level','B'),('knk_count','H'),('knk_fault','B'),
        ('seq','B'),('cam_edge_01','H'),('cam_count','B'),
        ('vvt1_pos_01','h'),('vvt1_soll_01','h'),('vvt1_pm','H'),('vvt1_state','B'),
        ('vvt2_pos_01','h'),('vvt2_soll_01','h'),('vvt2_pm','H'),('vvt2_state','B'),
        ('hfm_raw','H'),('maf_kgh_01','H'),('maf_mg','H'),('load','H'),('hfm_fail','B'),('can_rx','H'),('can_txfail','H'),('can_valid','H'),
        ('vss','h'),('wfl','h'),('wfr','h'),('wrl','h'),('wrr','h'),('gear','h'),('egt','h'),('oilt','h'),('oilp','h'),
        ('eth','h'),('switch','h'),('tqred','h'),('aux1','h'),('aux2','h'),('aux3','h'),('tqup','h'),
        ('sw','B'),('lim','B'),('scut_pct','H'),('cuts','H'),
        ('gang','B'),('rpm_je_kmh_01','H'),('ethanol_pct','B'),('eth_gewinn_pct','B'),('boost_pct','B'),('tc_schlupf_pct','h'),('modus','B'),
        ('thermo_pct','B'),('aux','B'),('wandfilm_pct','h'),
        ('speicher','B'),('schutz','B'),('fehler_bits','I'),('baro_kpa','B'),
        ('req_us','H'),('moment_nm','H'),('moment_pct','B'),('tq_ret_01','H'),
        ('nk1_mv','H'),('nk2_mv','H'),('nk1_status','B'),('nk2_status','B'),('nk1_trim_pm','b'),('nk2_trim_pm','b'),('blip_pct','B'),('tqi_nm','H'),('tql_nm','H'),('gpo_aktiv','B'),('gpo_adv_05','b'),('gpo_fuel_pct','b'),
        # Serienfunktionen. fkt: 1 Sekundaerluft, 2 Katheizen, 4 Klima, 8 E-Box-Luefter, 16 Luftklappe, 32 Anlasser, 64 Wegfahrsperre, 128 MIL
        ('sw2','B'),('fehler_bits2','I'),('tev_pm','H'),('fkt','B'),('gra_kmh','B'),('ll_plus_10','B'),('abgas_c','h'),('unruhe_pm','h'),
        ('aussetzer','H'),('kat_mv','H'),('la_mul1_01pm','h'),('la_mul2_01pm','h'),('la_add1_us','h'),('la_add2_us','h'),('ll_lern_01pm','h'),
        ('freq_01hz','H'),('mf_soll_pct','B'),('bereit','B'),('zyl_aus','B'),('sf_adv_05','b'),
        # bus: 1 Lichtmaschine antwortet, 2 Lenkradtasten senden, 4/8/16 Fehlerbits der Lichtmaschine, 32 Endstufenbausteine antworten,
        #      64 Pegel MPIO14, 128 Pegel MPWMSM1. tasten: 1 ein/aus, 2 +, 4 -, 8 Wiederaufnahme. *_roh8 = Wandlerwert * 8
        ('bus','B'),('gen_last_32','B'),('tasten','B'),('oel_ms','H'),('kaus_roh8','H'),('ecu_roh8','H'),('baro_roh8','H'),('endstufen','I'),
        # lt_st: 0 wartet, 1 laeuft, 2 in Ordnung, 3 vertauscht, 4 nicht eindeutig; lt_d: Antwort der Sonde, 0,001 Lambda
        ('lt_st','B'),('lt_d1','h'),('lt_d2','h'),
        # Rev-Match. rm_st: Bit 0-1 Zustand (0 Ruhe, 1 Gasstoss, 2 Nachlauf), 2-5 Sperrgrund (RM_GRUND), 6 Kupplung getreten, 7 Bremse
        # rm_gang: Bit 0-3 erkannter Gang (0 keiner), 4-5 letzter Ausloeser (1 Bremse, 2 Pedaltipp)
        ('rm_st','B'),('rm_gang','B'),('rm_ziel','H'),('rm_dnm','B'))
RM_GRUND = ('', 'ausgeschaltet', 'Fehler oder Eingriff aktiv', 'Kupplung nicht getreten', 'Zeitfenster vorbei', 'Drehzahl, Tempo oder Motor zu kalt',
            'Launch Control, Flatshift oder Anti-Lag aktiv', 'Gang unbekannt oder gesperrt', 'Ziel zu nah an der Drehzahl', 'wartet auf Bremse oder Pedaltipp',
            'Drehzahl stieg nicht', 'fuer diesen Kupplungstritt erledigt', 'E-Gas aus oder Fehler', 'kein Tempo aus Wegimpulsen',
            'Momentenmodell oder Saugrohrmodell aus', 'Automatik oder SMG')
ERR = {0x12:'Dienst unbekannt', 0x22:'Wert abgelehnt (Grenzen)', 0x31:'nicht im Lauf verstellbar oder ausserhalb'}

def crc16(d):
    c = 0xFFFF
    for b in d:
        c ^= b << 8
        for _ in range(8): c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c

class Ecu:
    def __init__(self, port):
        if isinstance(port, str):
            import serial
            port = serial.Serial(port, 38400, parity=serial.PARITY_EVEN, timeout=0.05)
        self.s = port
        self.antworten = 0                  # zaehlt gueltige Antworten: Lebenszeichen fuer Anzeigen
        self.beim_lesen = lambda n: None    # wird je gelesenem Stueck mit der Zahl der Bytes gerufen
    def request(self, data):
        msg = bytes([0xB8, 0x12, 0xF1, len(data)]) + bytes(data)
        x = 0
        for b in msg: x ^= b
        msg += bytes([x])
        for _ in range(3):
            self.s.reset_input_buffer(); self.s.write(msg)
            buf = b''; uhr = getattr(self.s, 'uhr', time.time); end = uhr() + 0.5      # die Demo hat ihre eigene Uhr
            while uhr() < end:
                buf += self.s.read(300)
                i = buf.find(b'\xB8\xF1\x12')                  # davor liegt das Echo der Anfrage
                if i >= 0 and len(buf) >= i + 4 and len(buf) >= i + buf[i+3] + 5:
                    r = buf[i:i + buf[i+3] + 5]
                    x = 0
                    for b in r: x ^= b
                    if x: break
                    d = r[4:-1]; self.antworten += 1
                    if d[0] == 0x7F: raise RuntimeError(ERR.get(d[2], sprache._('Fehler %02x') % d[2]))
                    return d
        raise RuntimeError('keine Antwort')
    def info(self):
        d = self.request([0x1A, 0x80])
        ver, size = d[10], d[11] << 8 | d[12]
        assert size == cal.SIZE, sprache._('Firmware hat %d Byte Kalibrierung, dieses Werkzeug %d') % (size, cal.SIZE)
        return d[2:10].decode(), ver, size
    def live(self):
        d = self.request([0x21, 0xF0])[2:]
        fmt = '>' + ''.join(f for _, f in LIVE)
        return dict(zip((n for n, _ in LIVE), struct.unpack(fmt, d[:struct.calcsize(fmt)])))
    def klopf(self):
        """Klopfwerte fuer die Abstimmung (21 F1, ab Version 27). Spitze je Zylinder gilt seit dem letzten Lesen."""
        d = self.request([0x21, 0xF1])[2:]
        ron, gel, dyn, pegel, thr, dyn_z, wa, wl = struct.unpack('>BBBBHHhh', d[:12])
        z = [d[12 + 3 * i:15 + 3 * i] for i in range(6)]
        return dict(ron=ron / 2, ron_gelernt=(gel - 1) / 2 if gel else None, wechsel=dyn, pegel=pegel, schwelle=thr, wechsel_zahl=dyn_z,
                    fenster=(wa / 10, wl / 10), grund=[x[0] for x in z], spitze=[x[1] * 2 for x in z], zyl=[x[2] / 10 for x in z],
                    fein=[[x / 10 for x in d[30 + 8 * i:38 + 8 * i]] for i in range(6)], grob=[x / 10 for x in d[78:87]],
                    tank=d[87], ron_grund=d[88], gasstoss=d[89] / 10, gasstoss_stufe=d[90])
    def oktan_neu(self):
        """Gelernten Oktanfaktor vergessen, z. B. nach dem Tanken (ab Version 28)."""
        return self.request([0x31, 4])[2]
    def speichern(self, erase=False):
        """Geaenderte Werte dauerhaft ins EEPROM schreiben (erase=True: Gespeichertes verwerfen)."""
        return self.request([0x31, 2 if erase else 1])[2]
    def fehler(self, loeschen=False):
        """Fehlerspeicher: Liste (Name, Anzahl, 1/min beim letzten Mal); loeschen=True leert ihn."""
        if loeschen: self.request([0x14]); return []
        d = self.request([0x18])
        return [(DTC[d[2 + 3 * i]], d[3 + 3 * i], 100 * d[4 + 3 * i]) for i in range(d[1])]
    def obd(self):
        """[(Text, Zustand 1..45, genormter Code)]"""
        d = self.request([0x19]); r = []
        for i in range(d[1]):
            n, st, c = d[2 + 4 * i], d[3 + 4 * i], d[4 + 4 * i] << 8 | d[5 + 4 * i]
            r.append((DTC[n], st, 'P%04X' % c))
        return r
    def adaption_loeschen(self): self.request([0x31, 3])
    def stellglied(self, out, prozent=100):
        """Ausgang 10 s lang schalten, nur bei Zuendung ein und stehendem Motor; out 0 beendet den Test"""
        self.request([0x30, out, prozent])
    def read(self, off, n):
        out = b''
        while n:
            k = min(n, 200)
            out += self.request([0x23, 0, off >> 8, off & 0xFF, k])[1:]
            off += k; n -= k; self.beim_lesen(k)
        return out
    def write(self, off, data):
        for i in range(0, len(data), 72):          # 72: beide Achsen eines Zuendkennfelds in einem Stueck
            part = data[i:i+72]; o = off + i
            self.request([0x3D, 0, o >> 8, o & 0xFF, len(part)] + list(part))
    def get(self, name):
        off, t = cal.field(name)
        return _value(t, self.read(off, C.sizeof(t)))
    def set(self, name, values):
        off, t = cal.field(name)
        if issubclass(t, C.Array) and issubclass(t._type_, C.Array):      # Kennfeld: Last, Drehzahl, Wert
            l, r, v = values; row = t._type_._length_
            assert 0 <= l < t._length_ and 0 <= r < row, 'Zelle ausserhalb des Kennfelds'
            self.write(off + l * row + r, _bytes(t._type_._type_, v))
        elif issubclass(t, C.Array):
            assert len(values) == t._length_, sprache._('%d Werte noetig') % t._length_
            self.write(off, b''.join(_bytes(t._type_, v) for v in values))
        else:
            v, = values
            self.write(off, _bytes(t, v))
    def save(self):
        return self.read(0, cal.SIZE)
    def ganz(self):
        """Kann die Firmware ganze Konfigurationen annehmen (Kennfeldspeicher im Flash)?"""
        try: self.request([0x31, 7]); return True
        except RuntimeError as e:
            if 'unbekannt' in str(e): return False
            raise
    def ersetzen(self, data, fort=lambda anteil: None):
        """Ganze Konfiguration ins Steuergeraet: annehmen, pruefen, umschalten, Neustart, zuruecklesen.
        Alles stammt danach aus data, auch HFM-Kennlinie, Geberrad und Pinbelegung; Lernwerte werden geloescht."""
        assert len(data) == cal.SIZE, 'falsche Dateilaenge'
        ver = self.info()[1]; crc = crc16(data)
        try: d = self.request([0x31, 5, ver, *len(data).to_bytes(2, 'big'), *crc.to_bytes(2, 'big')])
        except RuntimeError as e: raise RuntimeError(sprache._('Laden abgelehnt: Motor abstellen, Zuendung an (%s)') % sprache._(str(e)))
        ende = time.time() + 150
        while not d[2]:                                 # Speicher voll: der Sektor wird erst geloescht
            if time.time() > ende: raise RuntimeError('Loeschen des Kennfeldspeichers dauert zu lange')
            d = self.request([0x31, 7])
            if not d[2] and d[3] != 2: raise RuntimeError('Kennfeldspeicher: Schreibfehler')
        for i in range(0, len(data), 128):
            self.request([0x36, i >> 8, i & 255, *data[i:i+128]]); fort(i / len(data))
        try: self.request([0x31, 6])
        except RuntimeError as e: raise RuntimeError(sprache._('Konfiguration abgelehnt, die bisherige bleibt gueltig (%s)') % sprache._(str(e)))
        for _ in range(4):                              # Neustart erst, wenn die geloeschten Lernwerte im EEPROM stehen
            self.warten(1.5)
            try: ist = self.save()
            except RuntimeError: ist = None
            if ist == data: break
        else: raise RuntimeError('Nach dem Neustart steht nicht die geladene Konfiguration im Steuergeraet')
        fort(1.0)
    def programmiermodus(self):
        """Startet den Programmiermodus des Originals. Danach antwortet nur noch ein Flashwerkzeug wie MS45 Flasher."""
        self.request([0x31, 9, ord('L'), ord('D')])
    def warten(self, s): getattr(self.s, 'warten', time.sleep)(s)
    def load(self, data):
        """Schreibt alle im Lauf verstellbaren Felder. Rueckgabe: nicht uebernommene Feldnamen."""
        assert len(data) == cal.SIZE, 'falsche Dateilaenge'
        old = self.save(); skipped = []
        names = [n for n, _ in cal.Cfg._fields_]
        for n in names:
            off, t = cal.field(n); k = C.sizeof(t)
            if data[off:off+k] == old[off:off+k]: continue
            try: self.write(off, data[off:off+k])
            except RuntimeError: skipped.append(n)
        return skipped

def _signed(t): return t(-1).value < 0
def _bytes(t, v): return v.to_bytes(C.sizeof(t), 'big', signed=_signed(t))
def _value(t, d):                                  # Speicherbild (big-endian) -> Zahlen
    if issubclass(t, C.Array):
        k = C.sizeof(t._type_)
        return [_value(t._type_, d[i*k:(i+1)*k]) for i in range(t._length_)]
    if issubclass(t, C.Structure):
        return {n: _value(f, d[getattr(t, n).offset:][:getattr(t, n).size]) for n, f in t._fields_}
    return int.from_bytes(d, 'big', signed=_signed(t))

def main(a):
    if len(a) < 2: sys.exit(__doc__)
    ecu = Ecu(a[0]); cmd, rest = a[1], a[2:]
    name, ver, size = ecu.info()
    if cmd == 'info': print(name, 'Version', ver, '-', size, 'Byte Kalibrierung')
    elif cmd == 'live':
        log = open(rest[0], 'w') if rest else None
        if log: log.write('zeit_s;' + ';'.join(n for n, _ in LIVE) + '\n')
        t0 = time.time()
        try:
            while True:
                v = ecu.live()
                if log: log.write('%.3f;%s\n' % (time.time() - t0, ';'.join(str(v[n]) for n, _ in LIVE)))
                print('\r%5d/min %3d kPa %3d%% CLT %3d  Zuend %5.1f  Einspr %5.2f ms  Sync %d Verluste %d Fehler %02x/%02x   ' % (
                      v['rpm'], v['map_kpa'], v['tps_pct'], v['clt_c'], v['adv_01']/10, v['pw_us']/1000, v['sync'], v['sync_losses'], v['fault'], v['cfg_err']), end='', flush=True)
        except KeyboardInterrupt: print()
    elif cmd == 'get': print(ecu.get(rest[0]))
    elif cmd == 'set': ecu.set(rest[0], [int(x, 0) for x in rest[1:]]); print(rest[0], 'gesetzt (nur RAM)')
    elif cmd == 'hfm':
        ecu.set('hfm_curve', hfm_kennlinien.KURVE[rest[0]]); print('Kennlinie', rest[0], 'gesetzt (nur RAM)')
    elif cmd == 'can': candef.cli(ecu, rest)
    elif cmd == 'moment': momente.cli(ecu, rest)
    elif cmd == 'gpo': gpo.cli(ecu, rest)
    elif cmd == 'tacho': gpo.tacho(ecu, rest)
    elif cmd in ('speichern', 'verwerfen'):
        ecu.speichern(erase=cmd == 'verwerfen'); time.sleep(3)
        print('Speicher:', ('Werksstand', 'geladen', 'laeuft', 'gespeichert', 'zu viel geaendert', 'fremde Daten', 'EEPROM-Fehler', 'passt nicht')[ecu.live()['speicher']])
    elif cmd == 'fehler':
        if rest == ['loeschen']: ecu.fehler(True); print('Fehlerspeicher geloescht')
        else: print('\n'.join('%-24s %3d x, zuletzt bei %d/min' % f for f in ecu.fehler()) or 'keine Fehler')
    elif cmd == 'obd': print('\n'.join('%-36s %s  %s' % (n, c, OBD.get(s, 'Leuchte aus, altert (%d von 40)' % (s - 5))) for n, s, c in ecu.obd()) or 'nichts gespeichert')
    elif cmd == 'adaption' and rest == ['loeschen']: ecu.adaption_loeschen(); print('Lernwerte geloescht')
    elif cmd == 'test': ecu.stellglied(gpo.AUS.index(rest[0]), int(rest[1]) if len(rest) > 1 else 100); print(rest[0], 'fuer 10 s geschaltet')
    elif cmd == 'save': open(rest[0], 'wb').write(ecu.save()); print('gespeichert:', rest[0])
    elif cmd == 'load' and ecu.ganz():
        ecu.ersetzen(open(rest[0], 'rb').read(), lambda a: print('\r%3d %%' % (100 * a), end='', flush=True)); print(' geladen, geprueft und neu gestartet')
    elif cmd == 'load':
        s = ecu.load(open(rest[0], 'rb').read()); print('geladen' + ('; nur mit neuem Flashen: ' + ', '.join(s) if s else ''))
    else: sys.exit(__doc__)

if __name__ == '__main__': main(sys.argv[1:])
