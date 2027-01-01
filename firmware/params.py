"""Ordnung der Kalibrierfelder fuer die Oberflaeche: Gruppe, Nutzerlevel, Name, Einheit, Umrechnung.
Author: DanielF1978
Zeilenformat:  feld|level|Bezeichnung|Einheit|Faktor|Zusatz
  level: 1 Anfaenger (alles, damit der Motor laeuft), 2 Pro, 3 Experte
  Zusatz (mit ; getrennt): text=Zeichenkette   o=Auswahltexte mit ,   off=Versatz   x=Einheit:Faktor (Kennlinie/Achse)
Anzeige = Rohwert * Faktor + Versatz. Fehlt ein Feld hier, erscheint es beim Experten unter "Weitere"."""
import cal, params_help, candef, gpo, erklaerung, grenzen, herkunft

AUS = gpo.AUS
JN = 'o=aus,ein'
SWQ = 'aus,Kupplung,Bremslicht,Bremstest,Analog 1,Analog 2,CAN,immer,Lenkradtasten,Pin'
TANK = {0: 'aus', **{v: k for k, v in candef.GROESSEN.items() if 32 <= v < 50}}      # empfangbare CAN-Werte
_S = ('2 → 1', '3 → 2', '4 → 3', '5 → 4', '6 → 5', '7 → 6', '8 → 7')
RMG = {0: 'keine', 127: 'alle', 126: 'alle außer 2 → 1', **{m: ', '.join(t for i, t in enumerate(_S) if m >> i & 1) for m in range(1, 126)}}
CUT = 'o=-,Kraftstoff,Funken,beides'
OUT = 'o=' + ','.join(AUS)

