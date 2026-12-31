/* Serienfunktionen der MS45.1, die nicht zum Motorkern gehoeren: serie.c (Aggregate, Leerlauf, Start, Nachlauf),
 * fahr.c (Geschwindigkeit, momentengefuehrte Laststeuerung, Ueberwachung), diag.c (Adaptionen, Aussetzer, Kat,
 * Plausibilitaeten, OBD-Zustand). Alles eigene Verfahren, kein Seriencode. Nicht an Hardware.
 * Author: DanielF1978 */
#ifndef SERIE_H
#define SERIE_H
#include "../engine.h"
#include "tpu.h"

/* Ausgaenge der Serienfunktionen (func_t.sfo) */
enum { SO_TEV, SO_SLP, SO_SLV, SO_AC, SO_EB, SO_KK, SO_MIL, SO_ST, SO_N = SO_ST + 4 };

/* Lernwerte, im EEPROM ab 0x0960 */
#define AD_BASE 0x0960u
typedef struct {
    uint8_t  kopf[4];                    /* 'A','D', Pruefsumme, Version */
    int16_t  mul[2], add[2];             /* Gemisch je Bank: 0,1 Promille; us */
    int16_t  ll[2];                      /* Leerlaufluft ohne / mit Klima, 0,1 Promille */
    int16_t  null[2];                    /* Klappenpotis: Abweichung vom eingestellten Nullpunkt */
    uint8_t  kal[9];                     /* Klopfadaption je Bereich (Drehzahl x Last), 0,1 Grad */
    uint8_t  frei[3];
} lern_t;                                /* 32 Byte */

/* Feine Klopfadaption und Oktanfaktor, im EEPROM ab 0x0980 (freie 64 Byte vor dem Fehlerspeicher) */
#define KL_BASE 0x0980u
#define KLN      8                       /* Stuetzstellen Drehzahl (klopf_n in serie.c) */
#define KLL      6                       /* Stuetzstellen Last */
typedef struct {
    uint8_t  kopf[4];                    /* 'A','F', Pruefsumme, Version */
    uint8_t  kal[KLL][KLN];              /* Ruecknahme je Stuetzstelle, 0,1 Grad */
    uint8_t  zyl[6];                     /* zusaetzlich je Zylinder, 0,1 Grad */
    uint8_t  ron;                        /* gelernter Oktanfaktor in 0,5 % + 1, 0 = noch nichts gelernt */
    uint8_t  tank;                       /* letzter Tankinhalt im Stand, 0 = unbekannt */
    uint8_t  frei[4];
} klopf_t;                               /* 64 Byte */

/* OBD-Zustand je Fehler: 0 kein, 1 anstehend (ein Fahrzyklus), 2..4 bestaetigt und Leuchte ein (0..2 gute Zyklen),
 * 5..45 Leuchte aus, Alterung ueber Warmlaeufe */
#define OBD_BASE 0x0FC0u
#define NOBD     49
typedef struct {
    uint8_t  kopf[4];
    uint8_t  st[NOBD];
    uint8_t  fr_nr, fr_rpm, fr_last, fr_clt, fr_kmh, fr_lam;   /* Umgebungswerte: Fehler + 1, 1/min / 50, %, Grad + 40, km/h, Lambda / 0,01 */
    uint8_t  bereit;                     /* Bit je Pruefung, die seit dem Loeschen gelaufen ist */
} obd_t;                                 /* 60 Byte */

