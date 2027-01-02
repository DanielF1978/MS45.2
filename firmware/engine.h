/* Motorsteuer-Kern: 1 bis 6 Zylinder, 8 und 12 mit zwei Zylindern je Ausgang (Viertakt), Zahnrad mit Luecke (36-1, 60-2, ...) an der Kurbelwelle, kein Nockengeber.
 * Hardwareunabhaengig, nur Ganzzahlen. Zeit in Ticks zu 0,4 us (2,5 MHz),
 * Winkel in 0,1 Grad Kurbelwelle. */
#ifndef ENGINE_H
#define ENGINE_H
#include <stdint.h>
/* Selten oder nur einmal je ms gebrauchter Code liegt im Flash, das RAM bleibt fuer den schnellen Teil */
#ifdef __powerpc__
#define IN_FLASH __attribute__((section(".ftext"), noinline, minsize))
#define IM_RAM   __attribute__((section(".ramtext"), noinline))   /* einzelne sehr oft gerufene Funktion aus einer Flash-Datei */
#define KLEIN    __attribute__((minsize))      /* bleibt im RAM, aber auf Groesse uebersetzt: laeuft nur je ms */
#else
#define IN_FLASH
#define IM_RAM
#define KLEIN
#endif

#define TICKS_PER_MS 2500u
#define REV_ANG      3600
#define MAXCYL       6             /* Zuend- und Einspritzausgaenge; je Zylinder einer, mit zyl_paar je zwei Zylinder */
#define NT           12            /* Kennfeldgroesse NT x NT */
#define NC           8             /* Stuetzstellen der Kennlinien */

typedef struct { int16_t x[NC]; int16_t y[NC]; } curve_t;
typedef struct { int16_t x[4], y[4]; } k4_t;                                       /* kleine Kennlinie */
typedef struct { uint16_t rpm[8]; uint8_t load[8]; uint8_t v[8][8]; } kf_t;       /* kleines Kennfeld, v[load][rpm] */
#define HFM_N        256
/* Schalter: Quelle, invertiert, Bit (nur SW_CAN: Bit der Groesse "switch") */
enum { SW_OFF, SW_CLUTCH, SW_BRAKE, SW_BRAKE_TEST, SW_AN1, SW_AN2, SW_CAN, SW_ON, SW_MFL, SW_PIN, SW_N };   /* SW_MFL: Lenkradtasten, arg 0 Hauptschalter, 1 +, 2 -, 3 Wiederaufnahme; SW_PIN: arg 0 MPIO14, 1 MPWMSM1 */
typedef struct { uint8_t src, inv, arg, frei; } sw_t;
enum { CUT_FUEL = 1, CUT_SPARK = 2 };
#define SWB_LC  1            /* sensors_t.sw */
#define SWB_PIT 2
#define SWB_FS  4
#define SWB_MAP 8
#define SWB_TC  16          /* betaetigt = Traktionskontrolle AUS */
#define SWB_ALS 32
#define SWB_AUX 64          /* erzwingt die freien Schaltausgaenge mit sw = 1 */
#define NSW     7
#define NSW2    7            /* weitere Schalter, cfg sw_neu[], sensors_t.sw ab Bit 7 */
#define NSWG    (NSW + NSW2 + 1)     /* dazu sw_ron */
#define SWB_AC    0x0080
#define SWB_START 0x0100
#define SWB_FREI  0x0200     /* Wegfahrsperre freigegeben */
#define SWB_GRAP  0x0400     /* setzen / schneller */
#define SWB_GRAM  0x0800
#define SWB_GRAW  0x1000     /* Wiederaufnahme */
#define SWB_GRAH  0x2000     /* Hauptschalter */
#define SWB_RON   0x4000     /* cfg sw_ron: Oktanfaktor vergessen */
#define NAUX    3
#define NGPO    6                /* frei programmierbare Ausgaenge */
#define LIM_REV 1            /* engine_t.lim: welcher Begrenzer gerade eingreift */
#define LIM_LC  2
#define LIM_FS  4
#define LIM_PIT 8
#define LIM_TC  16
#define LIM_PROT 32
#define LIM_TQ   64
#define LIM_V    128
enum { FF_OFF, FF_CAN, FF_AN1, FF_AN2 };
/* CAN: Botschaften und Signale frei belegbar */
#define CAN_NFRAME   16
#define CAN_NSIG     72
#define CAN_NEXT     18            /* Groessen, die empfangen werden koennen */
#define CAN_NLIVE    16            /* davon im Live-Block der K-Line */
enum { CAN_OFF, CAN_TX, CAN_RX };
enum { CF_U8, CF_S8, CF_U16BE, CF_U16LE, CF_S16BE, CF_S16LE, CF_BIT,
       CF_U12, CF_U12H, CF_LO4, CF_LO3, CF_LO7, CF_R12, CF_R12H };   /* 12 Bit ab Byte bzw. ab oberem Halbbyte; untere 4 / 3 / 7 Bit */
/* Quellen beim Senden. Reihenfolge = Nummern in der Kalibrierung, nur hinten anfuegen. */
enum { CH_NONE, CH_CONST, CH_RPM, CH_MAP, CH_TPS, CH_CLT, CH_IAT, CH_VBAT, CH_ADV, CH_PW, CH_DUTY,
       CH_LAM1, CH_LAM2, CH_KGH, CH_LOAD, CH_BOOST, CH_PEDAL, CH_KNOCK, CH_FLAGS, CH_ERROR,
       CH_TQ, CH_TQPCT, CH_RUN, CH_BRAKE,
       CH_TXVALS, CH_COUNTER = CH_TXVALS, CH_CHECKSUM, CH_GATE, CH_GATEUP,
       CH_EXT = 32, CH_VSS = CH_EXT, CH_WFL, CH_WFR, CH_WRL, CH_WRR, CH_GEAR, CH_EGT, CH_OILT, CH_OILP,
       CH_ETH, CH_SWITCH, CH_TQRED, CH_AUX1, CH_AUX2, CH_AUX3, CH_TQUP,
       CH_WAHL, CH_WPROG,          /* Waehlhebel und Fahrprogramm (6HP, 1D2) */
       /* weitere Quellen beim Senden (ab CH_EXT + CAN_NEXT) */
       CH_TQK, CH_TQV, CH_KLST, CH_FAHRT, CH_VKMH, CH_WSFL, CH_WSFR, CH_WSRL, CH_WSRR,
       CH_ANZG, CH_ANZ, CH_ANZP,
       CH_LED, CH_MIL, CH_AC, CH_GRA, CH_KL61, CH_TQWUN,
       CH_TQO, CH_TQI, CH_TQIO, CH_TXEND,
       /* nur Empfang, eigene Ablage (hinten angehaengt, damit gespeicherte Kanalnummern gleich bleiben):
        * langsamer Momentenweg (Luft), Turbinen- und Abtriebsdrehzahl (8HP) */
       CH_TQAIR = CH_TXEND, CH_NTURB, CH_NABTR, CH_NGANZ, CH_SPEZ_END,
       CH_NMAX = CH_SPEZ_END };                       /* Senden: wirksame Drehzahlgrenze (hinten angehaengt) */      /* Moment ohne Getriebeeingriff; indiziert mit und ohne Eingriff */