TEXT = r"""
@Motor|engine|Grunddaten
ncyl|1|Zylinderzahl|
zyl_paar|1|8 oder 12 Zylinder (zwei je Ausgang)|||o=nein,ja
disp_ccm|1|Hubraum|cm³
load_mode|1|Lastquelle|||o=MAP (Speed Density),Alpha-N,HFM
cyl_tdc|1|OT je Zylinder nach OT Zyl. 1|° KW|0.1
ch_inj|1|Einspritzausgang je Zylinder|TPU
ch_ign|1|Zündausgang je Zylinder|TPU
inj_invert|1|Einspritzausgang invertiert|||o=nein,ja
ign_invert|1|Zündausgang invertiert|||o=nein,ja
@Trigger|trigger|Geberrad und Nockengeber
teeth|1|Zähne (Teilungen) je Umdrehung|
missing|1|Fehlende Zähne|
tooth0_btdc|1|Zahn 0 vor OT Zyl. 1|° KW|0.1
crank_rising|1|Kurbelflanke|||o=fallend,steigend
fix_on|1|Fester Zündwinkel (Abblitzen)|||o=aus,ein
fix_adv|1|Fester Zündwinkel|° v.OT|0.1
cam_on|2|Nockenwellengeber|||o=aus,ein
cam_rising|2|Nockenflanke|||o=fallend,steigend
cam_ch|2|Nockeneingang|TPU
cam_angle|2|Winkel der Nockenflanke|° KW|0.1
cam_win|2|Fenster ±|° KW|0.1
inj_seq_angle|2|Sequentiell: Einspritzbeginn|° KW|0.1
@Sensoren|sensor|Grundsensoren
ch_clt|1|Wasserfühler: Kanal|AN
clt_ntc|1|Kennlinie Wasserfühler|°C|1|x=ADC:1
ch_iat|1|Ansaugluftfühler: Kanal|AN
iat_ntc|1|Kennlinie Ansaugluftfühler|°C|1|x=ADC:1
ch_tps|1|Drosselklappenpoti: Kanal|AN
tps_adc0|1|Drosselklappe zu (Rohwert)|ADC
tps_adc100|1|Drosselklappe Vollgas (Rohwert)|ADC
ch_map|1|MAP-Sensor: Kanal|AN
map_kpa0|1|MAP bei 0 V|kPa
map_kpa1023|1|MAP bei 5 V|kPa
ch_vbat|1|Batteriespannung: Kanal|AN
vbat_mv1023|1|Spannung bei Vollausschlag|V|0.001
ch_kl15|1|Klemme 15: Kanal|AN
@Sensoren|sensor|Luftmassenmesser (HFM)
ch_hfm|1|HFM: Kanal|AN
air_ref_mg|1|Luftmasse je Zylinder bei 100 % Füllung|mg
hfm_curve|1|HFM-Kennlinie (Rohwert/4)|kg/h|0.03125
hfm_corr|1|HFM-Korrektur|%
hfm_fb|1|HFM-Ersatzkennfeld (TPS × Drehzahl)|%|1|x=% TPS:1
hfm_ncyl|2|Zylinder an diesem HFM|
hfm_raw_min|2|HFM Fehlergrenze unten|ADC
hfm_raw_max|2|HFM Fehlergrenze oben|ADC
hfm_limp_rpm|2|Drehzahlgrenze bei HFM-Fehler|1/min
@Sensoren|sensor|Saugrohrmodell (mit HFM)
sm_on|2|Saugrohrmodell|||o=aus (nur HFM),nur Anzeige,führt die Füllung
sm_ruhe|2|Kennfeld „Ruhelage“ benutzen|||o=aus,ein
sm_vol|2|Saugrohrvolumen|l|0.01
sm_abgl|3|Abgleich auf den HFM (Stärke)|
sm_area|3|Wirksame Fläche der Drosselklappe|cm²|0.01|x=% DK:0.1
sm_isa|3|Wirksame Fläche Leerlaufsteller offen|cm²|0.01
@Sensoren|sensor|Weitere Fühler
baro_on|2|Höhenkorrektur (Alpha-N)|||o=aus,ein
ch_baro|2|Umgebungsdruck: Kanal|AN
baro_kl|2|Kennlinie Umgebungsdruck|kPa|1|x=ADC:1
ch_kaus|3|Kühleraustritt: Kanal|AN
ch_ecu|3|Steuergerätetemperatur: Kanal|AN
ecu_ntc|3|Kennlinie Steuergerätefühler|°C|1|x=ADC:1
fq_use|3|Frequenzeingang|||o=aus,Ethanol,Geschwindigkeit
fq_ch|3|Frequenzeingang: Kanal|TPU
fq_ppkm|3|Impulse je km|
ch_sw|2|Freie Analogschalter: Kanäle|AN
@Kraftstoff|fuel|Grundkennfelder
ve_ruhe|1|VE Ruhelage (VANOS aus)|%|1|x=kPa:1
ve|1|VE Sollstellung (VANOS aktiv)|%
lam_map|1|Lambda-Sollwert (Drehzahl × Last)|λ|0.005
lam_fuel|1|Lambda-Soll in die Menge einrechnen|||o=nein,ja
@Kraftstoff|fuel|Einspritzdüsen
inj_flow|1|Düsendurchfluss (0 = Einspritzzeit direkt)|cm³/min
req_fuel_us|1|Einspritzzeit bei 100 % VE|ms|0.001
inj_ref_kpa|1|Prüfdruck der Düse|kPa
sys_kpa|1|Kraftstoffdruck im Fahrzeug|kPa
sys_fix|1|Druckregler|||o=am Saugrohr,fester Leistendruck
stoich|1|Stöchiometrisches Verhältnis|:1|0.01
fuel_dens|1|Kraftstoffdichte|g/l
dead_vbat|1|Düsen-Totzeit|ms|0.001|x=V:0.1
inj_angle|1|Einspritzbeginn nach OT|° KW|0.1
@Kraftstoff|fuel|Start und Warmlauf
crank_rpm|1|Anlassen unterhalb|1/min
crank_kf|1|Einspritzzeit beim Anlassen (Kühlwasser × Drehzahl)|ms|0.25|x=°C:1;off2=-50
wue_kf|1|Warmlaufanreicherung (Kühlwasser × Last)|%|1|off=50;x=°C:1;off2=-50;cx=Last % / kPa
ase_clt|1|Nachstartanreicherung|%|1|x=°C:1
ase_ms|1|Dauer Nachstartanreicherung|s|0.001
@Kraftstoff|fuel|Übergang und Schub
tpsdot_thr|1|Beschleunigung: Schwelle|%
ae_us_per_pct|1|Beschleunigungsanreicherung|µs/%
dfco_rpm|1|Schubabschaltung ab|1/min
dfco_tps|1|Schubabschaltung bis Gas|%
wf_on|2|Wandfilm-Modell|||o=aus,ein
wf_x|2|Wandfilm: Anteil an der Wand|%|1|x=°C:1
wf_tau|2|Wandfilm: Verdampfungszeit|s|0.01|x=°C:1
schub_ms10|3|Schub: Verzögerung|s|0.01
schub_fett|3|Nach Schub anfetten|%
schub_fett_ds|3|Nach Schub anfetten: Dauer|s|0.1
schub_clt|3|Schub erst ab Wasser|°C
zyl_ti|2|Mengentrimm je Zylinder|%|0.5
@Kraftstoff|fuel|Zweite Lastquelle
last2|3|Weiteres Lastsignal|||o=aus,MAP,Alpha-N
last2_mix|3|Anteil zweite Lastquelle|%|1|x=1/min:1
ve2|3|Füllung zweite Lastquelle|%
@Zündung|spark|Zündkennfelder
adv|1|Zündwinkel|° v.OT|0.5
adv_clt|1|Korrektur Wassertemperatur|°|0.1|x=°C:1
iat_adv|2|Rücknahme Ansaugluft|°|0.1|x=°C:1
zyl_zw|2|Zündtrimm je Zylinder|°|0.1
mz_n|3|Mehrfachzündung: Zusatzfunken|
mz_rpm|3|Mehrfachzündung bis|1/min
@Zündung|spark|Zündspule und Start
dwell_vbat|1|Ladezeit Zündspule|ms|0.01|x=V:0.1
dwell_min_us|1|Ladezeit Minimum|ms|0.001
dwell_max_us|1|Ladezeit Maximum|ms|0.001
crank_adv|1|Zündwinkel beim Anlassen|° v.OT|0.1
@Leerlauf|idle|Leerlaufregelung
idle_mode|1|Betriebsart|||o=gesteuert,geregelt
idle_target|1|Leerlauf-Solldrehzahl|1/min|1|x=°C:1
idle_duty|1|Vorsteuerung Leerlaufsteller|%|1|x=°C:1
idle_out|1|Ausgang Leerlaufsteller|||OUT
idle_out2|1|Zweiter Ausgang (2 Spulen)|||OUT
idle_freq_hz|1|PWM-Frequenz|Hz
idle_kp|1|Regler P|
idle_ki|1|Regler I|
idle_tps|1|Regeln nur bis Gas|%
idle_min|1|Stellgrenze unten|%
idle_max|1|Stellgrenze oben|%
ll_ub_v10|3|Anhebung bei Batterie unter|V|0.1
ll_ub_n10|3|Anhebung Batterie|1/min|10
ll_fahr_n10|3|Anhebung bei Fahrstufe|1/min|10
ll_cs_n10|2|Anfahrhilfe: Mindestdrehzahl bei getretener Kupplung|1/min|10
ll_cs_s|2|Anfahrhilfe: erlaubt nach dem Start ab|s
ll_cs_vss|2|Anfahrhilfe: bis Geschwindigkeit|km/h
ll_zw_p|3|Zündungsregler|°|0.1
ll_zw_max|3|Zündungsregler Grenze|°|0.1
ll_res|3|Momentenreserve|°|0.1
ll_res_luft|3|Reserve: Mehrluft|%
ll_dash|3|Schubluft (Dashpot)|%
ll_dash_ds|3|Dashpot Abbau|s|0.1
ll_lern|3|Vorsteuerung lernen|||o=nein,ja
ll_step|3|Schrittmotor: Ausgänge|
ll_step_n|3|Schrittmotor: Schritte / 2|
@Grenzen|limit|Drehzahlgrenzen
rev_limit|1|Drehzahlbegrenzer|1/min
rev_hyst|1|Hysterese|1/min
rev_cut|1|Art der Abschaltung|||CUT
rev_window|2|Weiches Fenster darunter|1/min
rev_kalt|2|Grenze bei kaltem Motor|1/min|1|x=°C:1
rev_gang|3|Grenze je Gang|1/min|100
rev_gang78|3|Grenze Gang 7 und 8|1/min|100
vmax|3|Höchstgeschwindigkeit|km/h
@Nebenaggregate|fan|Kraftstoffpumpe
fp_out|1|Ausgang|||OUT
fp_pwm|1|Ansteuerung|||o=ein/aus,PWM
fp_freq_hz|1|PWM-Frequenz|Hz
fp_prime_ms|1|Vorlauf nach Zündung ein|s|0.001
fp_duty|1|Tastgrad über Saugrohrdruck|%|1|x=kPa:1
@Nebenaggregate|fan|Lüfter
fan_out|1|Ausgang|||OUT
fan_mode|1|Ansteuerung|||o=Relais,PWM
fan_on_c|1|Lüfter ein|°C
fan_off_c|1|Lüfter aus|°C
fan_freq_hz|1|PWM-Frequenz|Hz
fan_duty|1|Tastgrad über Wassertemperatur|%|1|x=°C:1
fan_fail|1|Tastgrad bei defektem Fühler|%
@Nebenaggregate|fan|E-Thermostat, Schaltlampe, freie Schaltausgänge
th_out|2|E-Thermostat: Ausgang|||OUT
th_target|2|Solltemperatur|°C|1|x=% Last:1
th_gain|2|Verstärkung|%/°
th_max|2|Maximaler Tastgrad|%
th_fail|2|Tastgrad bei Fühlerfehler|%
shift_out|2|Schaltlampe: Ausgang|||OUT
shift_rpm|2|Schaltlampe ab|1/min
tacho_out|2|Drehzahlmesser: Ausgang|||OUT
tacho_ppr|2|Impulse je Umdrehung|
aux|2|Freie Schaltausgänge (Klappe, Saugrohr)|
sw_aux|2|Schalter freie Ausgänge|
gpo|2|Frei programmierbare Ausgänge|
@E-Gas|etc|Pedal und Klappe
etc_on|1|E-Gas|||o=Gaszug,E-Gas
etc_pedal|1|Fahrpedal → Drosselklappe|%|1|x=% Pedal:1
ch_tps2|1|Klappenpoti 2: Kanal|AN
tps2_adc0|1|Poti 2 zu|ADC
tps2_adc100|1|Poti 2 Vollgas|ADC
ch_pps1|1|Pedalgeber 1: Kanal|AN
ch_pps2|1|Pedalgeber 2: Kanal|AN
pps1_adc0|1|Pedal 1 losgelassen|ADC
pps1_adc100|1|Pedal 1 Vollgas|ADC
pps2_adc0|1|Pedal 2 losgelassen|ADC
pps2_adc100|1|Pedal 2 Vollgas|ADC
etc_idle_pct|1|Klappe bei Leerlaufregler 100 %|%
etc_max_tps|1|Größte Öffnung|%
etc_limp_rpm|1|Drehzahlgrenze bei E-Gas-Fehler|1/min
@E-Gas|etc|Klappenregler
etc_p|1|P-Anteil|%|0.1|x=% Abw.:0.1
etc_i|1|I-Anteil (je 5 ms)|%|0.1|x=% Abw.:0.1
etc_d|1|D-Anteil|%|0.1|x=% Abw.:0.1
etc_max_duty|1|Maximaler Tastgrad|%
etc_hold_duty|1|Haltetastgrad|%
etc_dir_inv|1|Motorrichtung invertiert|||o=nein,ja
etc_brake_inv|1|Bremssignal invertiert|||o=nein,ja
dk_lern|3|Nullpunkt und Feder bei Zündung ein prüfen|||o=aus,ein
@E-Gas|etc|Zwischengas beim Runterschalten (Rev-Match)
rm_on|1|Rev-Match|||o=aus,ein,nur mit Tempomatschalter,nur mitlesen
rm_trig|1|Auslösen durch|||RMT
rm_gaenge|1|Erlaubte Schaltungen|||RMG
rm_nm|2|Zuschlag beim Hochdrehen|Nm
rm_halt|3|Zuschlag kurz vor dem Ziel|Nm
rm_reserve|3|Reserve für die Überwachung|Nm
rm_nmax|2|Höchste Zieldrehzahl|1/min
rm_nmin|3|Drehzahl mindestens|1/min|10
rm_vmin|2|Tempo von|km/h
rm_vmax|2|Tempo bis|km/h
rm_clt|2|Wassertemperatur mindestens|°C
rm_zu|3|Gaspedal gilt als losgelassen bis|%|0.1
rm_tipp|3|Gaspedal gilt als angetippt ab|%|0.1
rm_t_tipp|3|Längstes Antippen|s|0.01
rm_t_kuppl|3|Zeit zum Auslösen nach dem Kuppeln|s|0.01
rm_t_bremse|3|Wartezeit mit Bremse|s|0.01
rm_t_max|3|Längster Gasstoß|s|0.01
rm_t_vor|3|Vorausrechnen|s|0.01
rm_t_nach|3|Nachlauf|s|0.01
rm_t_pruef|3|Kupplungsprüfung nach|s|0.01
rm_n_pruef|3|Kupplungsprüfung: Mindestanstieg|1/min|10
rm_band|3|Umschalten vor dem Ziel|1/min
rm_ueber|3|Zuschlag aus über dem Ziel|1/min
@Lambda|lambda|Breitband vor Kat
lam_on|2|Breitbandsonden|||o=aus,Bank 1,beide Bänke
lam_ctl|2|Lambdaregelung|||o=aus,ein
lam_src|2|Lambdaquelle|||o=LSU 4.2 mit CJ120 (Serie),Regler 0–5 V,Sprungsonde,CAN,LSU 4.2 mit CJ125
lam_v0|2|Analog: Lambda bei 0 V|λ|0.001
lam_v5|2|Analog: Lambda bei 5 V|λ|0.001
lam_limit_pct|2|Größte Korrektur|%
lam_ki|2|Regler I|‰/s
lam_min_clt|2|Regeln ab Wasser|°C
lam_pre_s|3|Vorheizen|s
ch_lam|3|Sondensignal: Kanäle|AN
ch_ri|3|Sonden-Ri: Kanäle|AN
lam_heat_out|3|Heizungsausgänge|||OUT
lam_bank2|3|Zylinder auf Bank 2 (Bitmaske)|
lam_ri_ofs|3|Ri Offset|
lam_ri_target|3|Ri Sollwert|Ω
lam_ri_ready|3|Ri betriebsbereit|Ω
lam_curve|3|Kennlinie LSU 4.2|λ|0.0009765625|x=ADC:1
@Lambda|lambda|Adaption und Nachkat
la_on|3|Gemischadaption|||o=aus,ein
la_max|3|Größte Adaption|%
la_last|3|Grenze Leerlauf/Teillast|% Last
la_clt|3|Adaption ab Wasser|°C
nk_on|3|Nachkatsonden|||o=aus,Bank 1,beide
nk_ctl|3|Vorkat-Sollwert trimmen|||o=nein,ja
ch_nk|3|Nachkat: Kanäle|AN
nk_heat_out|3|Nachkat: Heizung|||OUT
nk_pre_s|3|Vorheizen|s
nk_limit|3|Größter Trim|λ|0.001
nk_heat_mv|3|Heizspannung|V|0.001
nk_target_mv|3|Sollspannung|mV
@Klopfen|knock|Klopfregelung
knk_on|2|Klopfregelung|||o=aus,ein
knk_gain|2|Verstärkung (Code 0–63)||1|x=1/min:1
knk_int|2|Integrationszeit (Code 0–31)||1|x=1/min:1
knk_thr|2|Klopfschwelle|%|1|x=1/min:1
knk_kf|2|Klopfschwelle: Quelle|||o=Kennlinie,Kennfeld
knk_thr_kf|2|Klopfschwelle (Drehzahl × Last)|%|2
knk_zyl|2|Klopfschwelle: Korrektur je Zylinder|%
knk_gp|2|Grundpegel: Verfahren|||o=einfach,wie Serie
knk_gp_n|3|Grundpegel wie Serie: Tempo|n/256
knk_gp_dyn|3|Grundpegel wie Serie: Tempo im schnellen Wechsel|n/256
knk_nachf|3|Grundpegel einfach: folgt auch bei Klopfen|n/256
knk_step|2|Rücknahme je Klopfen|°|0.1
knk_max|2|Größte Rücknahme|°|0.1
knk_recover|2|Ruhige Fenster je 0,1°|
knk_fail|2|Rücknahme bei Sensorfehler|°|0.1
knk_min_rpm|2|Aktiv ab Drehzahl|1/min
knk_min_clt|2|Aktiv ab Wasser|°C
knk_min_load|2|Aktiv ab Last|%
knk_min_level|2|Mindestpegel|
knk_start|3|Fensterbeginn nach OT|° KW|0.1
knk_len|3|Fensterlänge|° KW|0.1
knk_win|3|Messfenster: Quelle|||o=feste Werte,über der Drehzahl
knk_win_a|3|Fensterbeginn über der Drehzahl|° KW|0.1|x=1/min:1
knk_win_l|3|Fensterlänge über der Drehzahl|° KW|0.1|x=1/min:1
knk_dyn_last|3|Schneller Lastwechsel ab|%
knk_dyn_tps|3|Schneller Gaswechsel ab|%
knk_dyn_ms10|3|Lastwechsel: Dauer|ms|10
knk_dyn_n|3|Schneller Wechsel ab Drehzahländerung|1/min je s|1|x=1/min:1
knk_dyn_l|3|Schneller Wechsel ab Lastanstieg je Zündung|%|1|x=1/min:1
knk_dyn_z|3|Schneller Wechsel nach Lastanstieg: Dauer|Zündungen|1|x=1/min:1
knk_dyn_thr|3|Lastwechsel: Zuschlag zur Schwelle|%
gst_on|2|Gasstoß: vorbeugende Rücknahme|||o=aus,ein
gst_zw|2|Gasstoß: Rücknahme (Drehzahl × Last)|°|0.1
gst_gas|3|Gasstoß: ab Klappengeschwindigkeit|% je s|1|x=1/min:1
gst_druck|3|Gasstoß: ab Druckanstieg im Saugrohr|kPa je s|1|x=1/min:1
gst_iat98|3|Gasstoß: Anteil über Ansaugluft bei viel Oktan|%|1|x=°C:1
gst_iat91|3|Gasstoß: Anteil über Ansaugluft bei wenig Oktan|%|1|x=°C:1
gst_v|3|Gasstoß: Anteil über Geschwindigkeit|%|1|x=km/h:1
gst_dly|3|Gasstoß: Verzögerung|Zündungen|1|x=1/min:1
gst_act|3|Gasstoß: volle Wirkung|Zündungen|1|x=1/min:1
gst_inc|3|Gasstoß: Abbau je Zündung|°|0.01|x=1/min:1
gst_wait|3|Gasstoß: Pause danach|Zündungen|1|x=1/min:1
knk_freq|3|Filterfrequenz (Code)|
knk_sensor|3|Sensor je Zylinder|
ch_knk|3|Klopfeingang: Kanal|AN
knk_win_inv|3|Fenstersignal invertiert|||o=nein,ja
kal_on|3|Klopfadaption|||o=aus,grob (3 × 3 Felder),fein (8 × 6 Punkte)
kal_max|3|Größte Adaption|°|0.1
kal_zyl|3|Größte Adaption je Zylinder|°|0.1
ron_on|2|Oktanfaktor|||o=aus,fest,gelernt
ron_start|2|Oktanfaktor: Startwert|%|0.5
ron_last|3|Oktanfaktor: höher lernen ab Last|%
ron_s|3|Oktanfaktor: ruhige Zeit je 1 %|s
ron_tank_l|2|Oktanfaktor: zurücksetzen, wenn der Tankinhalt steigt um mehr als|l
ron_tank_ds|3|Oktanfaktor: so lange muss der Tankinhalt ruhig stehen|s|0.1
sw_ron|2|Oktanfaktor: Schalter zum Zurücksetzen|
@VANOS|vvt|Nockenwellenverstellung
vvt_map_in|2|Soll Einlass|°
vvt_map_ex|2|Soll Auslass|°
vvt_out|2|Ausgänge Einlass / Auslass|||OUT
vvt_ch|2|Nockeneingänge|TPU
vvt_rising|3|Flanke|||o=fallend,steigend
vvt_learn|2|Ruhewinkel lernen|||o=nein,ja
vvt_dir|3|Wirkrichtung (+1 spät / −1 früh)|
vvt_freq_hz|3|PWM-Frequenz|Hz
vvt_ref|3|Ruhewinkel|° KW|0.1
vvt_range|2|Größte Verstellung|° KW|0.1
vvt_hold|2|Haltetastgrad|%|0.1|x=°C:1
vvt_kp|2|Regler P|
vvt_ki|2|Regler I|
vvt_min|3|Tastgrad min|%
vvt_max|3|Tastgrad max|%
vvt_rpm_min|2|Aktiv ab Drehzahl|1/min
vvt_clt_min|2|Aktiv ab Wasser|°C
vvt_mehr|3|Geberrad mit weiteren Zähnen|||o=nein,ja
@Ladedruck|boost|Ladedruckregelung
boost_out|2|Ausgang (Taktventil)|||OUT
boost_target|2|Solldruck|kPa|1|x=1/min:1
boost_base|2|Grundtastgrad|%|1|x=1/min:1
boost_kp|2|Regler P|‰/kPa
boost_ki|2|Regler I|
boost_tps_min|2|Regeln ab Gas|%
boost_duty_max|2|Maximaler Tastgrad|%
boost_freq_hz|2|PWM-Frequenz|Hz
boost_cut_kpa|2|Overboost-Abschaltung ab|kPa
boost_gear|2|Überdruck je Gang (0 = unbekannt)|%
boost_gear78|2|Überdruck Gang 7 und 8|%
@Sport|sport|Schalter
sw_lc|2|Schalter Launch Control|
sw_fs|2|Schalter Flatshift|
sw_pit|2|Schalter Pit Limiter|
sw_map|2|Schalter Kennfeldumschaltung|
sw_tc|2|Schalter Traktionskontrolle aus|
sw_als|2|Schalter Anti-Lag|
@Sport|sport|Launch, Flatshift, Pit
lc_rpm|2|Launch-Drehzahl|1/min
lc_window|2|Launch Fenster|1/min
lc_arm_rpm|2|Scharf unterhalb|1/min
lc_tps_min|2|Launch ab Gas|%
lc_vss_max|2|Launch bis|km/h
lc_enrich|2|Launch Mehrmenge|%
lc_max_ms|2|Launch längstens|s|0.001
lc_adv|2|Launch Zündwinkel max|°|0.1
lc_cut|2|Launch Abschaltart|||CUT
fs_cut|2|Flatshift Abschaltart|||CUT
fs_tps_min|2|Flatshift ab Gas|%
fs_rpm_min|2|Flatshift ab Drehzahl|1/min
fs_drop|2|Grenze unter Schaltdrehzahl|1/min
fs_window|2|Flatshift Fenster|1/min
fs_max_ms|2|Flatshift längstens|s|0.001
fs_adv|2|Flatshift Zündwinkel|°|0.1
pit_rpm|2|Pit Drehzahl|1/min
pit_vss|2|Pit Geschwindigkeit|km/h
pit_window|2|Pit Fenster|1/min
pit_cut|2|Pit Abschaltart|||CUT
@Sport|sport|Kennfeldumschaltung, Gang, Traktion
adv2|2|Zündwinkel Kennfeld 2|° v.OT|0.5
map2_boost|2|Kennfeld 2: Überdruck|%
map2_rev|2|Kennfeld 2: Drehzahlgrenze|1/min
gear_rpm|2|Drehzahl je km/h je Gang|1/min|0.1
gear_rpm78|2|Drehzahl je km/h Gang 7 und 8|1/min|0.1
gear_tol|2|Gangerkennung Toleranz|%
tc_on|2|Traktionskontrolle|||o=aus,ein
tc_front|2|Antrieb|||o=Heck,Front
tc_slip|2|Erlaubter Schlupf|%
tc_vss_min|2|Aktiv ab|km/h
tc_ret|2|Zündrücknahme je % Schlupf|°|0.1
tc_ret_max|2|Rücknahme max|°|0.1
tc_cut|2|Funkenschnitt je % Schlupf|%
tc_cut_max|2|Funkenschnitt max|%
@Sport|sport|Anti-Lag
als_tps|2|Gas höchstens|%
als_cut|2|Funkenschnitt|%
als_enrich|2|Mehrmenge|%
als_air|2|Zusatzluft|%
als_adv|2|Zündwinkel|°|0.1
als_rpm_min|2|Drehzahl von|1/min
als_rpm_max|2|Drehzahl bis|1/min
als_max_ms|2|Längstens|s|0.001
als_pause_ms|2|Pause|s|0.001
als_clt_min|2|Wasser mindestens|°C
als_clt_max|2|Wasser höchstens|°C
als_egt_max|2|Abgastemperatur höchstens|°C
@Flex Fuel|flex|Ethanol
ff_src|2|Ethanolsensor|||o=aus,CAN,Analog 1,Analog 2
ff_fac|2|Kraftstoffmenge|%|1|x=% Ethanol:1
ff_adv|2|Mehr Frühzündung bei E100|°|0.1|x=% Last:1
ff_crank|2|Zuschlag Anlassen bei E100|%|1|x=°C:1
ff_wue|2|Zuschlag Warmlauf bei E100|%|1|x=°C:1
ff_boost|2|Überdruck bei E100|%
ff_sub|2|Ersatzwert bei Fehler|% Eth.
ff_adc0|2|Sensor bei 0 %|ADC
ff_adc100|2|Sensor bei 100 %|ADC
@Motorschutz|shield|Gemisch und Öl
lean_on|2|Magerschutz|||o=aus,ein
lean_load|2|ab Last|%
lean_delta|2|Zulässig über Soll|λ|0.01
lean_ms10|2|Verzögerung|s|0.01
lean_rpm|2|ab Drehzahl|1/min
oilp_src|2|Öldruckquelle|||o=aus,Analog,CAN
oilp_min|2|Mindestöldruck|kPa|1|x=1/min:1
oilp_act|2|Reaktion|||o=nur melden,Drehzahlgrenze,Kraftstoff aus
ch_oilp|2|Öldruck: Kanal|AN
oilp_kpa0|2|Druck bei 0 V|kPa
oilp_kpa1023|2|Druck bei 5 V|kPa
oilt_src|2|Öltemperaturquelle|||o=aus,Analog,CAN
ch_oilt|2|Öltemperatur: Kanal|AN
oilt_max|2|Öltemperatur höchstens|°C
prot_rpm|2|Drehzahlgrenze im Schutzbetrieb|1/min
warn_out|2|Warnlampe: Ausgang|||OUT
@Motorschutz|shield|Bauteilschutz und Überwachung
bt_on|3|Abgastemperaturmodell|||o=aus,ein
bt_kf|3|Abgastemperatur|°C|4
bt_max|3|Zulässig|°C
bt_tau_s|3|Zeitkonstante|s
bt_fett|3|Anfettung je 10°|λ|0.001
mon_on|3|Momentenüberwachung|||o=aus,ein
mon_tol|3|Toleranz|%
mon_ds|3|Verzögerung|s|0.1
@Moment|torque|Momentenschätzung
tq_on|3|Momentenschätzung|||o=aus,Kennfeld,Modell aus Luftmasse
tq_req|3|Momentenanforderung|||o=aus,Prozent,Nm
tq_cut|3|Wenn Zündung nicht reicht|||o=nichts,Funken auslassen,Einspritzung ausblenden
tq_max_nm|3|Bezugsmoment|Nm
tq_map|3|Moment bei Grundzündwinkel|%
tq_eff|3|Restmoment über Zündrücknahme|%|1|x=° zurück:0.1
tq_ret_max|3|Rücknahme max|°|0.1
tq_adv_on|3|Spätester Winkel aus Kennfeld|||o=aus,ein
tq_adv_kf|3|Spätester Zündwinkel beim Eingriff|° v.OT|0.25|off=-16
tq_max_ms|3|Längstens|s|0.001
tq_rpm_min|3|Aktiv ab|1/min
tq_eta|3|Indizierter Wirkungsgrad|%|0.2
tq_mbt|3|Optimaler Zündwinkel (MBT)|° v.OT|0.25|off=-16
tq_loss|3|Reibmoment|Nm|0.5
tq_loss_t|3|Reibzuschlag kalt|Nm|1|x=°C:1
tq_lam|3|Moment über Lambda|%|1|x=λ:0.001
@Moment|torque|Momentengeführte Last und Zwischengas
mf_on|3|Momentengeführte Laststeuerung|||o=aus,ein
mf_pedal|3|Pedal → Wunschmoment|%|1|x=% Pedal:1
mf_dk|3|Moment → Drosselklappe|%|1|x=% Moment:1
mf_kp|3|Regler P|
mf_ki|3|Regler I|
mf_max|3|Größtes Moment|%
tq_up_on|2|Zwischengas|||o=aus,Moment in Nm,Zieldrehzahl (VW DSG)
tq_up_nm|2|Höchstes Moment beim Zwischengas|Nm
tq_up_lim|2|Zwischengas: Grenze nach Drehzahl|Nm|1|x=1/min:1
tq_up_tps|2|Zwischengas: Moment → Klappe|%|1|x=% Moment:1
tq_up_pedal|2|Nur bis Fahrpedal|%
tq_up_max_ms|2|Längstens|s|0.001
tq_up_pause_ms|2|Pause|s|0.001
tq_up_rpm_min|2|Drehzahl von|1/min
tq_up_rpm_max|2|Drehzahl bis|1/min
@CAN|can|CAN-Bus
can_on|2|CAN-Bus 0 / 1 ein|||o=aus,ein
can_rate|2|Baudrate Bus 0 / 1|||o=1000,500,250,125
canf|2|Botschaften|
cans|2|Signale|
@Serienfunktionen|car|Tankentlüftung und Sekundärluft
tev_out|3|Tankentlüftung: Ausgang|||OUT
tev_kf|3|Tastgrad Tankentlüftung|%
tev_hz|3|PWM-Frequenz|Hz
tev_max|3|Maximaler Tastgrad|%
tev_auf_s|3|Phase offen|s
tev_zu_s|3|Phase zu|s
tev_clt|3|ab Wasser|°C
tev_iat|3|ab Ansaugluft|°C
sl_pumpe|3|Sekundärluftpumpe: Ausgang|||OUT
sl_ventil|3|Sekundärluftventil: Ausgang|||OUT
sl_zeit|3|Dauer nach Kaltstart|s|1|x=°C:1
sl_last|3|bis Last|%
sl_fett|3|Mehrmenge|%
sl_clt_min|3|Wasser von|°C
sl_clt_max|3|Wasser bis|°C
sl_rpm|3|bis Drehzahl|1/min
kh_s|3|Katheizen: Dauer|s
kh_zw|3|Katheizen: späte Zündung|°|0.1
kh_last|3|bis Last|%
kh_n10|3|Leerlaufanhebung|1/min|10
kh_clt_min|3|Wasser von|°C
kh_clt_max|3|Wasser bis|°C
@Serienfunktionen|car|Klima, Anlasser, Nachlauf, Tempomat
ac_out|3|Klimakompressor: Ausgang|||OUT
ac_gas|3|aus ab Gas|%
ac_n10|3|Leerlaufanhebung|1/min|10
ac_luft|3|Mehrluft|%
ac_luefter|3|Lüfter mindestens|%
ac_clt|3|aus ab Wasser|°C
ac_rpm_min|3|Drehzahl von|1/min
ac_rpm_max|3|Drehzahl bis|1/min
eb_out|3|E-Box-Lüfter: Ausgang|||OUT
eb_ein|3|E-Box-Lüfter ein ab|°C
kk_out|3|Kühlerluftklappe: Ausgang|||OUT
kk_inv|3|Klappe invertiert|||o=nein,ja
kk_clt|3|Klappe bei|°C
nl_s|3|Lüfternachlauf|s
nl_clt|3|Nachlauf ab Wasser|°C
st_on|3|Anlasser|||o=aus,solange betätigt,Startautomatik
st_kuppl|3|Kupplung nötig|||o=nein,ja
st_max_s|3|Längstens|s
st_pause_s|3|Pause|s
st_rpm|3|Motor läuft ab|1/min
wfs_on|3|Wegfahrsperre|||o=aus,ein
sw_neu|3|Schalter Klima, Start, Freigabe, Tempomat|
gra_on|3|Tempomat|||o=aus,ein
gra_vmin|3|ab|km/h
gra_vmax|3|bis|km/h
gra_kp|3|Regler P|
gra_ki|3|Regler I|
gra_max|3|Größte Klappe|%
led_kalt|3|M3-Kombi: LEDs über Öltemperatur||1|x=°C:1
led_n|3|M3-Kombi: LEDs über Drehzahl||1|x=1/min:1
bsd_on|3|Lichtmaschine BSD|||o=aus,ein
bsd_ug|3|Generator-Sollspannung|V|0.1|x=°C:1
bsd_lr|3|Lastaufnahme (0–3)|
mfl_on|3|Lenkradtasten|||o=aus,ein
ol_on|3|Ölstandsgeber|||o=aus,high,low
@Diagnose|diag|OBD-Lesegerät
obd_on|2|OBD-Dienste|||o=aus,ein
vin|2|Fahrgestell-Nr.|||text
@Diagnose|diag|Diagnose und Fahrbarkeit
aus_on|3|Aussetzererkennung|||o=aus,ein
aus_rate|3|Grenze|‰
aus_cut|3|Zylinder abschalten|||o=nein,ja
aus_thr|3|Schwelle Laufunruhe|‰|1|x=1/min:1
aus_tank_ch|3|Tankinhalt: CAN-Wert|||TANK
aus_tank_min|3|Leerer Tank: Aussetzererkennung pausiert unter|wie CAN
swe_on|3|Schlechtwegerkennung|||o=aus,ein
swe_n|3|Schlechtweg ab unruhigen Zündungen|je 100
kat_on|3|Katalysatorüberwachung|||o=aus,ein
kat_stim|3|Zwangsanregung|λ|0.001
kat_mv|3|Zulässige Schwankung|mV
diag|3|Plausibilitäten (Bitmaske)|
wd_s10|3|Thermostatprüfung nach|s|10
wd_clt|3|Mindesttemperatur|°C
mil_out|3|Motorkontrollleuchte: Ausgang|||OUT
mil_maske|3|Leuchte je Fehlernummer (Bitmaske)|
ar_p|3|Antiruckel|°|0.1
ar_max|3|Antiruckel max|°|0.1
ls_ret|3|Lastschlagdämpfung|°|0.1
ls_ms10|3|Dauer|s|0.01
@Diagnose|diag|Erkennung vertauschter Lambdasonden
lt_on|3|Aktiver Test je Fahrt|||o=aus,ein
lt_amp|3|Verstellung je Bank|%
lt_ds|3|Halbperiode|s|0.1
"""

