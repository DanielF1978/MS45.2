#!/usr/bin/env python3
"""Erzeugt MS45FW_Log.adx (TunerPro) fuer die Live-Werte der eigenen Firmware (hw/kline.c, Dienst 21 F0)."""
import struct
from xml.sax.saxutils import quoteattr, escape
import tune

def idhash(t):                              # MS45.1_ADX_TunerPro_Regeln: TunerPro rechnet die Kennung aus der id
    S = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXY', [0x1D40,0x720,0x2C0,0x780,0x1F40,0xA40,0x15E0,0x1A00,0xA0,0xFE0,0x18E0,0xDE0,
             0x7C0,0x10E0,0x1F00,0x15C0,0x1520,0x1A60,0x740,0x840,0x1340,0xD40,0x1860,0x1EA0,0x1560]))
    S.update(zip('0123456789_-%.', [0x320,0xD60,0x17C0,0x8C0,0xAC0,0x1DA0,0x1E00,0x440,0x900,0x1E40,0x1E60,0xC00,0x1FA0,0x3E0]))
    h = 0xDC379ACF
    if t == 'pause': return 0x72154795            # Kennung aus den vorhandenen ADX
    for c in t: h = (((h << 5) | (h >> 27)) & 0xFFFFFFFF) ^ S[c]
    return h

ids = []
def head(tag, i, title, extra=''):
    assert len(i) <= 15 and i not in ids; ids.append(i)
    return '  <%s id="%s" idhash="0x%08X" title=%s%s>\n' % (tag, i, idhash(i), quoteattr(title), extra)
def href(i): return '0x%08X' % idhash(i)

# Lage der Felder im Live-Block, aus tune.LIVE (dieselbe Tabelle wie das Python-Werkzeug)
pos = {}; o = 0
for n, f in tune.LIVE: pos[n] = (o, struct.calcsize('>' + f) * 8, f.islower()); o += struct.calcsize('>' + f)
NLIVE = o