typedef struct {
    uint16_t id, id_ext;           /* 11 Bit in id; 29 Bit: id_ext << 16 | id */
    uint8_t  bus, dir, dlc, flags; /* bus 0/1; CAN_OFF/TX/RX; flags Bit 0 = 29 Bit, Bit 1 = freie Bytes 0xFF */
    uint16_t ms;                   /* Senden: Abstand; Empfang: Zeitueberwachung, 0 = keine */
} canf_t;
typedef struct {
    uint8_t  frame, pos, fmt, chan;   /* pos: Byte, bei CF_BIT Bit 0..63 */
    int16_t  mul, div, ofs;        /* Senden: (Wert + ofs) * mul / div; Empfang: roh * mul / div + ofs */
    /* CH_CHECKSUM: mul 1 XOR, 2 BMW (Kennung + Summe), 3 CRC8 0x1D mit Daten-ID ofs,
     * 4 SMG, 5 Klemmenstatus 0x130 (4 Bit oben, unten bleibt der Zaehler),
     * 6 Kehrwert (Empfang): Byte pos muss das invertierte Byte ofs sein.
     * CH_COUNTER beim Empfang: Byte pos & mul muss sich mit jeder Botschaft aendern und darf nicht ofs sein (ofs 0: jeder Wert).
     * CH_CONST mit div > 1: nur in jeder div-ten Vierergruppe, Gruppe mul (Multiplex wie VW Motor 2 und 5).
     * CH_GATE (Empfang): Momentenanforderung gilt nur, wenn (Byte & mul) == ofs (u8) bzw. != ofs (s8). */
} cans_t;
enum { LM_MAP, LM_ALPHAN, LM_HFM };
#define NNTC         16            /* Stuetzstellen der Temperaturfuehler, wie bei BMW */
typedef struct { int16_t x[NNTC]; int16_t y[NNTC]; } ntc_t;
typedef struct { uint16_t rpm[NT]; uint16_t load[NT]; uint8_t v[NT][NT]; } map_t;  /* v[load][rpm] */
#define ZN           20            /* Zuendkennfelder: ZN Drehzahlen x ZL Lasten, wie in der Serie */
#define ZL           16
typedef struct { uint16_t rpm[ZN]; uint16_t load[ZL]; int8_t v[ZL][ZN]; } zmap_t;  /* v[load][rpm] in 0,5 Grad, negativ = nach OT */