ENUM_FELD = {
    'src': SWQ.split(','), 'dir': ['aus', 'senden', 'empfangen'], 'out': AUS,
    'fmt': list(candef.FORMATE), 'chan': {v: k for k, v in candef.GROESSEN.items()},
    'var1': {0: '-', **{v: k for k, v in gpo.VAR.items()}},
    'var2': {0: '-', **{v: k for k, v in gpo.VAR.items()}},
    'dvar': {0: '-', **{v: k for k, v in gpo.VAR.items()}},
}


def _kind(name, t):
    if hasattr(t, '_fields_'):
        f = [n for n, _ in t._fields_]
        if f == ['x', 'y']:
            return 'curve'
        if f == ['rpm', 'load', 'v']:
            return 'map'
        return 'struct'
    if hasattr(t, '_length_'):
        if hasattr(t._type_, '_fields_'):
            return 'struct'
        return 'curve1' if t._length_ > 16 else 'array'
    return 'scalar'


def schema():
    """Liste der Parameter in Anzeigereihenfolge."""
    types = dict(cal.Cfg._fields_)
    out, seen, grp = [], set(), ('Weitere', 'engine', '')
    for line in TEXT.strip().split('\n'):
        if line.startswith('@'):
            grp = line[1:].split('|')
            continue
        c = line.split('|')
        c += [''] * (7 - len(c))
        name, level, label, unit, fac = c[:5]
        if name not in types:
            continue
        p = dict(name=name, level=int(level), label=label, unit=unit, f=float(fac or 1), off=0, group=grp[0], icon=grp[1],
                 sub=grp[2], kind=_kind(name, types[name]))
        for z in ';'.join(x for x in c[5:] if x).split(';'):
            if z == 'OUT': z = OUT
            if z == 'CUT': z = CUT
            if z == 'TANK': p['enum'] = TANK
            elif z == 'RMT': p['enum'] = {1: 'Bremse', 2: 'Gas antippen', 3: 'Bremse oder Gas antippen'}
            elif z == 'RMG': p['enum'] = RMG
            elif z == 'text': p['kind'] = 'text'
            elif z.startswith('o='): p['enum'] = z[2:].split(',')
            elif z.startswith('off='): p['off'] = float(z[4:])
            elif z.startswith('off2='): p['xoff'] = float(z[5:])
            elif z.startswith('cx='): p['cunit'] = z[3:]
            elif z.startswith('x='):
                u, k = z[2:].rsplit(':', 1); p['xunit'] = u; p['xf'] = float(k)
        out.append(p); seen.add(name)
    for name, t in cal.Cfg._fields_:
        if name not in seen:
            out.append(dict(name=name, level=3, label=name, unit='', f=1, off=0, group='Weitere', icon='engine', sub='Ohne Zuordnung', kind=_kind(name, t)))
    for p in out:
        n = p['name']
        p['help'] = erklaerung.text(n, params_help.HELP.get(n, {}).get('t', ''))
        if n in grenzen.GRENZEN: p['lim'] = grenzen.GRENZEN[n]
        if n in grenzen.START: p['start'] = 1
        p['her'], p['wie'] = herkunft.von(n)
    return out