# id, Feld, Titel, Einheit, Formel, Nachkommastellen
VALUES = [
 ('RPM','rpm','Drehzahl','1/min','X',0), ('MAP','map_kpa','Saugrohrdruck','kPa','X',0), ('TPS','tps_pct','Drosselklappe','%','X',0),
 ('CLT','clt_c','Kuehlmitteltemperatur','Grad C','X',0), ('IAT','iat_c','Ansauglufttemperatur','Grad C','X',0),
 ('VBAT','vbat_mv','Batteriespannung','V','X*0.001',2), ('ADV','adv_01','Zuendwinkel','Grad v.OT','X*0.1',1),
 ('PW','pw_us','Einspritzzeit','ms','X*0.001',2), ('DWELL','dwell_us','Ladezeit','ms','X*0.001',2), ('DUTY','duty_pct','Duesen-Tastgrad','%','X',0),
 ('SYNC','sync','Synchron (2 = voll)','-','X',0), ('SYNC_LOSS','sync_losses','Sync-Verluste','Anzahl','X',0),
 ('NOISE','noise','Verworfene Impulse','Anzahl','X',0), ('LATE','late','Verpasste Pulse','Anzahl','X',0),
 ('BOOST_DUTY','boost_pm','Ladedruckventil','%','X*0.1',1), ('BOOST_TARGET','boost_kpa','Ladedruck Soll','kPa','X',0),
 ('PEDAL','pedal_pm','Fahrpedal','%','X*0.1',1), ('ETC_SOLL','etc_target_pm','Klappe Soll','%','X*0.1',1),
 ('ETC_IST','etc_pos_pm','Klappe Ist','%','X*0.1',1), ('ETC_DUTY','etc_duty_pm','E-Gas Tastgrad','%','X*0.1',1),
 ('RAW_TPS1','tps1_raw','Klappe Poti 1 roh','-','X',0), ('RAW_TPS2','tps2_raw','Klappe Poti 2 roh','-','X',0),
 ('RAW_PPS1','pps1_raw','Pedal Geber 1 roh','-','X',0), ('RAW_PPS2','pps2_raw','Pedal Geber 2 roh','-','X',0),
 ('LAMBDA1','lambda1_pm','Lambda Bank 1','-','X*0.001',3), ('RI1','ri1_ohm','Sondenwiderstand 1','Ohm','X',0),
 ('LAMKORR1','lam1_corr_pm','Gemischkorrektur 1','%','X*0.1',1), ('HEAT_ST1','lh1_state','Heizphase 1','-','X',0),
 ('LAMBDA2','lambda2_pm','Lambda Bank 2','-','X*0.001',3), ('RI2','ri2_ohm','Sondenwiderstand 2','Ohm','X',0),
 ('LAMKORR2','lam2_corr_pm','Gemischkorrektur 2','%','X*0.1',1), ('HEAT_ST2','lh2_state','Heizphase 2','-','X',0),
 ('KLOPF_R1','kr1','Ruecknahme Zyl 1','Grad','X*0.1',1),
 ('KLOPF_R2','kr2','Ruecknahme Zyl 2','Grad','X*0.1',1),
 ('KLOPF_R3','kr3','Ruecknahme Zyl 3','Grad','X*0.1',1),
 ('KLOPF_R4','kr4','Ruecknahme Zyl 4','Grad','X*0.1',1),
 ('KLOPF_R5','kr5','Ruecknahme Zyl 5','Grad','X*0.1',1),
 ('KLOPF_R6','kr6','Ruecknahme Zyl 6','Grad','X*0.1',1),
 ('KLOPFPEGEL','knk_level','Klopfpegel','-','X',0), ('KLOPF_ANT','knk_count','Klopfereignisse','-','X',0),
 ('SEQUENT','seq','Sequentiell aktiv','-','X',0), ('CAM_ANGLE','cam_edge_01','Nockenflanke bei','Grad','X*0.1',1), ('CAM_COUNT','cam_count','Nockenflanken','-','X',0),
 ('VVT1_POS','vvt1_pos_01','VANOS Einlass Ist','Grad','X*0.1',1), ('VVT1_SOLL','vvt1_soll_01','VANOS Einlass Soll','Grad','X*0.1',1), ('VVT1_PWM','vvt1_pm','VANOS Einlass Tastgrad','%','X*0.1',1),
 ('VVT2_POS','vvt2_pos_01','VANOS Auslass Ist','Grad','X*0.1',1), ('VVT2_SOLL','vvt2_soll_01','VANOS Auslass Soll','Grad','X*0.1',1), ('VVT2_PWM','vvt2_pm','VANOS Auslass Tastgrad','%','X*0.1',1),
 ('LAST','load','Last (Achse der Kennfelder)','-','X',0), ('HFM_RAW','hfm_raw','HFM Rohwert','-','X',0),
 ('HFM_KGH','maf_kgh_01','HFM Luftmasse','kg/h','X*0.1',1), ('HFM_MG','maf_mg','Luftmasse je Zylinder','mg','X',0),
    ('LIM','lim','Begrenzer aktiv (1 Drehzahl 2 Launch 4 Flatshift 8 Pit 16 TC)','','X',0),
    ('SCUT','scut_pct','Zuendschnitt','%','X',0),
    ('SW','sw','Schalter (1 Launch 2 Pit 4 Flatshift 8 Kennfeld 16 TC aus 32 Anti-Lag)','','X',0),
    ('THERMO','thermo_pct','Thermostatheizung','%','X',0),
    ('AUX','aux','Freie Ausgaenge (1, 2, 4)','','X',0),
    ('WANDFILM','wandfilm_pct','Wandfilm-Korrektur','%','X',0),
    ('SPEICHER','speicher','Speicher (1 geladen, 2 laeuft, 3 ok, 4+ Fehler)','','X',0),
    ('PROT','schutz','Motorschutz (1 mager, 2 Oeldruck, 4 Oeltemperatur)','','X',0),
    ('FEHLER','fehler_bits','Anliegende Fehler (Bits)','','X',0),
    ('BARO','baro_kpa','Umgebungsdruck','kPa','X',0),
    ('REQ','req_us','Einspritzzeit bei 100 % (berechnet)','ms','X/1000',2),
    ('TQ_NM','moment_nm','Moment (Schaetzung)','Nm','X',0),
    ('TQ_PCT','moment_pct','Moment (Schaetzung)','%','X',0),
    ('TQ_RET','tq_ret_01','Momentenreduzierung Zuendung','Grad','X/10',1),
    ('NK1','nk1_mv','Nachkatsonde 1','mV','X',0),
    ('NK2','nk2_mv','Nachkatsonde 2','mV','X',0),
    ('NK1_ST','nk1_status','Nachkat 1 Status','','X',0),
    ('NK2_ST','nk2_status','Nachkat 2 Status','','X',0),
    ('NK1_TRIM','nk1_trim_pm','Nachkat-Trim 1','0,001','X',0),
    ('NK2_TRIM','nk2_trim_pm','Nachkat-Trim 2','0,001','X',0),
    ('FEHLER2','fehler_bits2','Anliegende Fehler, zweites Wort (Bits)','','X',0),
    ('SW2','sw2','Schalter ab Klima (1 Start 2 Freigabe 4 GRA+ 8 GRA- 16 Wieder 32 Haupt)','','X',0),
    ('TEV','tev_pm','Tankentlueftung','%','X*0.1',1),
    ('FKT','fkt','Serienfunktionen aktiv (Bits, siehe tune.py)','','X',0),
    ('GRA','gra_kmh','Tempomat Soll','km/h','X',0),
    ('LL_PLUS','ll_plus_10','Leerlaufanhebung','1/min','X*10',0),
    ('TEG','abgas_c','Abgastemperatur (Modell)','Grad C','X',0),
    ('UNRUHE','unruhe_pm','Laufunruhe','0,1 %','X',0), ('MISFIRE','aussetzer','Erkannte Aussetzer','Anzahl','X',0),
    ('KAT_MV','kat_mv','Kat-Diagnose: Schwankung hinten','mV','X',0),
    ('LA_MUL1','la_mul1_01pm','Gemischadaption Teillast Bank 1','%','X*0.01',2), ('LA_MUL2','la_mul2_01pm','Gemischadaption Teillast Bank 2','%','X*0.01',2),
    ('LA_ADD1','la_add1_us','Gemischadaption Leerlauf Bank 1','us','X',0), ('LA_ADD2','la_add2_us','Gemischadaption Leerlauf Bank 2','us','X',0),
    ('LL_LERN','ll_lern_01pm','Leerlaufluft gelernt','%','X*0.01',2), ('FREQ','freq_01hz','Frequenzeingang','Hz','X*0.1',1),
    ('MF_SOLL','mf_soll_pct','Wunschmoment','%','X',0), ('BEREIT','bereit','Gelaufene Pruefungen (Bits)','','X',0),
    ('SF_ADV','sf_adv_05','Zuendung durch Serienfunktionen','Grad','X*0.5',1),
    ('BUS','bus','Leitungen (1 Lichtmaschine 2 Lenkrad 4/8/16 LiMa-Fehler 32 Endstufen 64 MPIO14 128 MPWMSM1)','','X',0),
    ('GEN_LAST','gen_last_32','Lichtmaschine Auslastung','%','X*3.226',0), ('TASTEN','tasten','Lenkradtasten (1 ein/aus 2 + 4 - 8 Wieder)','','X',0),
    ('OEL_MS','oel_ms','Oelstandsgeber Impulsdauer (laenger = weniger Oel)','ms','X',0),
    ('RAW_KAUS','kaus_roh8','Kuehleraustritt roh','-','X/8',0), ('RAW_ECU','ecu_roh8','Steuergeraetetemperatur roh','-','X/8',0),
    ('RAW_BARO','baro_roh8','Umgebungsdruck roh','-','X/8',0), ('ENDST','endstufen','Gestoerte Endstufen (Bit = BMW-Kanal)','','X',0),
    ('GANG','gang','Gang (0 unbekannt)','','X',0),
    ('RATIO','rpm_je_kmh_01','Drehzahl je km/h (zum Einlernen)','','X*0.1',1),
    ('ETHANOL','ethanol_pct','Ethanolanteil Menge','%','X',0),
    ('ETH_GEW','eth_gewinn_pct','Ethanolanteil Zuendung und Ladedruck','%','X',0),
    ('LD_FAKTOR','boost_pct','Ueberdruck Faktor','%','X',0),
    ('TC_SCHL','tc_schlupf_pct','Schlupf','%','X',0),
    ('MODUS','modus','Modus (1 Kennfeld 2, 2 Anti-Lag)','','X',0),
    ('CAN_VSS','vss','CAN Geschwindigkeit','','X',0),
    ('CAN_GEAR','gear','CAN Gang','','X',0),
    ('CAN_EGT','egt','CAN Abgastemperatur','','X',0),
    ('CAN_OILT','oilt','CAN Oeltemperatur','','X',0),
    ('CAN_OILP','oilp','CAN Oeldruck','','X',0),
    ('CAN_ETH','eth','CAN Ethanolanteil','','X',0),
    ('CAN_SWITCH','switch','CAN Schalter','','X',0),
 ('IDLE_DUTY','idle_pm','Leerlaufsteller','%','X*0.1',1), ('FAN_DUTY','fan_pm','Luefter Tastgrad','%','X*0.1',1),
 ('RM_TARGET','rm_ziel','Rev-Match Zieldrehzahl','1/min','X',0), ('RM_ST','rm_st','Rev-Match Zustand (Bits, siehe tune.py)','-','X',0),
 ('RM_GANG','rm_gang','Rev-Match Gang (Bit 0-3)','-','X',0), ('RM_NM','rm_dnm','Rev-Match Zuschlag','Nm','X',0)
]
BITS = [('lam1_fault',0,'ERR_L1_SPI','Lambda 1: Baustein antwortet nicht'), ('lam1_fault',1,'ERR_L1_DIAG','Lambda 1: Leitungsfehler'), ('lam1_fault',2,'ERR_L1_HEAT','Lambda 1: Heizung'), ('lam1_fault',3,'ERR_L1_OFS','Lambda 1: Offset'), ('lam1_fault',4,'ERR_L1_IDENT','Lambda 1: anderer Baustein als gewaehlt'), ('lam2_fault',0,'ERR_L2_SPI','Lambda 2: Baustein antwortet nicht'), ('lam2_fault',1,'ERR_L2_DIAG','Lambda 2: Leitungsfehler'), ('lam2_fault',2,'ERR_L2_HEAT','Lambda 2: Heizung'), ('lam2_fault',3,'ERR_L2_OFS','Lambda 2: Offset'), ('lam2_fault',4,'ERR_L2_IDENT','Lambda 2: anderer Baustein als gewaehlt'), ('knk_fault',0,'ERR_KNK','Klopfsensor'),
        ('etc_fault',0,'ERR_PEDAL','E-Gas: Pedalgeber'), ('etc_fault',1,'ERR_ETPS','E-Gas: Klappenpotis'),
        ('etc_fault',2,'ERR_TRACK','E-Gas: Klappe folgt nicht'), ('etc_fault',3,'ERR_ECFG','E-Gas: Einstellungen'),
        ('etc_state',0,'ST_BRAKE','Bremse'), ('etc_state',1,'ST_ETC','E-Gas-Endstufe frei'),
        ('vvt1_state',0,'ERR_V1_SIG','VANOS Einlass: Signal fehlt'), ('vvt1_state',1,'ERR_V1_RNG','VANOS Einlass: Bereich'), ('vvt1_state',2,'ERR_V1_TRK','VANOS Einlass: folgt nicht'), ('vvt1_state',7,'ST_V1_REF','VANOS Einlass: Ruhelage bekannt'),
        ('vvt2_state',0,'ERR_V2_SIG','VANOS Auslass: Signal fehlt'), ('vvt2_state',1,'ERR_V2_RNG','VANOS Auslass: Bereich'), ('vvt2_state',2,'ERR_V2_TRK','VANOS Auslass: folgt nicht'), ('vvt2_state',7,'ST_V2_REF','VANOS Auslass: Ruhelage bekannt'),
        ('hfm_fail',0,'ERR_HFM','HFM-Fehler, Ersatzlast aktiv'),
        ('flags',0,'ST_ON','Zuendung ein'), ('flags',1,'ST_PUMP','Pumpe an'), ('flags',2,'ST_LIMIT','Drehzahlbegrenzer'),
        ('flags',3,'ST_DFCO','Schubabschaltung'), ('flags',4,'ST_OCUT','Ueberdruck-Abschaltung'), ('flags',5,'ST_INHIBIT','MU verlangt Abschaltung'),
        ('fault',0,'ERR_CLT','Fehler Kuehlmittelfuehler'), ('fault',1,'ERR_IAT','Fehler Ansaugluftfuehler'), ('fault',2,'ERR_TPS','Fehler Drosselklappe'),
        ('fault',3,'ERR_MAP','Fehler MAP'), ('fault',4,'ERR_VBAT','Fehler Batteriemessung'),
        ('cfg_err',0,'CFG_PUMP','Zuordnung Pumpe ungueltig'), ('cfg_err',1,'CFG_BOOST','Zuordnung Ladedruck ungueltig'),
        ('cfg_err',2,'CFG_FAN','Zuordnung Luefter ungueltig'), ('cfg_err',3,'CFG_SHIFT','Zuordnung Schaltlampe ungueltig'),
        ('cfg_err',4,'CFG_IDLE','Zuordnung Leerlauf ungueltig'), ('cfg_err',6,'CFG_AUX','Zuordnung Thermostat/Schaltausgang ungueltig'), ('cfg_err',7,'CFG_ENGINE','Motorausgaenge gesperrt')]