typedef struct {
    int16_t  tooth0_btdc;      /* Zahn 0 (erster nach der Luecke) vor OT Zyl 1, 0,1 Grad */
    uint8_t  load_mode;        /* LM_MAP Speed Density, LM_ALPHAN Alpha-N (TPS), LM_HFM Luftmassenmesser */
    uint8_t  fix_on;           /* 1 = fester Zuendwinkel (Grundeinstellung mit der Zuendlichtpistole) */
    int16_t  fix_adv;          /* 0,1 Grad vor OT */
    uint16_t req_fuel_us;      /* Einspritzzeit je Zylinder und Arbeitsspiel bei VE 100 %, 100 kPa, 20 Grad */
    int16_t  inj_angle;        /* Einspritzbeginn nach OT der Gruppe, 0,1 Grad */
    uint16_t rev_limit, rev_hyst;
    uint16_t crank_rpm;        /* darunter gilt Anlassen */
    int16_t  crank_adv;        /* fester Zuendwinkel beim Anlassen, 0,1 Grad vor OT */
    uint16_t dwell_min_us, dwell_max_us;
    uint16_t dfco_rpm;  uint8_t dfco_tps;            /* Schubabschaltung */
    uint8_t  tpsdot_thr;  uint16_t ae_us_per_pct;    /* Beschleunigungsanreicherung */
    uint16_t ase_ms;                                 /* Dauer Nachstartanreicherung */
    curve_t  dwell_vbat;       /* mV/100 -> us/10 */
    curve_t  dead_vbat;        /* mV/100 -> us */
    kf_t     wue_kf;           /* Warmlauf-Menge in Prozent ueber Last und Kuehlwassertemperatur */
    curve_t  ase_clt;          /* Grad C -> Zuschlag Prozent */
    kf_t     crank_kf;         /* Einspritzzeit beim Anlassen ueber Drehzahl und Kuehlwassertemperatur, Schritt 0,25 ms */
    curve_t  adv_clt;          /* Grad C -> Korrektur 0,1 Grad */
    map_t    ve;               /* Prozent */
    zmap_t   adv;              /* 0,5 Grad vor OT */
    /* Geberrad: teeth Teilungen je Umdrehung, davon missing am Stueck fehlend (36-1, 60-2, ...).
     * teeth muss 3600 ganzzahlig teilen (12..120), missing 1..3. */
    uint8_t  teeth, missing;
    uint8_t  crank_rising;     /* 1 = steigende Flanke, 0 = fallende; tooth0_btdc gilt fuer diese */
    uint8_t  inj_invert, ign_invert;                  /* 0 = Ausgang aktiv high */
    /* Sensoren: Kanal = AN-Nummer, +0x80 fuer das zweite Wandlermodul (QADC_B) */
    uint8_t  ch_clt, ch_iat, ch_tps, ch_map, ch_vbat;
    uint16_t tps_adc0, tps_adc100;                    /* Poti zu / Vollgas */
    int16_t  map_kpa0, map_kpa1023;                   /* kPa bei 0 V und 5 V */
    uint16_t vbat_mv1023;                             /* Batteriespannung bei Vollausschlag */
    ntc_t    clt_ntc, iat_ntc;                        /* ADC-Wert (10 Bit) -> Grad C */
    /* Zylinder. cyl_tdc = OT je Zylinder in 0,1 Grad nach OT Zyl 1. 0..7199 (ueber 720 Grad) fuer
     * sequentiellen Betrieb, 0..3599 (z.B. Doppelbelegung eines Ausgangs) sperrt ihn. Ohne
     * Nockengeber zuendet und spritzt jeder Zylinder jede Umdrehung (Wasted Spark, halbe Menge). */
    uint8_t  ncyl;                                     /* 1..6 */
    uint16_t cyl_tdc[MAXCYL];                          /* 0..7199 */
    uint8_t  ch_inj[MAXCYL], ch_ign[MAXCYL];           /* TPU-Kanal 0..5 (BMW: Zyl 1,5,3,6,2,4) */
    /* Klemme 15 und Kraftstoffpumpe */
    uint8_t  ch_kl15;
    uint8_t  fp_out;       /* Ausgang (OUT_...), Serie: OUT_X4_10 */
    uint8_t  fp_pwm;       /* 0 = ein/aus, 1 = PWM (nur PWM-faehige Ausgaenge) */
    uint16_t fp_freq_hz;   /* PWM-Frequenz 1..1000 Hz */
    uint16_t fp_prime_ms;  /* Vorlauf nach Zuendung ein */
    curve_t  fp_duty;      /* MAP kPa -> Tastgrad Prozent (100 = dauernd ein) */
    /* Ladedruck (boost_out 0 = aus) */
    uint8_t  boost_out, boost_tps_min, boost_duty_max;     /* Ausgang, Prozent, Prozent */
    uint16_t boost_freq_hz;
    uint16_t boost_cut_kpa;    /* Kraftstoffabschaltung ab diesem MAP, 0 = keine */
    uint8_t  boost_kp, boost_ki;                           /* Promille je kPa bzw. je kPa und s */
    curve_t  boost_target;     /* 1/min -> kPa */
    curve_t  boost_base;       /* 1/min -> Tastgrad Prozent */
    /* Leerlaufsteller: mehr Tastgrad = mehr Luft */
    uint8_t  idle_out, idle_out2;                          /* 2. Ausgang: gleicher Tastgrad (2-Spulen-Steller) */
    uint8_t  idle_mode;        /* 0 = gesteuert, 1 = auf Solldrehzahl geregelt */
    uint16_t idle_freq_hz;
    curve_t  idle_duty;        /* Grad C -> Prozent (Vorsteuerung) */
    curve_t  idle_target;      /* Grad C -> 1/min */
    uint8_t  idle_kp, idle_ki; /* Promille je 100/min bzw. je 100/min und s */
    uint8_t  idle_tps;         /* nur regeln, wenn Gas hoechstens so weit offen, Prozent */
    uint8_t  idle_min, idle_max;                           /* Grenzen beim Regeln, Prozent */
    /* Luefter */
    uint8_t  fan_out;
    uint8_t  fan_mode;         /* 0 = Relais ein/aus, 1 = PWM */
    int16_t  fan_on_c, fan_off_c;
    uint16_t fan_freq_hz;
    curve_t  fan_duty;         /* Grad C -> Prozent, nur bei PWM */
    uint8_t  fan_fail;         /* Tastgrad Prozent bei defektem Kuehlmittelfuehler, nur PWM */
    uint8_t  shift_out;  uint16_t shift_rpm;
    /* E-Gas (etc_on 0 = Gaszug). Kanaele wie ch_tps; Endwerte als Rohwerte, Richtung beliebig. */
    uint8_t  etc_on, etc_dir_inv, etc_brake_inv;
    uint8_t  etc_max_duty, etc_hold_duty;      /* Prozent */
    uint8_t  etc_idle_pct;                     /* Klappe in % bei Leerlaufregler 100 % */
    uint8_t  etc_max_tps;                      /* groesste Oeffnung in % */
    uint8_t  ch_tps2, ch_pps1, ch_pps2;
    uint16_t tps2_adc0, tps2_adc100, pps1_adc0, pps1_adc100, pps2_adc0, pps2_adc100;
    uint16_t etc_limp_rpm;                     /* Drehzahlgrenze bei E-Gas-Fehler */
    curve_t  etc_pedal;                        /* Pedal % -> Klappe % */
    curve_t  etc_p, etc_i, etc_d;              /* Abweichung 0,1 % -> Tastgrad 0,1 % (I: je 5 ms) */
    /* Breitband (CJ120), lam_on 0 = aus, 1 = Bank 1, 2 = beide Baenke */
    uint8_t  lam_on, lam_ctl;                  /* lam_ctl 1 = Gemisch nachregeln */
    uint8_t  ch_lam[2], ch_ri[2];              /* Kanaele wie ch_tps */
    uint8_t  lam_heat_out[2];                  /* Heizungsausgang OUT_..., 0 = keiner */
    uint8_t  lam_bank2;                        /* Bit je Zylinder (Bit 0 = Zyl 1): gehoert zu Bank 2 */
    uint16_t lam_ri_ofs, lam_ri_target, lam_ri_ready;  /* Offset (4x Wandlerwert), Ohm, Ohm */
    uint8_t  lam_pre_s;                        /* Vorheizen mit 2 V, Sekunden */
    uint8_t  lam_limit_pct, lam_ki;            /* groesste Korrektur %, Promille je s bei 0,01 Lambda */
    int16_t  lam_min_clt;
    kf_t     lam_map;          /* Lambda-Sollwert ueber Drehzahl x Last, Rohwert = Lambda * 200 */
    ntc_t    lam_curve;                        /* Wandlerwert -> Lambda * 1024 */
    /* Klopfen, knk_on 0 = aus */
    uint8_t  knk_on, knk_win_inv, ch_knk;
    uint8_t  knk_sensor[MAXCYL];               /* Sensor 0/1 je Zylinder */
    uint8_t  knk_freq;                         /* Bandpass-Code 0..63 (42 = 7,27 kHz) */
    curve_t  knk_gain;                         /* 1/min -> Verstaerkungscode 0..63 */
    curve_t  knk_int;                          /* 1/min -> Integrationscode 0..31 */
    curve_t  knk_thr;                          /* 1/min -> Schwelle in % des Grundpegels */
    int16_t  knk_start, knk_len;               /* Fenster nach OT, 0,1 Grad */
    uint16_t knk_min_rpm; int16_t knk_min_clt; uint8_t knk_min_load, knk_min_level;
    uint8_t  knk_step, knk_max, knk_recover;   /* 0,1 Grad; 0,1 Grad; ruhige Fenster je 0,1 Grad */
    uint8_t  knk_fail;                         /* Ruecknahme bei Sensorfehler, 0,1 Grad */
    /* Nockenwellengeber (optional). Ausgewertet wird EINE Flanke je Arbeitsspiel: die gewaehlte
     * Richtung im Fenster cam_angle +- cam_win. cam_angle = Kurbelwinkel dieser Flanke nach
     * Zuend-OT Zyl 1 ueber 720 Grad. Im Fenster darf um 360 Grad versetzt keine zweite liegen. */
    uint8_t  cam_on, cam_rising;
    uint8_t  cam_ch;                           /* TPU_A: Serie nutzt 10 und 12 */
    uint16_t cam_angle, cam_win;               /* 0,1 Grad */
    uint16_t inj_seq_angle;                    /* sequentiell: Einspritzbeginn nach Zuend-OT, 0..7199 */
    /* Nockenwellenverstellung (VANOS), Index 0 = Einlass, 1 = Auslass (Zuordnung ist frei).
     * vvt_ch 10/12 = Nockeneingang (0 = aus), vvt_out = Ausgang OUT_... (0 = nur messen).
     * Position = vvt_dir * (Flankenwinkel - Ruhewinkel), Winkel mod 360 Grad. */
    uint8_t  vvt_out[2], vvt_ch[2], vvt_rising[2];
    uint8_t  vvt_learn;                        /* 1 = Ruhewinkel nach jedem Start lernen */
    int8_t   vvt_dir[2];                       /* bestromt: Flanke kommt spaeter (+1) / frueher (-1) */
    uint16_t vvt_freq_hz;
    uint16_t vvt_ref[2];                       /* Ruhewinkel 0..3599; bei learn: 0xFFFF = ohne Pruefung */
    uint16_t vvt_range[2];                     /* groesste Verstellung, 0,1 Grad */
    curve_t  vvt_hold;                         /* Grad C -> Haltetastgrad in Promille bei 13,5 V */
    uint8_t  vvt_kp, vvt_ki;                   /* Promille je Grad; Promille je Grad und s */
    uint8_t  vvt_min, vvt_max;                 /* Tastgradgrenzen beim Regeln, Prozent */
    uint16_t vvt_rpm_min; int16_t vvt_clt_min;
    map_t    vvt_map_in, vvt_map_ex;           /* Sollverstellung in Grad ab Ruhelage */
    /* Luftmassenmesser. Die Last der Kennfelder ist hier die Fuellung in Prozent von air_ref_mg
     * (100 = wie Saugrohrdruck 100 kPa), damit Zuendung, Lambda usw. in allen Betriebsarten
     * dieselben Achsen haben. */
    uint8_t  ch_hfm;           /* Wandlerkanal, BMW-HFM-Eingang X60003-1 = QADC_B AN56 */
    uint8_t  hfm_ncyl;         /* Zylinder, die durch diesen HFM atmen; 0 = ncyl */
    uint16_t hfm_raw_min, hfm_raw_max;         /* ausserhalb: Sensorfehler */
    uint16_t hfm_limp_rpm;     /* Drehzahlgrenze bei HFM-Fehler */
    uint16_t air_ref_mg;       /* Luftmasse je Zylinder und Arbeitsspiel bei 100 % Fuellung */
    uint16_t hfm_curve[HFM_N]; /* Index Rohwert/4 -> 1/32 kg/h (bis 2047 kg/h) */
    map_t    hfm_corr;         /* Korrektur der gemessenen Luftmasse in Prozent */
    map_t    hfm_fb;           /* Ersatz-Fuellung in Prozent bei HFM-Fehler, v[TPS][Drehzahl] */
    uint8_t  can_on[2], can_rate[2];   /* je Bus: ein; 0..3 = 1000, 500, 250, 125 kbit/s */
    canf_t   canf[CAN_NFRAME];
    cans_t   cans[CAN_NSIG];
    /* Begrenzer. Kraftstoff wird immer hart an der Grenze abgeschaltet; der Zuendschnitt kann
     * ueber ein Fenster darunter anteilig beginnen (einzelne Funken fallen aus). */
    uint8_t  ch_sw[2];         /* freie Analogeingaenge fuer Schalter, Kanal wie ch_tps (nur beim Start) */
    uint8_t  rev_cut;          /* CUT_FUEL, CUT_SPARK oder beides */
    uint16_t rev_window;       /* 1/min unter rev_limit, 0 = hart */
    sw_t     sw_lc, sw_pit, sw_fs;             /* Schalter Launch, Pit, Flatshift */
    /* Launch Control: Schalter betaetigt, wenn die Drehzahl unter lc_arm_rpm liegt */
    uint8_t  lc_cut, lc_tps_min, lc_vss_max, lc_enrich;       /* -, %, km/h, % Mehrmenge */
    uint16_t lc_rpm, lc_window, lc_arm_rpm, lc_max_ms;
    int16_t  lc_adv;           /* groesster Zuendwinkel dabei, 0,1 Grad */
    /* Flatshift: Schalter betaetigt bei Gas und Drehzahl; Grenze = Drehzahl beim Kuppeln - fs_drop */
    uint8_t  fs_cut, fs_tps_min;
    uint16_t fs_rpm_min, fs_drop, fs_window, fs_max_ms;
    int16_t  fs_adv;
    /* Pit Limiter: Drehzahl und, mit Geschwindigkeit vom CAN, km/h (0 = nur Drehzahl) */
    uint8_t  pit_cut, pit_vss;
    uint16_t pit_rpm, pit_window;
    /* Schalter fuer Kennfeldumschaltung, Traktionskontrolle aus, Anti-Lag */
    sw_t     sw_map, sw_tc, sw_als;
    /* Gang: Drehzahl je km/h mal 10 (0 = Gang unbenutzt); ein Gang ueber CAN hat Vorrang */
    uint16_t gear_rpm[6];
    uint8_t  gear_tol;                         /* zulaessige Abweichung, % */
    uint8_t  boost_gear[7];                    /* Ueberdruck in % je Gang, [0] = unbekannt */
    /* Kennfeldumschaltung: zweites Zuendkennfeld, Ueberdruck und Drehzahlgrenze */
    uint8_t  map2_boost;                       /* % */
    uint16_t map2_rev;                         /* 0 = rev_limit */
    zmap_t   adv2;
    /* Traktionskontrolle aus den Raddrehzahlen (CAN) */
    uint8_t  tc_on, tc_front, tc_slip, tc_vss_min;   /* -, 1 = Frontantrieb, % erlaubt, km/h */
    uint8_t  tc_ret, tc_ret_max, tc_cut, tc_cut_max; /* 0,1 Grad je %, 0,1 Grad, % Funken je %, % */
    /* Flex Fuel */
    uint8_t  ff_src, ff_sub;                   /* FF_..., Ersatz-Ethanolanteil % */
    uint16_t ff_adc0, ff_adc100;               /* Analogsensor: Wandlerwert bei 0 % und 100 % */
    uint8_t  ff_boost;                         /* Ueberdruck in % bei E100 */
    curve_t  ff_fac;                           /* Ethanol % -> Kraftstoffmenge % */
    curve_t  ff_crank, ff_wue;                 /* Grad C -> Zuschlag % bei E100 */
    curve_t  ff_adv;                           /* Last -> mehr Fruehzuendung bei E100, 0,1 Grad */
    /* Anti-Lag */
    uint8_t  als_tps, als_cut, als_enrich, als_air;  /* Gas hoechstens %, % Funken, % Menge, % Leerlaufweg */
    uint16_t als_rpm_min, als_rpm_max, als_max_ms, als_pause_ms;
    int16_t  als_adv, als_clt_min, als_clt_max;
    uint16_t als_egt_max;                      /* Grad C; 0 = ohne Abgastemperatur erlaubt */
    /* E-Thermostat: Heizung mit 1-s-Takt. Tastgrad = (Wasser - Soll) * th_gain */
    uint8_t  th_out, th_gain, th_max, th_fail;   /* Ausgang, % je Grad, %, % bei defektem Fuehler */
    curve_t  th_target;                          /* Last -> Solltemperatur Grad C */
    /* Freie Schaltausgaenge (Abgasklappe, Schaltsaugrohr, ...) */
    struct aux_s { uint8_t out, inv, mode, sw; uint16_t rpm_on, rpm_off, hyst; uint8_t tps_min; int8_t clt_min; } aux[NAUX];
    sw_t     sw_aux;
    /* Wandfilm (ersetzt die einfache Beschleunigungsanreicherung) */
    uint8_t  wf_on;
    curve_t  wf_x;                               /* Grad C -> Anteil, der an der Wand landet, % */
    curve_t  wf_tau;                             /* Grad C -> Verdampfungszeit, 10 ms */
    /* Motorschutz. Alles ab Werk aus (Kennlinien 0). */
    curve_t  iat_adv;                            /* Ansaugluft Grad C -> Zuendruecknahme 0,1 Grad (<= 0) */
    uint8_t  lean_on, lean_load, lean_delta, lean_ms10;  /* ab Last; zulaessig 0,01 Lambda ueber Soll; 10 ms */
    uint16_t lean_rpm;
    uint8_t  oilp_src, oilt_src;                 /* PS_OFF, PS_AN, PS_CAN */
    uint8_t  ch_oilp, ch_oilt;                   /* Kanaele wie ch_tps (nur beim Start) */
    uint16_t oilp_kpa0, oilp_kpa1023;            /* linearer Druckgeber 0..5 V */
    curve_t  oilp_min;                           /* 1/min -> Mindestdruck kPa */
    uint8_t  oilp_act;                           /* 0 nur melden, 1 Drehzahlgrenze, 2 Kraftstoff aus */
    uint8_t  baro_on;                            /* nur Alpha-N: Menge nach Umgebungsdruck */
    int16_t  oilt_max;                           /* Grad C, 0 = aus */
    uint16_t prot_rpm;                           /* Drehzahlgrenze im Schutzbetrieb */
    uint8_t  warn_out;                           /* Warnlampe: Ausgang OUT_... */
    /* Einspritzmenge aus Duese und Kraftstoff. inj_flow 0 = req_fuel_us direkt. */
    uint16_t inj_flow;                           /* cm3/min je Duese beim Pruefdruck inj_ref_kpa */
    uint16_t stoich;                             /* Luft/Kraftstoff * 100 (Benzin E5 etwa 1440) */
    uint16_t fuel_dens;                          /* g/l */
    uint16_t disp_ccm;                           /* Hubraum gesamt */
    uint16_t inj_ref_kpa, sys_kpa;               /* Pruefdruck der Duese; Kraftstoffdruck im Fahrzeug */
    uint8_t  sys_fix;          /* 0 = Regler am Saugrohr (Differenz fest), 1 = Leistendruck fest */
    uint8_t  lam_fuel;         /* 1 = lam_map geht in die Menge ein (ve dann reine Fuellung) */
    /* Momentenschaetzung und Momentenreduzierung */
    uint8_t  tq_on, tq_req;    /* tq_req: TQ_OFF, TQ_PCT (Reduzierung %), TQ_NM (Obergrenze Nm) */
    uint8_t  tq_cut;           /* reicht die Zuendung nicht: 1 = Funken auslassen, 2 = Einspritzung ausblenden (nur sequentiell) */
    uint16_t tq_max_nm, tq_ret_max, tq_max_ms, tq_rpm_min;
    curve_t  tq_eff;                             /* Zuendruecknahme 0,1 Grad -> Restmoment % */
    map_t    tq_map;                             /* Moment in % von tq_max_nm bei Grundzuendwinkel */
    /* Nachkatsonden (Sprungsonden), nk_on 0 = aus, 1 = Bank 1, 2 = beide */
    uint8_t  nk_on, nk_ctl;                      /* nk_ctl 1 = Sollwert der Vorkatregelung trimmen */
    uint8_t  ch_nk[2], nk_heat_out[2];
    uint8_t  nk_pre_s, nk_limit;                 /* Vorheizen s; groesster Trim 0,001 Lambda */
    uint16_t nk_heat_mv, nk_target_mv;
    /* Zwischengas ueber die Drosselklappe (nur mit E-Gas), Anforderung in CH_TQUP: tq_up_on 1 = Nm (BMW),
     * 2 = Zieldrehzahl (VW-DSG, dann auch CH_TQRED indiziert, VW-Gangcodes und Kupplungszustand in CH_AUX1) */
    uint8_t  tq_up_on, tq_up_pedal;              /* tq_up_pedal: nur bis zu diesem Fahrpedalwert % */
    uint16_t tq_up_max_ms, tq_up_pause_ms, tq_up_rpm_min, tq_up_rpm_max;
    curve_t  tq_up_tps;                          /* gefordertes Moment % von tq_max_nm -> Klappe % */
    /* Momentenmodell aus der Luftmasse (tq_on 2). Kennfelder ueber Drehzahl x Fuellung % von air_ref_mg */
    map_t    tq_eta;                             /* indizierter Wirkungsgrad bei optimaler Zuendung, 0,2 % */
    map_t    tq_mbt;                             /* optimaler Zuendwinkel, (Grad + 16) * 4 */
    map_t    tq_loss;                            /* Reibung und Ladungswechsel warm, 0,5 Nm */
    curve_t  tq_loss_t;                          /* Zuschlag ueber Oel- bzw. Kuehlmitteltemperatur, Nm */
    curve_t  tq_lam;                             /* Lambda 0,001 -> Moment je Luftmasse % (1000 = 100) */
    /* Frei programmierbare Ausgaenge (hw/gpo.c). var: Groesse wie beim CAN oder GV_..., 0 = keine */
    struct gpo_s {
        uint8_t  out, flags, var1, var2, dvar, duty;  /* out 0 = ohne Ausgang, nur Wirkung */
        int16_t  val1, hys1, val2, hys2;
        uint16_t freq;                                /* PWM Hz (nur beim Start) */
        uint8_t  on_ds, off_ds, max_ds, res;          /* 0,1 s; max_ds 0 = unbegrenzt */
        int16_t  adv;                                 /* solange aktiv: Zuendung 0,1 Grad */
        int16_t  fuel;                                /* solange aktiv: Menge % */
        int16_t  dx[4]; uint8_t dy[4];                /* Kennlinie dvar -> Tastgrad % */
    } gpo[NGPO];
    uint8_t  tacho_out, tacho_ppr;                /* TPU-Ausgang, Impulse je Umdrehung */
    /* ==== Serienfunktionen der MS45.1 und zusaetzliche Variabilitaet (hw/serie.c, fahr.c, diag.c). Ab Werk aus. ==== */
    sw_t     sw_neu[NSW2];                       /* Klimawunsch, Startwunsch, Freigabe Wegfahrsperre, GRA: setzen/+, -, Wiederaufnahme, Hauptschalter */
    /* Tankentlueftung: Tastgrad ueber Drehzahl x Last, im Wechsel mit der Gemischadaption */
    uint8_t  tev_out, tev_hz, tev_max, tev_auf_s, tev_zu_s;
    int8_t   tev_clt;
    kf_t     tev_kf;
    /* Sekundaerluft nach dem Kaltstart */
    uint8_t  sl_pumpe, sl_ventil, sl_last, sl_fett;     /* Ausgaenge; bis Last; Mehrmenge % */
    int8_t   sl_clt_min, sl_clt_max;
    uint16_t sl_rpm;
    k4_t     sl_zeit;                            /* Wassertemperatur beim Start -> s */
    /* Katheizen: spaete Zuendung und hoeherer Leerlauf nach dem Kaltstart */
    uint8_t  kh_s, kh_zw, kh_last, kh_n10;       /* s; 0,1 Grad; bis Last; 10/min */
    int8_t   kh_clt_min, kh_clt_max;
    /* Klimakompressor */
    uint8_t  ac_out, ac_gas, ac_n10, ac_luft, ac_luefter, ac_clt;    /* Ausgang; aus ab Gas %; 10/min; Mehrluft %; Luefter mindestens %; aus ab Grad C */
    uint16_t ac_rpm_min, ac_rpm_max;
    /* E-Box-Luefter, Kuehlerluftklappe, Nachlauf */
    uint8_t  eb_out, eb_ein, kk_out, kk_inv, kk_clt, nl_s, nl_clt;
    /* Anlasser und Wegfahrsperre */
    uint8_t  st_on, st_kuppl, st_max_s, st_pause_s, wfs_on;          /* st_on 1 = solange betaetigt, 2 = Startautomatik */
    uint16_t st_rpm;
    /* Leerlauf */
    uint8_t  ll_ub_v10, ll_ub_n10, ll_fahr_n10;  /* Anhebung bei schwacher Batterie bzw. eingelegter Fahrstufe */
    uint8_t  ll_zw_p, ll_zw_max, ll_res, ll_res_luft;   /* 0,1 Grad je 100/min; 0,1 Grad; Momentenreserve 0,1 Grad und Mehrluft % */
    uint8_t  ll_dash, ll_dash_ds, ll_lern;       /* Schubluft % und Abbau 0,1 s; 1 = Vorsteuerung lernen */
    uint8_t  ll_step[4], ll_step_n;              /* Schrittmotor: vier Schaltausgaenge, Schritte / 2 */
    /* Geschwindigkeitsregelung, Hoechstgeschwindigkeit, Drehzahlgrenzen */
    uint8_t  gra_on, gra_vmin, gra_vmax, gra_kp, gra_ki, gra_max;
    uint8_t  vmax, rev_gang[7];                  /* km/h; Grenze je Gang in 100/min, 0 = keine */
    k4_t     rev_kalt;                           /* Oel- bzw. Wassertemperatur -> Drehzahlgrenze */
    /* Momentengefuehrte Laststeuerung (nur E-Gas und tq_on) */
    uint8_t  mf_on, mf_kp, mf_ki, mf_max;        /* Regelanteile; groesstes Moment % */
    kf_t     mf_pedal;                           /* Drehzahl x Pedal % -> Wunschmoment % von tq_max_nm */
    kf_t     mf_dk;                              /* Drehzahl x Moment % -> Klappe % */
    uint8_t  mon_on, mon_tol, mon_ds;            /* Ueberwachung Ist- gegen zulaessiges Moment: %, 0,1 s */
    /* Adaptionen */
    uint8_t  la_on, la_max, la_last;             /* Gemisch: groesste Korrektur %, Grenze Leerlauf/Teillast (Last) */
    int8_t   la_clt;
    uint8_t  kal_on, kal_max;                    /* Klopfadaption (Oktanzahl), 0,1 Grad */
    uint8_t  dk_lern;                            /* Drosselklappen-Nullpunkt und Rueckstellfeder nach Zuendung ein pruefen */
    /* Diagnosen */
    uint8_t  aus_on, aus_rate, aus_cut;          /* Aussetzer: Grenze in Promille der Zuendungen; 1 = Zylinder abschalten */
    k4_t     aus_thr;                            /* 1/min -> Schwelle Laufunruhe, Promille der Segmentzeit */
    uint8_t  kat_on, kat_stim;                   /* Katalysator: Zwangsanregung 0,001 Lambda */
    uint16_t kat_mv;                             /* zulaessige Schwankung hinter dem Kat */
    uint16_t diag;                               /* DG_...: Plausibilitaeten */
    uint8_t  wd_s10, wd_clt;                     /* Thermostat: nach n x 10 s Fahrt mindestens so warm */
    uint8_t  mil_out, obd_on;                    /* Motorkontrollleuchte; OBD-Dienste mit 10400 Baud */
    uint32_t mil_maske[2];                       /* Bit je Fehlernummer: Leuchte ein */
    /* Bauteilschutz: Abgastemperaturmodell */
    uint8_t  bt_on, bt_tau_s, bt_fett;           /* Anfettung 0,001 Lambda je 10 Grad */
    uint16_t bt_max;
    kf_t     bt_kf;                              /* Drehzahl x Last -> Abgastemperatur / 4 */
    /* Fahrbarkeit */
    uint8_t  ar_p, ar_max, ls_ret, ls_ms10;      /* Antiruckel 0,1 Grad je 10/min je 10 ms; Lastschlag 0,1 Grad, Dauer 10 ms */
    uint8_t  schub_ms10, schub_fett, schub_fett_ds;     /* Schub: Verzoegerung; danach anfetten %, 0,1 s */
    int8_t   schub_clt;
    uint8_t  mz_n; uint16_t mz_rpm;              /* Mehrfachzuendung: zusaetzliche Funken bis Drehzahl */
    int8_t   zyl_ti[MAXCYL], zyl_zw[MAXCYL];     /* je Zylinder: Menge 0,5 %, Zuendwinkel 0,1 Grad (+ = frueher) */
    /* Zweite Lastquelle: Mischung und Rueckfall bei Sensorfehler, eigenes Fuellungskennfeld */
    uint8_t  last2;                              /* L2_OFF, L2_MAP, L2_ALPHAN */
    k4_t     last2_mix;                          /* 1/min -> Anteil % */
    map_t    ve2;
    /* Lambdaquelle, Frequenzeingang, weitere Fuehler, Nockenrad mit mehreren Zaehnen */
    uint8_t  lam_src; uint16_t lam_v0, lam_v5;   /* LQ_...; Lambda * 1000 bei 0 V und 5 V */
    uint8_t  fq_use, fq_ch; uint16_t fq_ppkm;    /* FQ_...; TPU_A 10 oder 12; Impulse je km */
    uint8_t  ch_kaus, ch_ecu, vvt_mehr;          /* Kuehleraustritt, Steuergeraet; 1 = Geberrad mit weiteren Zaehnen */
    k4_t     ecu_ntc;                            /* Wandlerwert -> Grad C */
    k4_t     led_kalt, led_n;                    /* M3-Kombi: Oeltemperatur bzw. Drehzahl -> Anzahl LEDs 0..7 */
    /* Lichtmaschine, Lenkradtasten, Oelstand, Wegimpulse (hw/bus.c) */
    k4_t     baro_kl;                            /* Umgebungsdrucksensor: Wandlerwert -> kPa */
    k4_t     bsd_ug;                             /* Lichtmaschine: Ansaugluft Grad C -> Spannung 0,1 V */
    uint8_t  ch_baro, bsd_on, bsd_lr;            /* ch_baro = ch_clt: ohne Sensor; Lastaufnahme 0..3 */
    uint8_t  mfl_on, ol_on;                      /* Lenkradtasten; Oelstand: 1 = Dauer high, 2 = low */
    /* Saugrohrmodell (hw/saugrohr.c): SM_...; Volumen 0,01 l; Abgleich auf den HFM (Verstaerkung); reduzierte Flaechen in
     * 0,01 cm2 ueber der Klappe in 0,1 % bzw. bei ganz offenem Leerlaufsteller. Fuellung: ve ueber dem Saugrohrdruck in kPa */
    uint8_t  sm_on, sm_abgl; uint16_t sm_vol, sm_isa;
    curve_t  sm_area;
    uint8_t  swe_on, swe_n;                      /* Schlechtwegerkennung: sperrt die Aussetzererkennung; Zahl je 100 Zuendungen */
    /* Zweites Fuellungskennfeld fuer das Saugrohrmodell: Nockenwellen in Ruhelage (VANOS aus, kalt, Ausfall). Ueberblendet
     * mit ve nach der gemessenen Verstellung im Verhaeltnis zum Soll aus vvt_map_in und vvt_map_ex; ohne Messung Ruhelage */
    uint8_t  sm_ruhe;                            /* 1 = zweites Kennfeld benutzen */
    map_t    ve_ruhe;                            /* % ueber Drehzahl und Saugrohrdruck in kPa */
    /* Anfahrhilfe (Handschalter): bei getretener Kupplung gilt mindestens die Drehzahl ll_cs_n10,
     * aber erst ll_cs_s nach dem Start und nur bis ll_cs_vss (Ausschalten 6 km/h darueber). 0 = aus. */
    uint8_t  ll_cs_n10;                          /* Mindest-Solldrehzahl in 10/min */
    uint8_t  ll_cs_s;                            /* fruehestens so lange nach dem Start, s */
    uint8_t  ll_cs_vss;                          /* bis zu dieser Geschwindigkeit, km/h */
    /* Aussetzersperre bei leerem Tank: ein fast leerer Tank laesst den Motor aussetzen, das ist kein Defekt.
     * aus_tank_ch nennt den CAN-Empfangskanal mit dem Tankinhalt (z. B. CH_AUX1), aus_tank_min die Schwelle.
     * Unter der Schwelle wird die Aussetzererkennung ausgesetzt. aus_tank_ch = 0: aus. */
    uint8_t  aus_tank_ch;                         /* Kanal-Id (CH_*) mit dem Tankinhalt, 0 = aus */
    uint8_t  aus_tank_min;                        /* darunter keine Aussetzererkennung, Einheit wie der Kanal */
    /* OBD-Dienst 09 (Fahrzeuginformation): Fahrgestellnummer als Konfigurationswert. Leer (vin[0] == 0): Dienst aus. */
    char     vin[17];
    /* Vertauschte Lambdasonden (diag_tausch): eine Bank kurz fetter, die andere magerer; folgt jede Sonde ihrer Bank? */
    uint8_t  lt_on, lt_amp, lt_ds;               /* Test ein; Prozent; Halbperiode 0,1 s */
    int8_t   tev_iat;                            /* Tankentlueftung erst ab dieser Ansauglufttemperatur */
    /* Rev-Match (hw/revmatch.c): Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Die Uebersetzungen
     * sind gear_rpm und gear_tol der Gangerkennung. Pedal 0,1 %, Zeiten 10 ms, Drehzahlen 1/min oder 10/min */
    uint16_t rm_nmax;                            /* hoechste Zieldrehzahl */
    uint8_t  rm_on;                              /* 0 aus, 1 ein, 2 nur mit Tempomat-Hauptschalter, 3 nur mitloggen */
    uint8_t  rm_trig, rm_gaenge;                 /* Bit 0 Bremse, 1 Pedaltipp; Bit 0..4: 2-1, 3-2, 4-3, 5-4, 6-5 */
    uint8_t  rm_zu, rm_tipp;                     /* Pedal losgelassen bis; angetippt ab (im Gasstoss: Abbruch) */
    uint8_t  rm_t_tipp, rm_t_kuppl, rm_t_max, rm_t_bremse;       /* laengster Tipp; Zeitfenster; laengster Gasstoss; Warten vor Bremse */
    uint8_t  rm_t_pruef, rm_t_nach, rm_t_vor;    /* Kupplungspruefung; Nachlauf der Freigabe; Vorhalt */
    uint8_t  rm_n_pruef, rm_vmin, rm_vmax, rm_nmin;              /* 10/min; km/h; km/h; 10/min */
    int8_t   rm_clt;                             /* ab dieser Kuehlmitteltemperatur */
    uint8_t  rm_band, rm_ueber;                  /* 1/min: Umschaltpunkte fuer den Zuschlag */
    uint8_t  rm_nm, rm_halt, rm_reserve;         /* Zuschlag, Zuschlag kurz vor dem Ziel, Reserve der Ueberwachung in Nm */
    /* 8 oder 12 Zylinder: je zwei mit 360 Grad Abstand an einem Ausgang (Doppelfunkenspule, zwei Duesen). ncyl, cyl_tdc
     * (0..3599) und alles je Zylinder zaehlen dann Ausgaenge; Luftmasse, Menge und Moment rechnen mit ncyl * 2. */
    uint8_t  zyl_paar;                           /* 1 = zwei Zylinder je Ausgang */
    uint8_t  tq_up_nm;                           /* Zwischengas ueber CAN: hoechstens so viel Moment, Nm */
    /* Klopfregelung mit Kennfeldern (Version 27). Alles 0 = Verhalten wie Version 26 */
    uint8_t  knk_kf;                             /* 1 = Schwelle aus knk_thr_kf statt knk_thr */
    uint8_t  knk_win;                            /* 1 = Messfenster aus knk_win_a und knk_win_l statt knk_start und knk_len */
    kf_t     knk_thr_kf;                         /* Schwelle ueber Drehzahl und Last, 2 % des Grundpegels je Schritt */
    int8_t   knk_zyl[MAXCYL];                    /* Aenderung der Schwelle je Zylinder, %; negativ = empfindlicher */
    curve_t  knk_win_a, knk_win_l;               /* 1/min -> Beginn nach OT, Laenge; 0,1 Grad */
    uint8_t  knk_dyn_last, knk_dyn_tps;          /* schneller Wechsel ab so viel Prozent Last bzw. Klappe gegen das Mittel, 0 = aus */
    uint8_t  knk_dyn_ms10, knk_dyn_thr;          /* Dauer in 10 ms; Zuschlag auf die Schwelle in % des Grundpegels, 255 = nicht werten */
    uint8_t  knk_nachf;                          /* Grundpegel folgt auch in klopfenden Fenstern, n/256 je Fenster, 0 = nie */
    uint8_t  kal_zyl;                            /* feine Adaption (kal_on 2): hoechstens so viel je Zylinder, 0,1 Grad */
    /* Oktan: Grundzuendwinkel zwischen adv (Faktor 0) und adv2 (Faktor 100 %) */
    uint8_t  ron_on, ron_start;                  /* 0 aus, 1 fester Faktor, 2 gelernt; Faktor in 0,5 % */
    uint8_t  ron_last, ron_s;                    /* hoeher lernen erst ab dieser Last in %; so viele ruhige Sekunden je 1 % */
    /* Klopfverfahren wie in der Serie (Version 28). Alles 0 = Verhalten wie Version 27 */
    uint8_t  knk_gp;                             /* 1 = Grundpegel wie Serie: steht bei zwei Klopfern in Folge, ab dem dritten folgt er voll */
    uint8_t  knk_gp_n, knk_gp_dyn;               /* so schnell folgt er, n/256 je Fenster: normal, im schnellen Wechsel */
    uint8_t  gst_on;                             /* 1 = vorbeugende Ruecknahme beim Gasstoss, nur mit knk_on */
    curve_t  knk_dyn_n;                          /* mit knk_gp: schneller Wechsel ab Drehzahlaenderung in 1/min je s ueber der Drehzahl, 0 = aus */
    k4_t     knk_dyn_l, knk_dyn_z;               /* mit knk_gp, ueber der Drehzahl: ab Lastanstieg in % je Zuendung (0 = aus); Dauer in Zuendungen */
    k4_t     gst_gas, gst_druck;                 /* Ausloeser ueber der Drehzahl: Klappe in % je s; Saugrohrdruck in kPa je s; 0 = aus */
    kf_t     gst_zw;                             /* Ruecknahme ueber Drehzahl und Last, 0,1 Grad */
    k4_t     gst_iat98, gst_iat91;               /* Ansaugluft Grad C -> Anteil %, bei Oktanfaktor 100 % bzw. 0 % */
    k4_t     gst_v;                              /* km/h -> Anteil %; ohne Geschwindigkeit gilt der erste Wert */
    k4_t     gst_dly, gst_act, gst_wait;         /* ueber der Drehzahl, in Zuendungen: Verzoegerung, volle Wirkung, Pause danach */
    k4_t     gst_inc;                            /* ueber der Drehzahl: Abbau in 0,01 Grad je Zuendung */
    sw_t     sw_ron;                             /* Schalter oder Taster: gelernten Oktanfaktor vergessen */
    uint8_t  ron_tank_l;                         /* steigt der Tankinhalt (aus_tank_ch) im Stand um mehr als das, dasselbe; 0 = aus */
    uint8_t  ron_tank_ds;                        /* so lange muss der Tankinhalt dafuer ruhig stehen, 0,1 s */
    /* Gang 7 und 8 (ab Version 30, am Ende angehaengt, damit aeltere Dateien passen); Bedeutung wie gear_rpm, boost_gear, rev_gang */
    uint16_t gear_rpm78[2];
    uint8_t  boost_gear78[2], rev_gang78[2];
    /* ab Version 31: spaetester Zuendwinkel beim Momenteneingriff ueber Drehzahl und Last, (Grad + 16) * 4 wie tq_mbt */
    uint8_t  tq_adv_on;
    kf_t     tq_adv_kf;
    /* ab Version 32: Grenze des Zwischengas-Moments ueber CAN nach Drehzahl, Nm (zusaetzlich zu tq_up_nm, 250 = ohne) */
    curve_t  tq_up_lim;
} cfg_t;