#define NSEG 13                          /* Fenster der Laufunruhe: hoechstens 2 * 6 + 1 Segmente */
typedef struct {
    lern_t   ad;
    obd_t    obd;
    klopf_t  kl;
    uint8_t  nv_kl, ron_z;               /* wie nv_ad; ruhige Sekunden seit dem letzten Schritt */
    uint8_t  gst_st, gst_max;            /* vorbeugende Ruecknahme: GST_...; groesster Kennfeldwert der Verzoegerung */
    uint8_t  kd_t, kd_i, kd_an, kd_l, kd_p[3];      /* schneller Wechsel: Teiler, Ringplatz, Drehzahl aendert sich schnell, letzte Last, Klappe */
    int16_t  gst, gst_z;                 /* 0,01 Grad; Zuendungen bis zum naechsten Schritt */
    uint16_t kd_n[3];
    int32_t  kd_druck; int16_t kd_ds;    /* Saugrohrdruck 1/16 hPa und sein Anstieg */
    uint32_t kd_w;                       /* Gesamtwinkel der letzten gezaehlten Zuendung */
    uint8_t  tank_neu, tank_v, tank_t;   /* Stand nach der Fahrt neu merken; beobachteter Wert, ruhig seit 0,1 s */
    uint8_t  ron_sw, ron_grund, ron_weg; /* Schalter war betaetigt; letztes Ruecksetzen RG_... und Zahl seit dem Einschalten */
    uint16_t kn_alt;                     /* Klopfzaehler vor einer Sekunde */
    uint8_t  mil, mil_st, mil_n;              /* Leuchte jetzt an; ein bestaetigter Fehler verlangt sie */
    uint8_t  fremd;                      /* Bit 0/1/2: im EEPROM stehen dort fremde Daten, nie beschreiben */
    uint8_t  boot;                       /* 10 ms seit dem Einschalten, bis 50 */
    uint8_t  swe_z, swe_s, swe_zyl, swe_aktiv;    /* Schlechtweg: Zuendungen im Block, stark verfruehte Segmente, betroffene Zylinder, Sperre in Bloecken */
    uint8_t  nv_ad, nv_obd;              /* zu schreiben: naechstes Byte + 1, 0 = fertig */
    uint8_t  n40;                        /* zaehlt jede 10. ms */
    /* Start, Nachlauf */
    uint8_t  lief, anl, frei, war_an, warm;
    uint8_t  tev_zu;                     /* Tankentlueftung geschlossen: Gemischadaption darf lernen */
    int16_t  clt_start;
    uint16_t t_anl, t_nach, t_kl15;      /* 10 ms */
    /* Tankentlueftung, Sekundaerluft, Katheizen, Klima */
    uint16_t tev, tev_t;                 /* Promille; 10 ms */
    uint8_t  sl, sl_ende, sl_v, kh, ac, ac_ein, eb, kk;
    uint16_t sl_t, sl_ab, ac_t;
    /* Leerlauf, Fahrbarkeit */
    int16_t  dash, adv_kh, adv_ll, adv_ar, adv_ls, trend;
    uint16_t n_alt, ub_t, gas16;
    uint8_t  ub, ls_t, war_schub, fett_t;
    int16_t  st_pos; uint8_t st_null;    /* Schrittmotor */
    /* Geschwindigkeit */
    uint16_t v16, sw_alt;
    uint8_t  gra, gra_t, pins; uint16_t gra_soll, gra_aus;
    int32_t  gra_i;
    int16_t  pmax, mf_i; uint8_t mf_soll, mon_t;
    /* Abgastemperatur, Klappe lernen */
    int32_t  teg;                        /* 1/64 Grad */
    uint8_t  bt, dk_t;
    int8_t   fq_n;
    /* Aussetzer */
    uint8_t  seg_n, seg_pos, seg_voll, seg_cyl[NSEG], aus_n[MAXCYL];
    uint16_t seg[NSEG], seg_ges;         /* Ticks / 4, Zuendungen im Fenster */
    int16_t  unruhe;
    uint16_t aus_sum;                    /* erkannte Aussetzer seit Zuendung ein */
    /* Katalysator */
    uint8_t  kat_n, kat_dir, kat_fertig; uint16_t kat_t, kat_lo[2], kat_hi[2], kat_mv[2]; uint32_t kat_sum[2];
    /* vertauschte Lambdasonden */
    uint8_t  lt_st, lt_n, lt_ok, lt_sw, lt_vers;     /* LT_...; Halbperiode; Urteile; Versuche */
    int8_t   lt_dir;                     /* +1 Bank 1 fett und Bank 2 mager, -1 umgekehrt, 0 kein Eingriff */
    uint16_t lt_t, lt_n0, lt_ref[2], lt_aus, lt_last; uint32_t lt_kn;
    int32_t  lt_sum[2]; int16_t lt_a[2], lt_d[2];
    uint8_t  cs_v;                       /* Anfahrhilfe: langsam genug */
    /* Plausibilitaeten: Zaehler in 0,1 s */
    uint8_t  t[14], br_n, bt_n, ku_n, gang_n, gang_alt;
    int16_t  clt_alt; uint16_t warm_t; uint32_t verl;
    int16_t  tev_c, tev_l; uint8_t tev_n;
    /* Frequenzeingang (fw.c) */
    volatile uint32_t fq_t, fq_t0; volatile uint16_t fq_z;
    uint16_t fq_hz10, fq_alt;
} serie_t;

struct fw_s;
void serie_init(struct fw_s *f);
void serie_1ms(struct fw_s *f);          /* verteilt die Aufgaben auf 10 Takte */
void serie_nv(struct fw_s *f, int frei); /* EEPROM: je Aufruf hoechstens 2 Byte; frei = niemand sonst schreibt */
void serie_vergessen(struct fw_s *f);    /* alle Lernwerte auf null */
enum { GST_BEREIT, GST_WARTET, GST_WIRKT, GST_ABBAU, GST_PAUSE };
enum { RG_NIE, RG_TANK, RG_SCHALTER, RG_TUNER };
void klopf_4ms(struct fw_s *f);          /* vor knk_4ms */
void oktan_neu(struct fw_s *f, int grund);       /* gelernten Oktanfaktor vergessen, weiter mit ron_start */
#define serie_mil(f) ((f)->sf.mil)            /* Motorkontrollleuchte, blinkt bei katschaedigenden Aussetzern */
void klopf_ort(const struct fw_s *f, int *r, int *ar, int *l, int *al);     /* Stuetzstellen und Anteile in 1/64 */
void obd_loeschen(struct fw_s *f);
/* fahr.c */
void fahr_gra(struct fw_s *f);
void fahr_moment(struct fw_s *f);
void fahr_wache(struct fw_s *f);
void fahr_klappe(struct fw_s *f);
/* diag.c */
void diag_init(struct fw_s *f);
void diag_lernen(struct fw_s *f);
void diag_segment(struct fw_s *f);       /* jede ms */
void diag_kat(struct fw_s *f);
enum { LT_WARTET, LT_LAEUFT, LT_GUT, LT_TAUSCH, LT_UNKLAR };
void diag_tausch(struct fw_s *f);        /* alle 10 ms */
int diag_getauscht(const struct fw_s *f);     /* Sonden vertauscht gemeldet: Gemisch nur gesteuert */
void diag_plausi(struct fw_s *f);
void diag_mil(struct fw_s *f);
void diag_zyklus(struct fw_s *f);        /* bei Zuendung aus */
#endif