def frame(a, b, data):
    m = bytes([0xB8, a, b, len(data)]) + bytes(data); x = 0
    for v in m: x ^= v
    return m + bytes([x])
def send(i, title, data):
    return head('ADXCSENDCOMMAND', i, title) + '    <bytestring size="0x%X">%s</bytestring>\n  </ADXCSENDCOMMAND>\n' % (len(data), data.hex().upper())
def listen(i, title, body, off, hdr=None):
    s = head('ADXCLISTENPACKET', i, title, ' flags="0x%08X"' % (1 if hdr else 4))
    s += '    <listentimeout>500</listentimeout>\n    <packetbodylength>%d</packetbodylength>\n' % body
    s += '    <packetoffsetinbody>%d</packetoffsetinbody>\n    <packetsize>%d</packetsize>\n' % (off, body - off)
    if hdr: s += '    <headerstring size="%d">%s</headerstring>\n' % (len(hdr), hdr.hex().upper())
    return s + '  </ADXCLISTENPACKET>\n'

IDENT, REQ = frame(0x12, 0xF1, [0x1A, 0x80]), frame(0x12, 0xF1, [0x21, 0xF0])

def build():
    ids.clear(); out = ''
    for i, f, title, unit, eq, dec in VALUES:
        o, bits, signed = pos[f]
        out += head('ADXVALUE', i, title)
        if signed: out += '    <flags>0x00000001</flags>\n'
        out += '    <parentcmdidhash>%s</parentcmdidhash>\n    <units>%s</units>\n    <packetoffset>0x%X</packetoffset>\n' % (href('REPLY'), escape(unit), o)
        if bits == 16: out += '    <sizeinbits>16</sizeinbits>\n'
        out += '    <digcount>%d</digcount>\n    <outputtype>%d</outputtype>\n' % (max(dec, 1), 3 if dec else 2)
        out += '    <MATH equation="%s">\n      <VAR varID="X" type="native" />\n    </MATH>\n  </ADXVALUE>\n' % eq
    for f, bit, i, title in BITS:
        out += head('ADXBITMASK', i, title)
        out += ('    <parentcmdidhash>%s</parentcmdidhash>\n    <truestring>JA</truestring>\n    <falsestring>nein</falsestring>\n'
                '    <packetoffset>0x%X</packetoffset>\n    <operand>0x%08X</operand>\n    <bitop>AND</bitop>\n    <result>0x%08X</result>\n'
                '  </ADXBITMASK>\n') % (href('REPLY'), pos[f][0], 1 << bit, 1 << bit)
    for i, title, flags, nodes in (('CONNECT', 'Connect', '', ('IDENT', 'IDREPLY', 'pause')),
                                   ('MONITORMACRO', 'Monitor', ' basecmdflags="0x01"', ('REQUEST', 'REPLY', 'pause'))):
        out += head('ADXMACRO', i, title, flags + ' repeatcount="1"')
        out += ''.join('    <NODE commandID="%s" repeatcount="1" />\n' % n for n in nodes) + '  </ADXMACRO>\n'
    out += head('ADXCLISTENSILENCE', 'pause', 'Listen for Silence') + '    <silencelen>5</silencelen>\n    <totaltimeout>0</totaltimeout>\n  </ADXCLISTENSILENCE>\n'
    out += send('IDENT', 'Kennung lesen', IDENT) + listen('IDREPLY', 'Antwort Kennung', len(IDENT) + 18, 0)
    out += send('REQUEST', 'Messwerte anfordern', REQ) + listen('REPLY', 'Messwerte', NLIVE + 7, 6, REQ)
    # Anzeigen
    entries = [v[0] for v in VALUES] + [b[2] for b in BITS]
    out += head('ADXLISTVIEW', 'MAINLIST', 'Alle Werte') + '    <entrycount>%d</entrycount>\n' % len(entries)
    out += ''.join('    <ADXLVENTRY entrytype="0" itemidhash="%s" />\n' % href(e) for e in entries) + '  </ADXLISTVIEW>\n'
    dash = [(0,'RPM',0,0,33,50), (0,'MAP',33,0,66,50), (0,'ADV',66,0,100,50), (1,'TPS',0,50,33,75), (1,'CLT',33,50,66,75), (1,'IAT',66,50,100,75),
            (1,'PW',0,75,33,100), (1,'DUTY',33,75,66,100), (1,'VBAT',66,75,100,100)]
    out += head('ADXDASHBOARD', 'MAINDASH', 'Instrumente') + '    <entrycount>%d</entrycount>\n' % len(dash)
    out += ''.join('    <ADXDGENTRY gaugetype="%d" itemidhash="%s" left="%d" top="%d" right="%d" bottom="%d"%s />\n'
                   % (g, href(i), l, t, r, b, ' arcmax="300"' if g == 0 else '') for g, i, l, t, r, b in dash) + '  </ADXDASHBOARD>\n'
    series = [('RPM','0x0000FF'), ('MAP','0x009600'), ('TPS','0xFF0000'), ('ADV','0xFF8080'), ('PW','0xC8C800'), ('SYNC_LOSS','0x800080')]
    out += head('ADXMONITOR', 'MONITOR1', 'Verlauf')
    out += ''.join('    <%s>0x00%s</%s>\n' % (t, c, t) for t, c in (('mainbkgcolor','FFFFFF'), ('plotbkgcolor','F0F0F0'),
                   ('plotoutlinecolor','000000'), ('titlecolor','000000'), ('timeaxiscolor','000000')))
    out += '    <entrycount>%d</entrycount>\n' % len(series)
    out += ''.join('    <ADXMONSERIES linecolor="%s" axiscolor="%s" itemidhash="%s" />\n' % (c, c, href(i)) for i, c in series) + '  </ADXMONITOR>\n'
    return ('<ADXFORMAT version="1.01">\n  <ADXHEADER>\n    <guid>4d533435-4657-4c4f-4700-000000000001</guid>\n    <flags>0x10000</flags>\n'
            '    <objectcount>%d</objectcount>\n    <userversion>1.0</userversion>\n    <author>DanielF1978.</author>\n'
            '    <desc>MS45.1 eigene Firmware, Live-Werte, K-Line 38400 8E1. Nicht fuer die BMW-Serie. Nicht am Geraet getestet.</desc>\n'
            '    <baud>38400</baud>\n    <parity>2</parity>\n'
            '    <DEFAULTS datasizeinbits="8" sigdigits="2" outputtype="3" baud="0" signed="0" lsbfirst="0" float="0" />\n'
            '    <connectcmd>CONNECT</connectcmd>\n    <monitorcmd>MONITORMACRO</monitorcmd>\n  </ADXHEADER>\n') % len(ids) + out + '</ADXFORMAT>\n'

if __name__ == '__main__':
    s = build(); s.encode('ascii')
    open('MS45FW_Log.adx', 'w', newline='\r\n').write(s)
    print(len(ids), 'Objekte,', NLIVE, 'Byte Live-Block')