#define GANG_R 255      /* gear_can: Getriebe meldet Rueckwaertsgang (kein Vorwaertsgang, nichts aus v/n schaetzen) */
#define GAENGE 8
#define CAN_NSPEZ (CH_SPEZ_END - CH_TQAIR)
static inline unsigned gang_rpm(const cfg_t *g, int i)  { return i < 6 ? g->gear_rpm[i] : g->gear_rpm78[i - 6]; }   /* i = Gang - 1 */
static inline unsigned gang_boost(const cfg_t *g, int n) { return n < 7 ? g->boost_gear[n] : g->boost_gear78[n - 7]; }   /* n = Gang, 0 = unbekannt */
static inline unsigned gang_rev(const cfg_t *g, int n)   { return n < 7 ? g->rev_gang[n] : g->rev_gang78[n - 7]; }
enum { SM_AUS, SM_ANZEIGE, SM_FUEHRT };           /* aus; nur rechnen und anzeigen; Zylinderluftmasse aus dem Modell */
enum { L2_OFF, L2_MAP, L2_ALPHAN };
/* LSU 4.2 am CJ120; fertiger Breitbandregler 0..5 V; Sprungsonde; ueber CAN (AUX2, AUX3) */
enum { LQ_CJ120, LQ_ANALOG, LQ_SPRUNG, LQ_CAN, LQ_N };
enum { FQ_OFF, FQ_ETH, FQ_VSS };
#define FQ_X4_22 22          /* fq_ch: X60004-22, Wegimpulse wie Serie, 24992 je km */
#define DG_KUEHL  0x01       /* Thermostat und springender Wasserfuehler */
#define DG_BREMSE 0x02
#define DG_KUPPL  0x04
#define DG_VSS    0x08
#define DG_CAN    0x10
#define DG_GEMISCH 0x20
#define DG_LL     0x40
#define DG_GEBER  0x80       /* Nocken- und Kurbelgeber */
#define DG_ENDST  0x1000     /* Rueckmeldung der Endstufenbausteine */
#define DG_LAST   0x100      /* HFM gegen Ersatzkennfeld */
#define DG_GEN    0x200      /* Ladespannung */
#define DG_SL     0x400      /* Sekundaerluft ueber die Lambdasonde */
#define DG_TEV    0x800
#define GF_LT1    0x01       /* Bedingung 1: kleiner statt groesser */
#define GF_LT2    0x02
#define GF_OR     0x04       /* eine der beiden genuegt */
#define GF_INV    0x08
#define GF_PWM    0x10
#define GF_ALWAYS 0x20       /* auch bei stehendem Motor */
#define GV_GEAR   100        /* Gang aus der Firmware */
#define GV_INPUT  101        /* Schalter sw_aux */
enum { PS_OFF, PS_AN, PS_CAN };
enum { TQ_OFF, TQ_PCT, TQ_NM };
#define PR_LEAN 1            /* engine_t.prot */
#define PR_OILP 2
#define PR_OILT 4

