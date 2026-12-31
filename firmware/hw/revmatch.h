/* Rev-Match (Zwischengas beim Runterschalten, Handschalter). Schnittstelle des Kerns rm_step nach dem
 * Rev-Match-Uebergabedokument vom 30.12.2026, dazu der Anschluss an diese Firmware (revmatch.c).
 * Nur Modell und Emulator, nie am Fahrzeug. Author: DanielF1978 */
#ifndef REVMATCH_H
#define REVMATCH_H
#include <stdint.h>

typedef struct {              /* Eingaenge, alle vom selben 10-ms-Schritt */
  uint16_t n;                 /* Motordrehzahl, 1/min */
  uint16_t v;                 /* Fahrgeschwindigkeit, 1/128 km/h, ungefiltert */
  int16_t  acc;               /* Aenderung von v je 10 ms, 1/128 km/h, bremsen = negativ; 0 = unbekannt */
  uint8_t  pedal;             /* Fahrpedal, 100/256 % */
  uint8_t  clutch;            /* 1 = Kupplung getreten */
  uint8_t  brake;             /* 1 = Bremse sicher betaetigt (beide Bremskontakte) */
  uint8_t  warm;              /* 1 = Kuehlmittel ueber Mindesttemperatur */
  uint8_t  enable;            /* 1 = vom Fahrer bzw. per Schalter freigegeben */
  uint8_t  inhibit;           /* 1 = sofort abbrechen (Fehler, Ueberwachung, Automatikgetriebe) */
  uint8_t  busy;              /* 1 = Launch Control o. ae. aktiv: nicht ausloesen */
} rm_in_t;

typedef struct {              /* Ausgaenge */
  uint8_t  active;            /* 1 = Momentenanforderung gueltig (Gasstoss) */
  uint8_t  release;           /* 1 = Freigabe an die Ueberwachung halten (Gasstoss und Nachlauf) */
  uint8_t  torque_add;        /* Zuschlag zum Verlustmoment, Nm (indiziert) */
  uint16_t target;            /* Zieldrehzahl, 1/min (Log) */
} rm_out_t;

typedef struct {              /* Kalibrierung; Zeiten in 10-ms-Schritten */
  uint8_t  trig;              /* Bit 0: Bremse + Kupplung, Bit 1: Pedaltipp */
  uint8_t  shift_en;          /* Bit 0: 2-1, 1: 3-2, 2: 4-3, 3: 5-4, 4: 6-5 */
  uint8_t  pedal_released, pedal_tap;     /* 100/256 % */
  uint16_t t_tap, t_clutch, t_max, t_brake_dly, t_fail, t_tail, t_lead, t_delay;
  uint16_t v_min, v_max;      /* km/h */
  uint16_t n_min, n_max;      /* 1/min */
  uint16_t band, over;        /* 1/min */
  uint16_t n_fail;            /* 1/min */
  uint8_t  tq_rise, tq_hold;  /* Nm */
  uint8_t  tol;               /* % */
  int16_t  acc_max;           /* 1/128 km/h je 10 ms */
  uint16_t ratio[6];          /* 1/min je km/h, x10, Gang 1..6; 0 = Gang fehlt */
} rm_cal_t;

enum { RM_IDLE, RM_BLIP, RM_TAIL };
enum { RM_B_OK, RM_B_OFF, RM_B_INHIBIT, RM_B_CLUTCH, RM_B_TIME, RM_B_COND, RM_B_BUSY,
       RM_B_GEAR, RM_B_TARGET, RM_B_TRIG, RM_B_NORISE, RM_B_DONE };

typedef struct {              /* Zustand; mit rm_init vorbelegen */
  uint8_t  state, block, cs_old, gear, cand, stable, age, armed, done, tap, trig, count;
  uint16_t n_old, n_start, t_clutch, t_act, t_tap;
  int32_t  v; int16_t acc, rate;
} rm_state_t;

/* weitere Sperrgruende dieser Firmware */
enum { RM_B_EGAS = 12, RM_B_TEMPO, RM_B_MODELL, RM_B_AUTOMATIK };

typedef struct {
    rm_state_t s;
    uint32_t t_10;                       /* naechster Aufruf */
    uint32_t fq_t0;                      /* Zeitstempel und Zaehler der letzten Auswertung */
    uint16_t fq_z0, fq_z1;
    uint16_t v; int16_t acc;             /* 1/128 km/h; je 10 ms */
    uint16_t ziel, dk;                   /* Zieldrehzahl; Mindestklappe 0,1 %, 0 = kein Gasstoss */
    uint8_t  fq_leer, fq_gut;            /* 10 ms ohne Impuls; Zeitstempel gueltig */
    uint8_t  da, kup, kup_n, bre, bre_n; /* eingerichtet; entprellte Schalter */
    uint8_t  st, gang, dnm;              /* Anzeige: siehe tune.LIVE */
    uint8_t  frei, frei_t;               /* Ueberwachung: zugelassene Nm, Dauer in 10 ms */
} revm_t;

struct fw_s;
void revmatch(struct fw_s *f);           /* alle 10 ms, gerufen aus serie_1ms */
#endif
