"""Aus den Feldkommentaren in engine.h erzeugt (gen_help.py)."""
HELP = {
 "tooth0_btdc": {
  "t": "Zahn 0 (erster nach der Luecke) vor OT Zyl 1, 0,1 Grad",
  "s": ""
 },
 "load_mode": {
  "t": "LM_MAP Speed Density, LM_ALPHAN Alpha-N (TPS), LM_HFM Luftmassenmesser",
  "s": ""
 },
 "fix_on": {
  "t": "1 = fester Zuendwinkel (Grundeinstellung mit der Zuendlichtpistole)",
  "s": ""
 },
 "fix_adv": {
  "t": "0,1 Grad vor OT",
  "s": ""
 },
 "req_fuel_us": {
  "t": "Einspritzzeit je Zylinder und Arbeitsspiel bei VE 100 %, 100 kPa, 20 Grad",
  "s": ""
 },
 "inj_angle": {
  "t": "Einspritzbeginn nach OT der Gruppe, 0,1 Grad",
  "s": ""
 },
 "rev_limit": {
  "t": "",
  "s": ""
 },
 "rev_hyst": {
  "t": "",
  "s": ""
 },
 "crank_rpm": {
  "t": "darunter gilt Anlassen",
  "s": ""
 },
 "crank_adv": {
  "t": "fester Zuendwinkel beim Anlassen, 0,1 Grad vor OT",
  "s": ""
 },
 "dwell_min_us": {
  "t": "",
  "s": ""
 },
 "dwell_max_us": {
  "t": "",
  "s": ""
 },
 "dfco_rpm": {
  "t": "Schubabschaltung",
  "s": ""
 },
 "dfco_tps": {
  "t": "Schubabschaltung",
  "s": ""
 },
 "tpsdot_thr": {
  "t": "Beschleunigungsanreicherung",
  "s": ""
 },
 "ae_us_per_pct": {
  "t": "Beschleunigungsanreicherung",
  "s": ""
 },
 "ase_ms": {
  "t": "Dauer Nachstartanreicherung",
  "s": ""
 },
 "dwell_vbat": {
  "t": "mV/100 -> us/10",
  "s": ""
 },
 "dead_vbat": {
  "t": "mV/100 -> us",
  "s": ""
 },
 "wue_kf": {
  "t": "Warmlauf-Menge in Prozent ueber Last und Kuehlwassertemperatur",
  "s": ""
 },
 "ase_clt": {
  "t": "Grad C -> Zuschlag Prozent",
  "s": ""
 },
 "crank_kf": {
  "t": "Einspritzzeit beim Anlassen ueber Drehzahl und Kuehlwassertemperatur, Schritt 0,25 ms",
  "s": ""
 },
 "adv_clt": {
  "t": "Grad C -> Korrektur 0,1 Grad",
  "s": ""
 },
 "ve": {
  "t": "Prozent",
  "s": ""
 },
 "adv": {
  "t": "0,5 Grad vor OT",
  "s": ""
 },
 "teeth": {
  "t": "",
  "s": "Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...). teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3."
 },
 "missing": {
  "t": "",
  "s": "Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...). teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3."
 },
 "crank_rising": {
  "t": "1 = steigende Flanke, 0 = fallende; tooth0_btdc gilt fuer diese",
  "s": "Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...). teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3."
 },
 "inj_invert": {
  "t": "0 = Ausgang aktiv high",
  "s": "Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...). teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3."
 },
 "ign_invert": {
  "t": "0 = Ausgang aktiv high",
  "s": "Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...). teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3."
 },
 "ch_clt": {
  "t": "",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "ch_iat": {
  "t": "",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "ch_tps": {
  "t": "",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "ch_map": {
  "t": "",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "ch_vbat": {
  "t": "",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "tps_adc0": {
  "t": "Poti zu / Vollgas",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "tps_adc100": {
  "t": "Poti zu / Vollgas",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "map_kpa0": {
  "t": "kPa bei 0 V und 5 V",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "map_kpa1023": {
  "t": "kPa bei 0 V und 5 V",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "vbat_mv1023": {
  "t": "Batteriespannung bei Vollausschlag",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "clt_ntc": {
  "t": "ADC-Wert (10 Bit) -> Grad C",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "iat_ntc": {
  "t": "ADC-Wert (10 Bit) -> Grad C",
  "s": "Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B)"
 },
 "ncyl": {
  "t": "1..6",
  "s": "Zylinder. cyl_tdc = OT je Zylinder in 0,1 Grad nach OT Zyl 1. 0..7199 (ueber 720 Grad) fuer sequentiellen Betrieb, 0..3599 (z.B. Doppelbelegung eines Ausgangs) sperrt ihn. Ohne Nockengeber zuendet und spritzt jeder Zylinder jede Umdrehung (Wasted Spark, halbe Menge)."
 },
 "cyl_tdc": {
  "t": "0..7199",
  "s": "Zylinder. cyl_tdc = OT je Zylinder in 0,1 Grad nach OT Zyl 1. 0..7199 (ueber 720 Grad) fuer sequentiellen Betrieb, 0..3599 (z.B. Doppelbelegung eines Ausgangs) sperrt ihn. Ohne Nockengeber zuendet und spritzt jeder Zylinder jede Umdrehung (Wasted Spark, halbe Menge)."
 },
 "ch_inj": {
  "t": "TPU-Kanal 0..5 (BMW: Zyl 1,5,3,6,2,4)",
  "s": "Zylinder. cyl_tdc = OT je Zylinder in 0,1 Grad nach OT Zyl 1. 0..7199 (ueber 720 Grad) fuer sequentiellen Betrieb, 0..3599 (z.B. Doppelbelegung eines Ausgangs) sperrt ihn. Ohne Nockengeber zuendet und spritzt jeder Zylinder jede Umdrehung (Wasted Spark, halbe Menge)."
 },
 "ch_ign": {
  "t": "TPU-Kanal 0..5 (BMW: Zyl 1,5,3,6,2,4)",
  "s": "Zylinder. cyl_tdc = OT je Zylinder in 0,1 Grad nach OT Zyl 1. 0..7199 (ueber 720 Grad) fuer sequentiellen Betrieb, 0..3599 (z.B. Doppelbelegung eines Ausgangs) sperrt ihn. Ohne Nockengeber zuendet und spritzt jeder Zylinder jede Umdrehung (Wasted Spark, halbe Menge)."
 },
 "ch_kl15": {
  "t": "",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "fp_out": {
  "t": "Ausgang (OUT_...), Serie: OUT_X4_10",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "fp_pwm": {
  "t": "0 = ein/aus, 1 = PWM (nur PWM-faehige Ausgaenge)",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "fp_freq_hz": {
  "t": "PWM-Frequenz 1..1000 Hz",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "fp_prime_ms": {
  "t": "Vorlauf nach Zuendung ein",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "fp_duty": {
  "t": "MAP kPa -> Tastgrad Prozent (100 = dauernd ein)",
  "s": "Klemme 15 und Kraftstoffpumpe"
 },
 "boost_out": {
  "t": "Ausgang, Prozent, Prozent",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_tps_min": {
  "t": "Ausgang, Prozent, Prozent",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_duty_max": {
  "t": "Ausgang, Prozent, Prozent",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_freq_hz": {
  "t": "",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_cut_kpa": {
  "t": "Kraftstoffabschaltung ab diesem MAP, 0 = keine",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_kp": {
  "t": "Promille je kPa bzw. je kPa und s",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_ki": {
  "t": "Promille je kPa bzw. je kPa und s",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_target": {
  "t": "1/min -> kPa",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "boost_base": {
  "t": "1/min -> Tastgrad Prozent",
  "s": "Ladedruck (boost_out 0 = aus)"
 },
 "idle_out": {
  "t": "2. Ausgang: gleicher Tastgrad (2-Spulen-Steller)",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_out2": {
  "t": "2. Ausgang: gleicher Tastgrad (2-Spulen-Steller)",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_mode": {
  "t": "0 = gesteuert, 1 = auf Solldrehzahl geregelt",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_freq_hz": {
  "t": "",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_duty": {
  "t": "Grad C -> Prozent (Vorsteuerung)",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_target": {
  "t": "Grad C -> 1/min",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_kp": {
  "t": "Promille je 100/min bzw. je 100/min und s",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_ki": {
  "t": "Promille je 100/min bzw. je 100/min und s",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_tps": {
  "t": "nur regeln, wenn Gas hoechstens so weit offen, Prozent",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_min": {
  "t": "Grenzen beim Regeln, Prozent",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "idle_max": {
  "t": "Grenzen beim Regeln, Prozent",
  "s": "Leerlaufsteller: mehr Tastgrad = mehr Luft"
 },
 "fan_out": {
  "t": "",
  "s": "Luefter"
 },
 "fan_mode": {
  "t": "0 = Relais ein/aus, 1 = PWM",
  "s": "Luefter"
 },
 "fan_on_c": {
  "t": "",
  "s": "Luefter"
 },
 "fan_off_c": {
  "t": "",
  "s": "Luefter"
 },
 "fan_freq_hz": {
  "t": "",
  "s": "Luefter"
 },
 "fan_duty": {
  "t": "Grad C -> Prozent, nur bei PWM",
  "s": "Luefter"
 },
 "fan_fail": {
  "t": "Tastgrad Prozent bei defektem Kuehlmittelfuehler, nur PWM",
  "s": "Luefter"
 },
 "shift_out": {
  "t": "",
  "s": "Luefter"
 },
 "shift_rpm": {
  "t": "",
  "s": "Luefter"
 },
 "etc_on": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_dir_inv": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_brake_inv": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_max_duty": {
  "t": "Prozent",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_hold_duty": {
  "t": "Prozent",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_idle_pct": {
  "t": "Klappe in % bei Leerlaufregler 100 %",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_max_tps": {
  "t": "groesste Oeffnung in %",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "ch_tps2": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "ch_pps1": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "ch_pps2": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "tps2_adc0": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "tps2_adc100": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "pps1_adc0": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "pps1_adc100": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "pps2_adc0": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "pps2_adc100": {
  "t": "",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_limp_rpm": {
  "t": "Drehzahlgrenze bei E-Gas-Fehler",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_pedal": {
  "t": "Pedal % -> Klappe %",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_p": {
  "t": "Abweichung 0,1 % -> Tastgrad 0,1 % (I: je 5 ms)",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_i": {
  "t": "Abweichung 0,1 % -> Tastgrad 0,1 % (I: je 5 ms)",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "etc_d": {
  "t": "Abweichung 0,1 % -> Tastgrad 0,1 % (I: je 5 ms)",
  "s": "E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig."
 },
 "lam_on": {
  "t": "lam_ctl 1 = Gemisch nachregeln",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_ctl": {
  "t": "lam_ctl 1 = Gemisch nachregeln",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "ch_lam": {
  "t": "Kanaele wie ch_tps",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "ch_ri": {
  "t": "Kanaele wie ch_tps",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_heat_out": {
  "t": "Heizungsausgang OUT_..., 0 = keiner",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_bank2": {
  "t": "Bit je Zylinder (Bit 0 = Zyl 1): gehoert zu Bank 2",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_ri_ofs": {
  "t": "Offset (4x Wandlerwert), Ohm, Ohm",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_ri_target": {
  "t": "Offset (4x Wandlerwert), Ohm, Ohm",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_ri_ready": {
  "t": "Offset (4x Wandlerwert), Ohm, Ohm",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_pre_s": {
  "t": "Vorheizen mit 2 V, Sekunden",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_limit_pct": {
  "t": "groesste Korrektur %, Promille je s bei 0,01 Lambda",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_ki": {
  "t": "groesste Korrektur %, Promille je s bei 0,01 Lambda",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_min_clt": {
  "t": "",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_map": {
  "t": "Lambda-Sollwert ueber Drehzahl x Last, Rohwert = Lambda * 200",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "lam_curve": {
  "t": "Wandlerwert -> Lambda * 1024",
  "s": "Breitband (CJ120, CJ125), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke"
 },
 "knk_on": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_win_inv": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "ch_knk": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_sensor": {
  "t": "Sensor 0/1 je Zylinder",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_freq": {
  "t": "Bandpass-Code 0..63 (42 = 7,27 kHz)",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_gain": {
  "t": "1/min -> Verstaerkungscode 0..63",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_int": {
  "t": "1/min -> Integrationscode 0..31",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_thr": {
  "t": "1/min -> Schwelle in % des Grundpegels",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_start": {
  "t": "Fenster nach OT, 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_len": {
  "t": "Fenster nach OT, 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_min_rpm": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_min_clt": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_min_load": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_min_level": {
  "t": "",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_step": {
  "t": "0,1 Grad; 0,1 Grad; ruhige Fenster je 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_max": {
  "t": "0,1 Grad; 0,1 Grad; ruhige Fenster je 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_recover": {
  "t": "0,1 Grad; 0,1 Grad; ruhige Fenster je 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "knk_fail": {
  "t": "Ruecknahme bei Sensorfehler, 0,1 Grad",
  "s": "Klopfen, knk_on 0 = aus"
 },
 "cam_on": {
  "t": "",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "cam_rising": {
  "t": "",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "cam_ch": {
  "t": "TPU_A: Serie nutzt 10 und 12",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "cam_angle": {
  "t": "0,1 Grad",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "cam_win": {
  "t": "0,1 Grad",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "inj_seq_angle": {
  "t": "sequentiell: Einspritzbeginn nach Zuend-OT, 0..7199",
  "s": "Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen."
 },
 "vvt_out": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_ch": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_rising": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_learn": {
  "t": "1 = Ruhewinkel nach jedem Start lernen",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_dir": {
  "t": "bestromt: Flanke kommt spaeter (+1) / frueher (-1)",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_freq_hz": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_ref": {
  "t": "Ruhewinkel 0..3599; bei learn: 0xFFFF = ohne Pruefung",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_range": {
  "t": "groesste Verstellung, 0,1 Grad",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_hold": {
  "t": "Grad C -> Haltetastgrad in Promille bei 13,5 V",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_kp": {
  "t": "Promille je Grad; Promille je Grad und s",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_ki": {
  "t": "Promille je Grad; Promille je Grad und s",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_min": {
  "t": "Tastgradgrenzen beim Regeln, Prozent",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_max": {
  "t": "Tastgradgrenzen beim Regeln, Prozent",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_rpm_min": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_clt_min": {
  "t": "",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_map_in": {
  "t": "Sollverstellung in Grad ab Ruhelage",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "vvt_map_ex": {
  "t": "Sollverstellung in Grad ab Ruhelage",
  "s": "Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei). vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen). Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad."
 },
 "ch_hfm": {
  "t": "Wandlerkanal, BMW-HFM-Eingang X60003-1 = QADC_B AN56",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_ncyl": {
  "t": "Zylinder, die durch diesen HFM atmen; 0 = ncyl",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_raw_min": {
  "t": "ausserhalb: Sensorfehler",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_raw_max": {
  "t": "ausserhalb: Sensorfehler",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_limp_rpm": {
  "t": "Drehzahlgrenze bei HFM-Fehler",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "air_ref_mg": {
  "t": "Luftmasse je Zylinder und Arbeitsspiel bei 100 % Fuellung",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_curve": {
  "t": "Index Rohwert/4 -> 1/32 kg/h (bis 2047 kg/h)",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_corr": {
  "t": "Korrektur der gemessenen Luftmasse in Prozent",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "hfm_fb": {
  "t": "Ersatz-Fuellung in Prozent bei HFM-Fehler, v[TPS][Drehzahl]",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "can_on": {
  "t": "je Bus: ein; 0..3 = 1000, 500, 250, 125 kbit/s",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "can_rate": {
  "t": "je Bus: ein; 0..3 = 1000, 500, 250, 125 kbit/s",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "canf": {
  "t": "",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "cans": {
  "t": "",
  "s": "Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten dieselben Achsen haben."
 },
 "ch_sw": {
  "t": "freie Analogeingaenge fuer Schalter, Kanal wie ch_tps (nur beim Start)",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "rev_cut": {
  "t": "CUT_FUEL, CUT_SPARK oder beides",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "rev_window": {
  "t": "1/min unter rev_limit, 0 = hart",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "sw_lc": {
  "t": "Schalter Launch, Pit, Flatshift",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "sw_pit": {
  "t": "Schalter Launch, Pit, Flatshift",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "sw_fs": {
  "t": "Schalter Launch, Pit, Flatshift",
  "s": "Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus)."
 },
 "lc_cut": {
  "t": "-, %, km/h, % Mehrmenge",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_tps_min": {
  "t": "-, %, km/h, % Mehrmenge",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_vss_max": {
  "t": "-, %, km/h, % Mehrmenge",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_enrich": {
  "t": "-, %, km/h, % Mehrmenge",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_rpm": {
  "t": "",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_window": {
  "t": "",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_arm_rpm": {
  "t": "",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_max_ms": {
  "t": "",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "lc_adv": {
  "t": "groesster Zuendwinkel dabei, 0,1 Grad",
  "s": "Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt"
 },
 "fs_cut": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_tps_min": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_rpm_min": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_drop": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_window": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_max_ms": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "fs_adv": {
  "t": "",
  "s": "Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop"
 },
 "pit_cut": {
  "t": "",
  "s": "Pit Limiter: Drehzahl und, mit Geschwindigkeit vom CAN, km/h (0 = nur Drehzahl)"
 },
 "pit_vss": {
  "t": "",
  "s": "Pit Limiter: Drehzahl und, mit Geschwindigkeit vom CAN, km/h (0 = nur Drehzahl)"
 },
 "pit_rpm": {
  "t": "",
  "s": "Pit Limiter: Drehzahl und, mit Geschwindigkeit vom CAN, km/h (0 = nur Drehzahl)"
 },
 "pit_window": {
  "t": "",
  "s": "Pit Limiter: Drehzahl und, mit Geschwindigkeit vom CAN, km/h (0 = nur Drehzahl)"
 },
 "sw_map": {
  "t": "",
  "s": "Schalter fuer Kennfeldumschaltung, Traktionskontrolle aus, Anti-Lag"
 },
 "sw_tc": {
  "t": "",
  "s": "Schalter fuer Kennfeldumschaltung, Traktionskontrolle aus, Anti-Lag"
 },
 "sw_als": {
  "t": "",
  "s": "Schalter fuer Kennfeldumschaltung, Traktionskontrolle aus, Anti-Lag"
 },
 "gear_rpm": {
  "t": "",
  "s": "Gang: Drehzahl je km/h mal 10 (0 = Gang unbenutzt); ein Gang ueber CAN hat Vorrang"
 },
 "gear_tol": {
  "t": "zulaessige Abweichung, %",
  "s": "Gang: Drehzahl je km/h mal 10 (0 = Gang unbenutzt); ein Gang ueber CAN hat Vorrang"
 },
 "boost_gear": {
  "t": "Ueberdruck in % je Gang, [0] = unbekannt",
  "s": "Gang: Drehzahl je km/h mal 10 (0 = Gang unbenutzt); ein Gang ueber CAN hat Vorrang"
 },
 "map2_boost": {
  "t": "%",
  "s": "Kennfeldumschaltung: zweites Zuendkennfeld, Ueberdruck und Drehzahlgrenze"
 },
 "map2_rev": {
  "t": "0 = rev_limit",
  "s": "Kennfeldumschaltung: zweites Zuendkennfeld, Ueberdruck und Drehzahlgrenze"
 },
 "adv2": {
  "t": "",
  "s": "Kennfeldumschaltung: zweites Zuendkennfeld, Ueberdruck und Drehzahlgrenze"
 },
 "tc_on": {
  "t": "-, 1 = Frontantrieb, % erlaubt, km/h",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_front": {
  "t": "-, 1 = Frontantrieb, % erlaubt, km/h",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_slip": {
  "t": "-, 1 = Frontantrieb, % erlaubt, km/h",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_vss_min": {
  "t": "-, 1 = Frontantrieb, % erlaubt, km/h",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_ret": {
  "t": "0,1 Grad je %, 0,1 Grad, % Funken je %, %",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_ret_max": {
  "t": "0,1 Grad je %, 0,1 Grad, % Funken je %, %",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_cut": {
  "t": "0,1 Grad je %, 0,1 Grad, % Funken je %, %",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "tc_cut_max": {
  "t": "0,1 Grad je %, 0,1 Grad, % Funken je %, %",
  "s": "Traktionskontrolle aus den Raddrehzahlen (CAN)"
 },
 "ff_src": {
  "t": "FF_..., Ersatz-Ethanolanteil %",
  "s": "Flex Fuel"
 },
 "ff_sub": {
  "t": "FF_..., Ersatz-Ethanolanteil %",
  "s": "Flex Fuel"
 },
 "ff_adc0": {
  "t": "Analogsensor: Wandlerwert bei 0 % und 100 %",
  "s": "Flex Fuel"
 },
 "ff_adc100": {
  "t": "Analogsensor: Wandlerwert bei 0 % und 100 %",
  "s": "Flex Fuel"
 },
 "ff_boost": {
  "t": "Ueberdruck in % bei E100",
  "s": "Flex Fuel"
 },
 "ff_fac": {
  "t": "Ethanol % -> Kraftstoffmenge %",
  "s": "Flex Fuel"
 },
 "ff_crank": {
  "t": "Grad C -> Zuschlag % bei E100",
  "s": "Flex Fuel"
 },
 "ff_wue": {
  "t": "Grad C -> Zuschlag % bei E100",
  "s": "Flex Fuel"
 },
 "ff_adv": {
  "t": "Last -> mehr Fruehzuendung bei E100, 0,1 Grad",
  "s": "Flex Fuel"
 },
 "als_tps": {
  "t": "Gas hoechstens %, % Funken, % Menge, % Leerlaufweg",
  "s": "Anti-Lag"
 },
 "als_cut": {
  "t": "Gas hoechstens %, % Funken, % Menge, % Leerlaufweg",
  "s": "Anti-Lag"
 },
 "als_enrich": {
  "t": "Gas hoechstens %, % Funken, % Menge, % Leerlaufweg",
  "s": "Anti-Lag"
 },
 "als_air": {
  "t": "Gas hoechstens %, % Funken, % Menge, % Leerlaufweg",
  "s": "Anti-Lag"
 },
 "als_rpm_min": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_rpm_max": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_max_ms": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_pause_ms": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_adv": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_clt_min": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_clt_max": {
  "t": "",
  "s": "Anti-Lag"
 },
 "als_egt_max": {
  "t": "Grad C; 0 = ohne Abgastemperatur erlaubt",
  "s": "Anti-Lag"
 },
 "th_out": {
  "t": "Ausgang, % je Grad, %, % bei defektem Fuehler",
  "s": "E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain"
 },
 "th_gain": {
  "t": "Ausgang, % je Grad, %, % bei defektem Fuehler",
  "s": "E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain"
 },
 "th_max": {
  "t": "Ausgang, % je Grad, %, % bei defektem Fuehler",
  "s": "E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain"
 },
 "th_fail": {
  "t": "Ausgang, % je Grad, %, % bei defektem Fuehler",
  "s": "E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain"
 },
 "th_target": {
  "t": "Last -> Solltemperatur Grad C",
  "s": "E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain"
 },
 "aux": {
  "t": "",
  "s": "Freie Schaltausgaenge (Abgasklappe, Schaltsaugrohr, ...)"
 },
 "sw_aux": {
  "t": "",
  "s": "Freie Schaltausgaenge (Abgasklappe, Schaltsaugrohr, ...)"
 },
 "wf_on": {
  "t": "",
  "s": "Wandfilm (ersetzt die einfache Beschleunigungsanreicherung)"
 },
 "wf_x": {
  "t": "Grad C -> Anteil, der an der Wand landet, %",
  "s": "Wandfilm (ersetzt die einfache Beschleunigungsanreicherung)"
 },
 "wf_tau": {
  "t": "Grad C -> Verdampfungszeit, 10 ms",
  "s": "Wandfilm (ersetzt die einfache Beschleunigungsanreicherung)"
 },
 "iat_adv": {
  "t": "Ansaugluft Grad C -> Zuendruecknahme 0,1 Grad (<= 0)",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "lean_on": {
  "t": "ab Last; zulaessig 0,01 Lambda ueber Soll; 10 ms",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "lean_load": {
  "t": "ab Last; zulaessig 0,01 Lambda ueber Soll; 10 ms",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "lean_delta": {
  "t": "ab Last; zulaessig 0,01 Lambda ueber Soll; 10 ms",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "lean_ms10": {
  "t": "ab Last; zulaessig 0,01 Lambda ueber Soll; 10 ms",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "lean_rpm": {
  "t": "",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilp_src": {
  "t": "PS_OFF, PS_AN, PS_CAN",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilt_src": {
  "t": "PS_OFF, PS_AN, PS_CAN",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "ch_oilp": {
  "t": "Kanaele wie ch_tps (nur beim Start)",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "ch_oilt": {
  "t": "Kanaele wie ch_tps (nur beim Start)",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilp_kpa0": {
  "t": "linearer Druckgeber 0..5 V",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilp_kpa1023": {
  "t": "linearer Druckgeber 0..5 V",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilp_min": {
  "t": "1/min -> Mindestdruck kPa",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilp_act": {
  "t": "0 nur melden, 1 Drehzahlgrenze, 2 Kraftstoff aus",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "baro_on": {
  "t": "nur Alpha-N: Menge nach Umgebungsdruck",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "oilt_max": {
  "t": "Grad C, 0 = aus",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "prot_rpm": {
  "t": "Drehzahlgrenze im Schutzbetrieb",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "warn_out": {
  "t": "Warnlampe: Ausgang OUT_...",
  "s": "Motorschutz. Alles ab Werk aus (Kennlinien 0)."
 },
 "inj_flow": {
  "t": "cm3/min je Duese beim Pruefdruck inj_ref_kpa",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "stoich": {
  "t": "Luft/Kraftstoff * 100 (Benzin E5 etwa 1440)",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "fuel_dens": {
  "t": "g/l",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "disp_ccm": {
  "t": "Hubraum gesamt",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "inj_ref_kpa": {
  "t": "Pruefdruck der Duese; Kraftstoffdruck im Fahrzeug",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "sys_kpa": {
  "t": "Pruefdruck der Duese; Kraftstoffdruck im Fahrzeug",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "sys_fix": {
  "t": "0 = Regler am Saugrohr (Differenz fest), 1 = Leistendruck fest",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "lam_fuel": {
  "t": "1 = lam_map geht in die Menge ein (ve dann reine Fuellung)",
  "s": "Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt."
 },
 "tq_on": {
  "t": "tq_req: TQ_OFF, TQ_PCT (Reduzierung %), TQ_NM (Obergrenze Nm)",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_req": {
  "t": "tq_req: TQ_OFF, TQ_PCT (Reduzierung %), TQ_NM (Obergrenze Nm)",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_cut": {
  "t": "reicht die Zuendung nicht: 1 = Funken auslassen, 2 = Einspritzung ausblenden (nur sequentiell)",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_max_nm": {
  "t": "",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_ret_max": {
  "t": "",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_max_ms": {
  "t": "",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_rpm_min": {
  "t": "",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_eff": {
  "t": "Zuendruecknahme 0,1 Grad -> Restmoment %",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "tq_map": {
  "t": "Moment in % von tq_max_nm bei Grundzuendwinkel",
  "s": "Momentenschaetzung und Momentenreduzierung"
 },
 "nk_on": {
  "t": "nk_ctl 1 = Sollwert der Vorkatregelung trimmen",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_ctl": {
  "t": "nk_ctl 1 = Sollwert der Vorkatregelung trimmen",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "ch_nk": {
  "t": "",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_heat_out": {
  "t": "",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_pre_s": {
  "t": "Vorheizen s; groesster Trim 0,001 Lambda",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_limit": {
  "t": "Vorheizen s; groesster Trim 0,001 Lambda",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_heat_mv": {
  "t": "",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "nk_target_mv": {
  "t": "",
  "s": "Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide"
 },
 "tq_up_on": {
  "t": "tq_up_pedal: nur bis zu diesem Fahrpedalwert %",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_pedal": {
  "t": "tq_up_pedal: nur bis zu diesem Fahrpedalwert %",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_max_ms": {
  "t": "",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_pause_ms": {
  "t": "",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_rpm_min": {
  "t": "",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_rpm_max": {
  "t": "",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_up_tps": {
  "t": "gefordertes Moment % von tq_max_nm -> Klappe %",
  "s": "Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW), 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1)"
 },
 "tq_eta": {
  "t": "indizierter Wirkungsgrad bei optimaler Zuendung, 0,2 %",
  "s": "Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg"
 },
 "tq_mbt": {
  "t": "optimaler Zuendwinkel, (Grad + 16) * 4",
  "s": "Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg"
 },
 "tq_loss": {
  "t": "Reibung und Ladungswechsel warm, 0,5 Nm",
  "s": "Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg"
 },
 "tq_loss_t": {
  "t": "Zuschlag ueber Oel- bzw. Kuehlmitteltemperatur, Nm",
  "s": "Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg"
 },
 "tq_lam": {
  "t": "Lambda 0,001 -> Moment je Luftmasse % (1000 = 100)",
  "s": "Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg"
 },
 "gpo": {
  "t": "",
  "s": "Frei programmierbare Ausgaenge (hw/gpo.c). var: Groesse wie beim CAN oder GV_..., 0 = keine"
 },
 "tacho_out": {
  "t": "TPU-Ausgang, Impulse je Umdrehung",
  "s": "Frei programmierbare Ausgaenge (hw/gpo.c). var: Groesse wie beim CAN oder GV_..., 0 = keine"
 },
 "tacho_ppr": {
  "t": "TPU-Ausgang, Impulse je Umdrehung",
  "s": "Frei programmierbare Ausgaenge (hw/gpo.c). var: Groesse wie beim CAN oder GV_..., 0 = keine"
 },
 "sw_neu": {
  "t": "Klimawunsch, Startwunsch, Freigabe Wegfahrsperre, GRA: setzen/+, -, Wiederaufnahme, Hauptschalter",
  "s": "==== Serienfunktionen der MS45.1 und zusaetzliche Variabilitaet (hw/serie.c, fahr.c, diag.c). Ab Werk aus. ===="
 },
 "tev_out": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_hz": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_max": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_auf_s": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_zu_s": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_clt": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "tev_kf": {
  "t": "",
  "s": "Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption"
 },
 "sl_pumpe": {
  "t": "Ausgaenge; bis Last; Mehrmenge %",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_ventil": {
  "t": "Ausgaenge; bis Last; Mehrmenge %",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_last": {
  "t": "Ausgaenge; bis Last; Mehrmenge %",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_fett": {
  "t": "Ausgaenge; bis Last; Mehrmenge %",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_clt_min": {
  "t": "",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_clt_max": {
  "t": "",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_rpm": {
  "t": "",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "sl_zeit": {
  "t": "Wassertemperatur beim Start -> s",
  "s": "Sekundaerluft nach dem Kaltstart"
 },
 "kh_s": {
  "t": "s; 0,1 Grad; bis Last; 10/min",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "kh_zw": {
  "t": "s; 0,1 Grad; bis Last; 10/min",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "kh_last": {
  "t": "s; 0,1 Grad; bis Last; 10/min",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "kh_n10": {
  "t": "s; 0,1 Grad; bis Last; 10/min",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "kh_clt_min": {
  "t": "",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "kh_clt_max": {
  "t": "",
  "s": "Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart"
 },
 "ac_out": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_gas": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_n10": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_luft": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_luefter": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_clt": {
  "t": "Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C",
  "s": "Klimakompressor"
 },
 "ac_rpm_min": {
  "t": "",
  "s": "Klimakompressor"
 },
 "ac_rpm_max": {
  "t": "",
  "s": "Klimakompressor"
 },
 "eb_out": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "eb_ein": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "kk_out": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "kk_inv": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "kk_clt": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "nl_s": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "nl_clt": {
  "t": "",
  "s": "E-Box-Luefter, Kuehlerluftklappe, Nachlauf"
 },
 "st_on": {
  "t": "st_on 1 = solange betaetigt, 2 = Startautomatik",
  "s": "Anlasser und Wegfahrsperre"
 },
 "st_kuppl": {
  "t": "st_on 1 = solange betaetigt, 2 = Startautomatik",
  "s": "Anlasser und Wegfahrsperre"
 },
 "st_max_s": {
  "t": "st_on 1 = solange betaetigt, 2 = Startautomatik",
  "s": "Anlasser und Wegfahrsperre"
 },
 "st_pause_s": {
  "t": "st_on 1 = solange betaetigt, 2 = Startautomatik",
  "s": "Anlasser und Wegfahrsperre"
 },
 "wfs_on": {
  "t": "st_on 1 = solange betaetigt, 2 = Startautomatik",
  "s": "Anlasser und Wegfahrsperre"
 },
 "st_rpm": {
  "t": "",
  "s": "Anlasser und Wegfahrsperre"
 },
 "ll_ub_v10": {
  "t": "Anhebung bei schwacher Batterie bzw. eingelegter Fahrstufe",
  "s": "Leerlauf"
 },
 "ll_ub_n10": {
  "t": "Anhebung bei schwacher Batterie bzw. eingelegter Fahrstufe",
  "s": "Leerlauf"
 },
 "ll_fahr_n10": {
  "t": "Anhebung bei schwacher Batterie bzw. eingelegter Fahrstufe",
  "s": "Leerlauf"
 },
 "ll_zw_p": {
  "t": "0,1 Grad je 100/min; 0,1 Grad; Momentenreserve 0,1 Grad und Mehrluft %",
  "s": "Leerlauf"
 },
 "ll_zw_max": {
  "t": "0,1 Grad je 100/min; 0,1 Grad; Momentenreserve 0,1 Grad und Mehrluft %",
  "s": "Leerlauf"
 },
 "ll_res": {
  "t": "0,1 Grad je 100/min; 0,1 Grad; Momentenreserve 0,1 Grad und Mehrluft %",
  "s": "Leerlauf"
 },
 "ll_res_luft": {
  "t": "0,1 Grad je 100/min; 0,1 Grad; Momentenreserve 0,1 Grad und Mehrluft %",
  "s": "Leerlauf"
 },
 "ll_dash": {
  "t": "Schubluft % und Abbau 0,1 s; 1 = Vorsteuerung lernen",
  "s": "Leerlauf"
 },
 "ll_dash_ds": {
  "t": "Schubluft % und Abbau 0,1 s; 1 = Vorsteuerung lernen",
  "s": "Leerlauf"
 },
 "ll_lern": {
  "t": "Schubluft % und Abbau 0,1 s; 1 = Vorsteuerung lernen",
  "s": "Leerlauf"
 },
 "ll_step": {
  "t": "Schrittmotor: vier Schaltausgaenge, Schritte / 2",
  "s": "Leerlauf"
 },
 "ll_step_n": {
  "t": "Schrittmotor: vier Schaltausgaenge, Schritte / 2",
  "s": "Leerlauf"
 },
 "gra_on": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "gra_vmin": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "gra_vmax": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "gra_kp": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "gra_ki": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "gra_max": {
  "t": "",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "vmax": {
  "t": "km/h; Grenze je Gang in 100/min, 0 = keine",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "rev_gang": {
  "t": "km/h; Grenze je Gang in 100/min, 0 = keine",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "rev_kalt": {
  "t": "Oel- bzw. Wassertemperatur -> Drehzahlgrenze",
  "s": "Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen"
 },
 "mf_on": {
  "t": "Regelanteile; groesstes Moment %",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mf_kp": {
  "t": "Regelanteile; groesstes Moment %",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mf_ki": {
  "t": "Regelanteile; groesstes Moment %",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mf_max": {
  "t": "Regelanteile; groesstes Moment %",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mf_pedal": {
  "t": "Drehzahl x Pedal % -> Wunschmoment % von tq_max_nm",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mf_dk": {
  "t": "Drehzahl x Moment % -> Klappe %",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mon_on": {
  "t": "Ueberwachung Ist- gegen zulaessiges Moment: %, 0,1 s",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mon_tol": {
  "t": "Ueberwachung Ist- gegen zulaessiges Moment: %, 0,1 s",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "mon_ds": {
  "t": "Ueberwachung Ist- gegen zulaessiges Moment: %, 0,1 s",
  "s": "Momentengefuehrte Laststeuerung (nur E-Gas und tq_on)"
 },
 "la_on": {
  "t": "Gemisch: groesste Korrektur %, Grenze Leerlauf/Teillast (Last)",
  "s": "Adaptionen"
 },
 "la_max": {
  "t": "Gemisch: groesste Korrektur %, Grenze Leerlauf/Teillast (Last)",
  "s": "Adaptionen"
 },
 "la_last": {
  "t": "Gemisch: groesste Korrektur %, Grenze Leerlauf/Teillast (Last)",
  "s": "Adaptionen"
 },
 "la_clt": {
  "t": "",
  "s": "Adaptionen"
 },
 "kal_on": {
  "t": "Klopfadaption (Oktanzahl), 0,1 Grad",
  "s": "Adaptionen"
 },
 "kal_max": {
  "t": "Klopfadaption (Oktanzahl), 0,1 Grad",
  "s": "Adaptionen"
 },
 "dk_lern": {
  "t": "Drosselklappen-Nullpunkt und Rueckstellfeder nach Zuendung ein pruefen",
  "s": "Adaptionen"
 },
 "aus_on": {
  "t": "Aussetzer: Grenze in Promille der Zuendungen; 1 = Zylinder abschalten",
  "s": "Diagnosen"
 },
 "aus_rate": {
  "t": "Aussetzer: Grenze in Promille der Zuendungen; 1 = Zylinder abschalten",
  "s": "Diagnosen"
 },
 "aus_cut": {
  "t": "Aussetzer: Grenze in Promille der Zuendungen; 1 = Zylinder abschalten",
  "s": "Diagnosen"
 },
 "aus_thr": {
  "t": "1/min -> Schwelle Laufunruhe, Promille der Segmentzeit",
  "s": "Diagnosen"
 },
 "kat_on": {
  "t": "Katalysator: Zwangsanregung 0,001 Lambda",
  "s": "Diagnosen"
 },
 "kat_stim": {
  "t": "Katalysator: Zwangsanregung 0,001 Lambda",
  "s": "Diagnosen"
 },
 "kat_mv": {
  "t": "zulaessige Schwankung hinter dem Kat",
  "s": "Diagnosen"
 },
 "diag": {
  "t": "DG_...: Plausibilitaeten",
  "s": "Diagnosen"
 },
 "wd_s10": {
  "t": "Thermostat: nach n x 10 s Fahrt mindestens so warm",
  "s": "Diagnosen"
 },
 "wd_clt": {
  "t": "Thermostat: nach n x 10 s Fahrt mindestens so warm",
  "s": "Diagnosen"
 },
 "mil_out": {
  "t": "Motorkontrollleuchte; OBD-Dienste mit 10400 Baud",
  "s": "Diagnosen"
 },
 "obd_on": {
  "t": "Motorkontrollleuchte; OBD-Dienste mit 10400 Baud",
  "s": "Diagnosen"
 },
 "mil_maske": {
  "t": "Bit je Fehlernummer: Leuchte ein",
  "s": "Diagnosen"
 },
 "bt_on": {
  "t": "Anfettung 0,001 Lambda je 10 Grad",
  "s": "Bauteilschutz: Abgastemperaturmodell"
 },
 "bt_tau_s": {
  "t": "Anfettung 0,001 Lambda je 10 Grad",
  "s": "Bauteilschutz: Abgastemperaturmodell"
 },
 "bt_fett": {
  "t": "Anfettung 0,001 Lambda je 10 Grad",
  "s": "Bauteilschutz: Abgastemperaturmodell"
 },
 "bt_max": {
  "t": "",
  "s": "Bauteilschutz: Abgastemperaturmodell"
 },
 "bt_kf": {
  "t": "Drehzahl x Last -> Abgastemperatur / 4",
  "s": "Bauteilschutz: Abgastemperaturmodell"
 },
 "ar_p": {
  "t": "Antiruckel 0,1 Grad je 10/min je 10 ms; Lastschlag 0,1 Grad, Dauer 10 ms",
  "s": "Fahrbarkeit"
 },
 "ar_max": {
  "t": "Antiruckel 0,1 Grad je 10/min je 10 ms; Lastschlag 0,1 Grad, Dauer 10 ms",
  "s": "Fahrbarkeit"
 },
 "ls_ret": {
  "t": "Antiruckel 0,1 Grad je 10/min je 10 ms; Lastschlag 0,1 Grad, Dauer 10 ms",
  "s": "Fahrbarkeit"
 },
 "ls_ms10": {
  "t": "Antiruckel 0,1 Grad je 10/min je 10 ms; Lastschlag 0,1 Grad, Dauer 10 ms",
  "s": "Fahrbarkeit"
 },
 "schub_ms10": {
  "t": "Schub: Verzoegerung; danach anfetten %, 0,1 s",
  "s": "Fahrbarkeit"
 },
 "schub_fett": {
  "t": "Schub: Verzoegerung; danach anfetten %, 0,1 s",
  "s": "Fahrbarkeit"
 },
 "schub_fett_ds": {
  "t": "Schub: Verzoegerung; danach anfetten %, 0,1 s",
  "s": "Fahrbarkeit"
 },
 "schub_clt": {
  "t": "",
  "s": "Fahrbarkeit"
 },
 "mz_n": {
  "t": "Mehrfachzuendung: zusaetzliche Funken bis Drehzahl",
  "s": "Fahrbarkeit"
 },
 "mz_rpm": {
  "t": "Mehrfachzuendung: zusaetzliche Funken bis Drehzahl",
  "s": "Fahrbarkeit"
 },
 "zyl_ti": {
  "t": "je Zylinder: Menge 0,5 %, Zuendwinkel 0,1 Grad (+ = frueher)",
  "s": "Fahrbarkeit"
 },
 "zyl_zw": {
  "t": "je Zylinder: Menge 0,5 %, Zuendwinkel 0,1 Grad (+ = frueher)",
  "s": "Fahrbarkeit"
 },
 "last2": {
  "t": "L2_OFF, L2_MAP, L2_ALPHAN",
  "s": "Zweite Lastquelle: Mischung und Rueckfall bei Sensorfehler, eigenes Fuellungskennfeld"
 },
 "last2_mix": {
  "t": "1/min -> Anteil %",
  "s": "Zweite Lastquelle: Mischung und Rueckfall bei Sensorfehler, eigenes Fuellungskennfeld"
 },
 "ve2": {
  "t": "",
  "s": "Zweite Lastquelle: Mischung und Rueckfall bei Sensorfehler, eigenes Fuellungskennfeld"
 },
 "lam_src": {
  "t": "LQ_...; Lambda * 1000 bei 0 V und 5 V",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "lam_v0": {
  "t": "LQ_...; Lambda * 1000 bei 0 V und 5 V",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "lam_v5": {
  "t": "LQ_...; Lambda * 1000 bei 0 V und 5 V",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "fq_use": {
  "t": "FQ_...; TPU_A 10 oder 12; Impulse je km",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "fq_ch": {
  "t": "FQ_...; TPU_A 10 oder 12; Impulse je km",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "fq_ppkm": {
  "t": "FQ_...; TPU_A 10 oder 12; Impulse je km",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "ch_kaus": {
  "t": "Kuehleraustritt, Steuergeraet; 1 = Geberrad mit weiteren Zaehnen",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "ch_ecu": {
  "t": "Kuehleraustritt, Steuergeraet; 1 = Geberrad mit weiteren Zaehnen",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "vvt_mehr": {
  "t": "Kuehleraustritt, Steuergeraet; 1 = Geberrad mit weiteren Zaehnen",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "ecu_ntc": {
  "t": "Wandlerwert -> Grad C",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "led_kalt": {
  "t": "M3-Kombi: Oeltemperatur bzw. Drehzahl -> Anzahl LEDs 0..7",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "led_n": {
  "t": "M3-Kombi: Oeltemperatur bzw. Drehzahl -> Anzahl LEDs 0..7",
  "s": "Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen"
 },
 "baro_kl": {
  "t": "Umgebungsdrucksensor: Wandlerwert -> kPa",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "bsd_ug": {
  "t": "Lichtmaschine: Ansaugluft Grad C -> Spannung 0,1 V",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "ch_baro": {
  "t": "ch_baro = ch_clt: ohne Sensor; Lastaufnahme 0..3",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "bsd_on": {
  "t": "ch_baro = ch_clt: ohne Sensor; Lastaufnahme 0..3",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "bsd_lr": {
  "t": "ch_baro = ch_clt: ohne Sensor; Lastaufnahme 0..3",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "mfl_on": {
  "t": "Lenkradtasten; Oelstand: 1 = Dauer high, 2 = low",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "ol_on": {
  "t": "Lenkradtasten; Oelstand: 1 = Dauer high, 2 = low",
  "s": "Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c)"
 },
 "sm_on": {
  "t": "",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "sm_abgl": {
  "t": "",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "sm_vol": {
  "t": "",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "sm_isa": {
  "t": "",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "sm_area": {
  "t": "",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "swe_on": {
  "t": "Schlechtwegerkennung: sperrt die Aussetzererkennung; Zahl je 100 Zuendungen",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "swe_n": {
  "t": "Schlechtwegerkennung: sperrt die Aussetzererkennung; Zahl je 100 Zuendungen",
  "s": "Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa"
 },
 "sm_ruhe": {
  "t": "1 = zweites Kennfeld benutzen",
  "s": "Zweites Fuellungskennfeld fuer das Saugrohrmodell: Nockenwellen in Ruhelage (VANOS aus, kalt, Ausfall). Ueberblendet mit ve nach der gemessenen Verstellung im Verhaeltnis zum Soll aus vvt_map_in und vvt_map_ex; ohne Messung Ruhelage"
 },
 "ve_ruhe": {
  "t": "% ueber Drehzahl und Saugrohrdruck in kPa",
  "s": "Zweites Fuellungskennfeld fuer das Saugrohrmodell: Nockenwellen in Ruhelage (VANOS aus, kalt, Ausfall). Ueberblendet mit ve nach der gemessenen Verstellung im Verhaeltnis zum Soll aus vvt_map_in und vvt_map_ex; ohne Messung Ruhelage"
 },
 "ll_cs_n10": {
  "t": "Mindest-Solldrehzahl in 10/min",
  "s": "Anfahrhilfe (Handschalter): bei getretener Kupplung gilt mindestens die Drehzahl ll_cs_n10, aber erst ll_cs_s nach dem Start und nur bis ll_cs_vss (Ausschalten 6 km/h darueber). 0 = aus."
 },
 "ll_cs_s": {
  "t": "fruehestens so lange nach dem Start, s",
  "s": "Anfahrhilfe (Handschalter): bei getretener Kupplung gilt mindestens die Drehzahl ll_cs_n10, aber erst ll_cs_s nach dem Start und nur bis ll_cs_vss (Ausschalten 6 km/h darueber). 0 = aus."
 },
 "ll_cs_vss": {
  "t": "bis zu dieser Geschwindigkeit, km/h",
  "s": "Anfahrhilfe (Handschalter): bei getretener Kupplung gilt mindestens die Drehzahl ll_cs_n10, aber erst ll_cs_s nach dem Start und nur bis ll_cs_vss (Ausschalten 6 km/h darueber). 0 = aus."
 },
 "aus_tank_ch": {
  "t": "Kanal-Id (CH_*) mit dem Tankinhalt, 0 = aus",
  "s": "Aussetzersperre bei leerem Tank: ein fast leerer Tank laesst den Motor aussetzen, das ist kein Defekt. aus_tank_ch nennt den CAN-Empfangskanal mit dem Tankinhalt (z. B. CH_AUX1), aus_tank_min die Schwelle. Unter der Schwelle wird die Aussetzererkennung ausgesetzt. aus_tank_ch = 0: aus."
 },
 "aus_tank_min": {
  "t": "darunter keine Aussetzererkennung, Einheit wie der Kanal",
  "s": "Aussetzersperre bei leerem Tank: ein fast leerer Tank laesst den Motor aussetzen, das ist kein Defekt. aus_tank_ch nennt den CAN-Empfangskanal mit dem Tankinhalt (z. B. CH_AUX1), aus_tank_min die Schwelle. Unter der Schwelle wird die Aussetzererkennung ausgesetzt. aus_tank_ch = 0: aus."
 },
 "vin": {
  "t": "",
  "s": "OBD-Dienst 09 (Fahrzeuginformation): Fahrgestellnummer als Konfigurationswert. Leer (vin[0] == 0): Dienst aus."
 },
 "lt_on": {
  "t": "Test ein; Prozent; Halbperiode 0,1 s",
  "s": "Vertauschte Lambdasonden (diag_tausch): eine Bank kurz fetter, die andere magerer; folgt jede Sonde ihrer Bank?"
 },
 "lt_amp": {
  "t": "Test ein; Prozent; Halbperiode 0,1 s",
  "s": "Vertauschte Lambdasonden (diag_tausch): eine Bank kurz fetter, die andere magerer; folgt jede Sonde ihrer Bank?"
 },
 "lt_ds": {
  "t": "Test ein; Prozent; Halbperiode 0,1 s",
  "s": "Vertauschte Lambdasonden (diag_tausch): eine Bank kurz fetter, die andere magerer; folgt jede Sonde ihrer Bank?"
 },
 "tev_iat": {
  "t": "Tankentlueftung erst ab dieser Ansauglufttemperatur",
  "s": "Vertauschte Lambdasonden (diag_tausch): eine Bank kurz fetter, die andere magerer; folgt jede Sonde ihrer Bank?"
 },
 "rm_nmax": {
  "t": "hoechste Zieldrehzahl",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_on": {
  "t": "0 aus, 1 ein, 2 nur mit Tempomat-Hauptschalter, 3 nur mitloggen",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_trig": {
  "t": "Bit 0 Bremse, 1 Pedaltipp; Bit 0..4: 2-1, 3-2, 4-3, 5-4, 6-5",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_gaenge": {
  "t": "Bit 0 Bremse, 1 Pedaltipp; Bit 0..4: 2-1, 3-2, 4-3, 5-4, 6-5",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_zu": {
  "t": "Pedal losgelassen bis; angetippt ab (im Gasstoss: Abbruch)",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_tipp": {
  "t": "Pedal losgelassen bis; angetippt ab (im Gasstoss: Abbruch)",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_tipp": {
  "t": "laengster Tipp; Zeitfenster; laengster Gasstoss; Warten vor Bremse",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_kuppl": {
  "t": "laengster Tipp; Zeitfenster; laengster Gasstoss; Warten vor Bremse",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_max": {
  "t": "laengster Tipp; Zeitfenster; laengster Gasstoss; Warten vor Bremse",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_bremse": {
  "t": "laengster Tipp; Zeitfenster; laengster Gasstoss; Warten vor Bremse",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_pruef": {
  "t": "Kupplungspruefung; Nachlauf der Freigabe; Vorhalt",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_nach": {
  "t": "Kupplungspruefung; Nachlauf der Freigabe; Vorhalt",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_t_vor": {
  "t": "Kupplungspruefung; Nachlauf der Freigabe; Vorhalt",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_n_pruef": {
  "t": "10/min; km/h; km/h; 10/min",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_vmin": {
  "t": "10/min; km/h; km/h; 10/min",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_vmax": {
  "t": "10/min; km/h; km/h; 10/min",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_nmin": {
  "t": "10/min; km/h; km/h; 10/min",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_clt": {
  "t": "ab dieser Kuehlmitteltemperatur",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_band": {
  "t": "1/min: Umschaltpunkte fuer den Zuschlag",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_ueber": {
  "t": "1/min: Umschaltpunkte fuer den Zuschlag",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_nm": {
  "t": "Zuschlag, Zuschlag kurz vor dem Ziel, Reserve der Ueberwachung in Nm",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_halt": {
  "t": "Zuschlag, Zuschlag kurz vor dem Ziel, Reserve der Ueberwachung in Nm",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "rm_reserve": {
  "t": "Zuschlag, Zuschlag kurz vor dem Ziel, Reserve der Ueberwachung in Nm",
  "s": "Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min"
 },
 "zyl_paar": {
  "t": "1 = zwei Zylinder je Ausgang",
  "s": "8 oder 12 Zylinder: je zwei mit 360 Grad Abstand an einem Ausgang (Doppelfunkenspule, zwei Duesen). ncyl, cyl_tdc (0..3599) und alles je Zylinder zaehlen dann Ausgaenge; Luftmasse, Menge und Moment rechnen mit ncyl * 2."
 },
 "tq_up_nm": {
  "t": "Zwischengas ueber CAN: hoechstens so viel Moment, Nm",
  "s": "8 oder 12 Zylinder: je zwei mit 360 Grad Abstand an einem Ausgang (Doppelfunkenspule, zwei Duesen). ncyl, cyl_tdc (0..3599) und alles je Zylinder zaehlen dann Ausgaenge; Luftmasse, Menge und Moment rechnen mit ncyl * 2."
 },
 "knk_kf": {
  "t": "1 = Schwelle aus knk_thr_kf statt knk_thr",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_win": {
  "t": "1 = Messfenster aus knk_win_a und knk_win_l statt knk_start und knk_len",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_thr_kf": {
  "t": "Schwelle ueber Drehzahl und Last, 2 % des Grundpegels je Schritt",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_zyl": {
  "t": "Aenderung der Schwelle je Zylinder, %; negativ = empfindlicher",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_win_a": {
  "t": "1/min -> Beginn nach OT, Laenge; 0,1 Grad",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_win_l": {
  "t": "1/min -> Beginn nach OT, Laenge; 0,1 Grad",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_dyn_last": {
  "t": "schneller Wechsel ab so viel Prozent Last bzw. Klappe gegen das Mittel, 0 = aus",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_dyn_tps": {
  "t": "schneller Wechsel ab so viel Prozent Last bzw. Klappe gegen das Mittel, 0 = aus",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_dyn_ms10": {
  "t": "Dauer in 10 ms; Zuschlag auf die Schwelle in % des Grundpegels, 255 = nicht werten",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_dyn_thr": {
  "t": "Dauer in 10 ms; Zuschlag auf die Schwelle in % des Grundpegels, 255 = nicht werten",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "knk_nachf": {
  "t": "Grundpegel folgt auch in klopfenden Fenstern, n/256 je Fenster, 0 = nie",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "kal_zyl": {
  "t": "feine Adaption (kal_on 2): hoechstens so viel je Zylinder, 0,1 Grad",
  "s": "Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26"
 },
 "ron_on": {
  "t": "0 aus, 1 fester Faktor, 2 gelernt; Faktor in 0,5 %",
  "s": "Oktan: Grundzuendwinkel zwischen adv (Faktor 0) und adv2 (Faktor 100 %)"
 },
 "ron_start": {
  "t": "0 aus, 1 fester Faktor, 2 gelernt; Faktor in 0,5 %",
  "s": "Oktan: Grundzuendwinkel zwischen adv (Faktor 0) und adv2 (Faktor 100 %)"
 },
 "ron_last": {
  "t": "hoeher lernen erst ab dieser Last in %; so viele ruhige Sekunden je 1 %",
  "s": "Oktan: Grundzuendwinkel zwischen adv (Faktor 0) und adv2 (Faktor 100 %)"
 },
 "ron_s": {
  "t": "hoeher lernen erst ab dieser Last in %; so viele ruhige Sekunden je 1 %",
  "s": "Oktan: Grundzuendwinkel zwischen adv (Faktor 0) und adv2 (Faktor 100 %)"
 },
 "knk_gp": {
  "t": "1 = Grundpegel wie Serie: steht bei zwei Klopfern in Folge, ab dem dritten folgt er voll",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "knk_gp_n": {
  "t": "so schnell folgt er, n/256 je Fenster: normal, im schnellen Wechsel",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "knk_gp_dyn": {
  "t": "so schnell folgt er, n/256 je Fenster: normal, im schnellen Wechsel",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_on": {
  "t": "1 = vorbeugende Ruecknahme beim Gasstoss, nur mit knk_on",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "knk_dyn_n": {
  "t": "mit knk_gp: schneller Wechsel ab Drehzahlaenderung in 1/min je s ueber der Drehzahl, 0 = aus",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "knk_dyn_l": {
  "t": "mit knk_gp, ueber der Drehzahl: ab Lastanstieg in % je Zuendung (0 = aus); Dauer in Zuendungen",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "knk_dyn_z": {
  "t": "mit knk_gp, ueber der Drehzahl: ab Lastanstieg in % je Zuendung (0 = aus); Dauer in Zuendungen",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_gas": {
  "t": "Ausloeser ueber der Drehzahl: Klappe in % je s; Saugrohrdruck in kPa je s; 0 = aus",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_druck": {
  "t": "Ausloeser ueber der Drehzahl: Klappe in % je s; Saugrohrdruck in kPa je s; 0 = aus",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_zw": {
  "t": "Ruecknahme ueber Drehzahl und Last, 0,1 Grad",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_iat98": {
  "t": "Ansaugluft Grad C -> Anteil %, bei Oktanfaktor 100 % bzw. 0 %",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_iat91": {
  "t": "Ansaugluft Grad C -> Anteil %, bei Oktanfaktor 100 % bzw. 0 %",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_v": {
  "t": "km/h -> Anteil %; ohne Geschwindigkeit gilt der erste Wert",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_dly": {
  "t": "ueber der Drehzahl, in Zuendungen: Verzoegerung, volle Wirkung, Pause danach",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_act": {
  "t": "ueber der Drehzahl, in Zuendungen: Verzoegerung, volle Wirkung, Pause danach",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_wait": {
  "t": "ueber der Drehzahl, in Zuendungen: Verzoegerung, volle Wirkung, Pause danach",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gst_inc": {
  "t": "ueber der Drehzahl: Abbau in 0,01 Grad je Zuendung",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "sw_ron": {
  "t": "Schalter oder Taster: gelernten Oktanfaktor vergessen",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "ron_tank_l": {
  "t": "steigt der Tankinhalt (aus_tank_ch) im Stand um mehr als das, dasselbe; 0 = aus",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "ron_tank_ds": {
  "t": "so lange muss der Tankinhalt dafuer ruhig stehen, 0,1 s",
  "s": "Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27"
 },
 "gear_rpm78": {
  "t": "",
  "s": "Gang 7 und 8 (ab Version 30, am Ende angehaengt, damit aeltere Dateien passen); Bedeutung wie gear_rpm, boost_gear, rev_gang"
 },
 "boost_gear78": {
  "t": "",
  "s": "Gang 7 und 8 (ab Version 30, am Ende angehaengt, damit aeltere Dateien passen); Bedeutung wie gear_rpm, boost_gear, rev_gang"
 },
 "rev_gang78": {
  "t": "",
  "s": "Gang 7 und 8 (ab Version 30, am Ende angehaengt, damit aeltere Dateien passen); Bedeutung wie gear_rpm, boost_gear, rev_gang"
 },
 "tq_adv_on": {
  "t": "",
  "s": "ab Version 31: spaetester Zuendwinkel beim Momenteneingriff ueber Drehzahl und Last, (Grad + 16) * 4 wie tq_mbt"
 },
 "tq_adv_kf": {
  "t": "",
  "s": "ab Version 31: spaetester Zuendwinkel beim Momenteneingriff ueber Drehzahl und Last, (Grad + 16) * 4 wie tq_mbt"
 },
 "tq_up_lim": {
  "t": "",
  "s": "ab Version 32: Grenze des Zwischengas-Moments ueber CAN nach Drehzahl, Nm (zusaetzlich zu tq_up_nm, 250 = ohne)"
 }
}