/* Frei zuordenbare Ausgaenge, benannt nach dem Steckerpin */
enum { OUT_NONE,
       OUT_X4_10, OUT_X4_3, OUT_X3_6, OUT_X3_7,                       /* TPU */
       OUT_X4_4, OUT_X3_21, OUT_ISA_A, OUT_ISA_B,                     /* MIOS PWM */
       OUT_VANOS0, OUT_VANOS1, OUT_X2_1, OUT_X2_2, OUT_X2_6, OUT_X2_12,   /* MIOS MDASM */
       OUT_X3_40, OUT_X3_39, OUT_X4_18, OUT_X4_19, OUT_X4_2,          /* nur ein/aus (SPI) */
       OUT_X4_20, OUT_X4_30, OUT_X4_29, OUT_X4_21,
       OUT_X3_12,                                                     /* Thermostatheizung (SPI) */
       OUT_X4_17,                                                     /* Drehzahlsignal (TPU_B 9) */
       OUT_N };
#define OUT_N_TPU 5            /* die ersten vier und OUT_X4_17 */

typedef struct { uint16_t map_kpa, vbat_mv; int16_t clt_c, iat_c; uint8_t tps_pct, pedal_pct, etc_fault;
                 uint8_t hfm_fail; uint16_t maf_mg, load_pct;
                 uint16_t sw; uint8_t vss_ok, map_fail; uint16_t vss;
                 uint8_t gear_can, eth_ok, eth, whl_ok, egt_ok; int16_t egt; uint16_t whl[4];
                 uint8_t tq_ok; int16_t tq_val; uint8_t tq_up_ok; int16_t tq_up_val; uint8_t tq_air_ok; int16_t tq_air_val; } sensors_t;   /* HFM: je Zylinder; Fuellung */
static inline uint16_t ec_load(const cfg_t *g, const sensors_t *s)
{ return g->load_mode == LM_ALPHAN ? s->tps_pct : g->load_mode == LM_HFM ? s->load_pct : s->map_kpa; }

enum { CH_IDLE, CH_ARMED, CH_ON };
typedef struct {               /* ein geplanter Puls; die Hardware (TPU) fuehrt ihn aus */
    uint8_t  state;
    uint32_t t_on, t_off;
    uint32_t target;           /* Ziel-Gesamtwinkel, sperrt Doppelausloesung */
} chan_t;

enum { SYNC_NONE, SYNC_HALF, SYNC_FULL };
typedef struct {
    const cfg_t *cfg;
    uint8_t  sync, idx, limit, dfco, ocut;      /* ocut: Ueberdruck-Abschaltung */
    uint8_t  rej, wasgap;      /* Selbstheilung der gelernten Zahnzeit */
    uint8_t  early;            /* letzter Zahn kam auffaellig frueh */
    uint32_t t_prev;           /* Zeit des Zahns davor */
    uint16_t tang;             /* 0,1 Grad je Teilung, 0 = Geberrad unzulaessig */
    uint8_t  present, missing;
    uint32_t slow_per;         /* Zahnzeit bei 600/min */
    uint16_t edges;
    uint32_t t_last, per;      /* Ticks je 10 Grad */
    uint32_t angle;            /* laufender Gesamtwinkel, 0,1 Grad */
    uint32_t sync_losses, noise, run_ms;
    uint32_t t_gap, rev_ticks;   /* Dauer der letzten Umdrehung */
    uint16_t rpm, pw_us, dwell_us, dead_us;
    uint8_t  duty;             /* Duesen-Tastgrad in Prozent, ueber 85 ist zu viel */
    int16_t  adv;
    uint8_t  tps_old, tps_ms;
    uint16_t ae_us, ae_ms;
    uint8_t  fuel_pump;
    uint8_t  ncyl;             /* 0 = Zylinderangaben unzulaessig */
    uint8_t  zyl;              /* wirkliche Zylinderzahl: ncyl oder ncyl * 2 */
    int16_t  retard[MAXCYL];   /* Klopfruecknahme je Zylinder, 0,1 Grad */
    int16_t  trim[MAXCYL];     /* Gemischkorrektur je Zylinder, Promille */
    chan_t   ign[MAXCYL], inj[MAXCYL];
    /* Phase ueber 720 Grad */
    uint8_t  rev;              /* 0/1: erste oder zweite Umdrehung des Arbeitsspiels */
    uint8_t  cam_ok, cam_age;  /* passende Flanken in Folge (ab 2 gueltig), Umdrehungen seit der letzten */
    uint8_t  seq, seq_ok;      /* sequentiell aktiv / nach den Zylinderangaben moeglich */
    uint8_t  iseq[MAXCYL];     /* Betriebsart je Duese (folgt seq nach dem naechsten Puls) */
    uint16_t last_ang;         /* Kurbelwinkel am letzten Zahn */
    uint16_t cam_edge;         /* zuletzt gemessener Flankenwinkel, 0..3599 (zum Einstellen) */
    uint16_t cam_count;
    uint16_t win_early, win_late;   /* Nockenfenster, um den Verstellbereich erweitert */
    uint16_t scut;             /* Anteil ausfallender Funken, 0..256 */
    uint8_t  fcut;             /* 1: der Anteil scut gilt der Einspritzung statt dem Funken (Momenteneingriff) */
    uint16_t fsum;             /* gleichmaessige Verteilung der ausgeblendeten Einspritzungen */
    uint16_t lfsr;             /* Zufallsfolge, damit nicht immer derselbe Zylinder ausfaellt */
    uint16_t cuts;             /* ausgelassene Funken (Anzeige) */
    uint8_t  lim, hard;        /* LIM_...: eingreifend / mit Hysterese an der Grenze */
    uint8_t  lc_on, fs_on; uint16_t sw_old;
    uint16_t lc_ms, fs_ms, fs_lim;
    uint8_t  gear, gear_new, gear_ms;
    uint8_t  eth, eth_seen;    /* Ethanolanteil fuer die Menge */
    uint16_t eth_ramp;         /* 0,01 %: fuer Zuendung und Ladedruck, steigt nur langsam */
    uint8_t  eth_bonus, eth_tick;
    uint8_t  boost_pct;        /* Ueberdruck in % (Gang, Kennfeld, Ethanol) */
    uint8_t  map2, als_on;
    uint8_t  ron;              /* wirksamer Oktanfaktor, 0,5 % */
    uint8_t  gst;              /* vorbeugende Ruecknahme beim Gasstoss, 0,1 Grad */
    int16_t  tc_slip;          /* gemessener Schlupf % */
    uint16_t als_ms, als_wait;
    uint8_t  wf_valid;
    int16_t  wf_pct;           /* Wandfilm-Korrektur in % (Anzeige) */
    uint32_t wf_film, wf_ang;  /* us Einspritzzeit je Zylinder; Winkel des letzten Arbeitsspiels */
    uint8_t  prot, prot_cut, baro;   /* vom Motorschutz; baro in kPa, 0 = unbekannt */
    uint16_t prot_rpm;
    uint16_t req_us;           /* wirksame Einspritzzeit bei 100 % Fuellung (Anzeige) */
    uint16_t tq_nm, tq_ret, tq_ms;   /* Moment (Schaetzung), Ruecknahme durch Anforderung, Dauer */
    uint8_t  tq_pct;
    int8_t   lam_ofs[2];       /* Sollwertkorrektur je Bank durch die Nachkatsonde, 0,001 */
    uint16_t tqi_nm, tql_nm;                     /* Modell: indiziertes Moment, Verlustmoment */
    int16_t  tqo_nm;                             /* Kupplungsmoment ohne Getriebeeingriff, im Schub negativ */
    int16_t  oil_c; uint8_t oil_ok;              /* vom Motorschutz */
    uint8_t  tq_d0_10, tq_lf;                    /* Modell: Abstand zum Optimum in Grad, Verlust in % von indiziert */
    int16_t  gp_adv;           /* Wirkung der freien Ausgaenge: 0,1 Grad und % */
    int8_t   gp_fuel;
    uint8_t  blip, blip_lock;  /* Zwischengas: Klappe %, gesperrt bis die Anforderung endet */
    uint16_t blip_ms, blip_wait;
    uint8_t  rm_dk;            /* Rev-Match: Mindestklappe %, aufgerundet; 0 = kein Gasstoss */
    uint16_t offen;            /* Bit 0..5 Zuendung, 6..11 Einspritzung: Puls geplant oder laufend (Stand letzter Zahn) */
    /* von den Serienfunktionen (hw/serie.c ...) */
    int16_t  sf_adv;           /* 0,1 Grad */
    uint16_t sf_fuel;          /* Menge in Promille */
    int16_t  lam_soll;         /* Aenderung des Wunsch-Lambdas, 0,001 */
    uint16_t rev_kap;          /* zusaetzliche Drehzahlgrenze, 0 = keine */
    int8_t   zw[MAXCYL];       /* Zuendwinkel je Zylinder, + = frueher */
    uint8_t  zaus;             /* Bit je Zylinder: kein Kraftstoff */
    uint8_t  sperre, lam_halt; /* Wegfahrsperre; Lambdaregler anhalten */
    uint16_t schub_ms;
    uint8_t  mz[MAXCYL];       /* noch ausstehende Zusatzfunken */
    /* Segmentzeiten fuer die Aussetzererkennung */
    uint8_t  segz, seg_n;      /* Versatz in Zaehnen, 0xFF = nicht moeglich; Zaehler */
    uint32_t segmask[4], seg_t, seg_dt;
    uint16_t seg_ang;
} engine_t;

void ec_init(engine_t *e, const cfg_t *cfg);
void ec_tooth(engine_t *e, uint32_t now);                      /* je Zahnflanke (Interrupt) */
int32_t ec_angle(const engine_t *e, uint32_t t);              /* Kurbelwinkel zum Zeitpunkt t, 0..7199, -1 = unbekannt */
void ec_cam(engine_t *e, uint32_t t);                          /* je gewaehlter Nockenflanke */
void ec_pause(engine_t *e);
void ec_1ms(engine_t *e, const sensors_t *s, uint32_t now);    /* Hintergrundrechnung */
int16_t curve_get(const curve_t *c, int16_t x);
int16_t k4_get(const k4_t *c, int16_t x);
unsigned kf_get(const kf_t *m, unsigned rpm, unsigned load);
uint32_t map_get16(const map_t *m, uint16_t rpm, uint16_t load);        /* in 1/16 */
uint16_t map_get(const map_t *m, uint16_t rpm, uint16_t load);
int zw_get(const zmap_t *m, uint16_t rpm, uint16_t load);                 /* 0,1 Grad, darf negativ sein */
int zw_basis(const engine_t *e, uint16_t rpm, uint16_t load);             /* wirksamer Grundwinkel aus adv und adv2, 0,1 Grad */
int lam_get(const cfg_t *g, uint16_t rpm, uint16_t load);                  /* Lambda-Soll * 1000 */
unsigned drehzahlgrenze(const engine_t *e, int etc_fault, int hfm_fail);   /* 1/min */

#endif
