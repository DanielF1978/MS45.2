/* Zuordnung der Funktionen zu Ausgaengen und ihre Regelung. */
#ifndef FUNC_H
#define FUNC_H
#include "../engine.h"
#include "out.h"

/* Fehlerbits der Konfiguration (Funktion bleibt dann aus) */
#define CE_PUMP   0x01
#define CE_BOOST  0x02
#define CE_FAN    0x04
#define CE_SHIFT  0x08
#define CE_IDLE   0x10
#define CE_VVT    0x20
#define CE_AUX    0x40     /* Thermostat oder freier Schaltausgang */
#define CE_ENGINE 0x80     /* Einspritz-/Zuendkanaele ungueltig: Motorausgaenge gesperrt */

/* Zustand je verstellbarer Nockenwelle */
#define VF_SIGNAL 0x01     /* keine Flanke seit 1 s (heilt von selbst) */
#define VF_RANGE  0x02     /* Flanke ausserhalb des Verstellbereichs oder Ruhewinkel unplausibel */
#define VF_TRACK  0x04     /* Soll seit 5 s um mehr als 10 Grad verfehlt */
#define VVT_LATCH (VF_RANGE | VF_TRACK)
typedef struct {
    uint8_t  on, out, fault, known, n, bad, ctl;   /* known: Ruhewinkel gilt; ctl: wird geregelt */
    uint16_t ref, base, age, track, duty;          /* Winkel 0..3599; ms; ms; Promille */
    uint8_t  still;                                /* Lage hat sich seit der letzten Flanke kaum bewegt */
    int16_t  lo, hi, pos, target;                  /* 0,1 Grad */
    int32_t  sum, integ;
} vvt_t;

typedef struct {
    vvt_t    vvt[2];
    uint8_t  vvt_learning;                         /* Ruhewinkel darf jetzt gelernt werden */
    uint8_t  err;
    uint8_t  pump, boost, fan, shift, idle, idle2;   /* wirksame Ausgaenge, 0 = keiner */
    uint8_t  fan_on, div;
    int32_t  integ, idle_integ;               /* I-Anteile in 0,001 Promille */
    uint16_t idle_duty, fan_duty;             /* Promille */
    uint16_t boost_duty, boost_target;        /* Promille, kPa */
    uint8_t  th, th_duty, th_ms;              /* Ausgang, %, Lage im 1-s-Takt (10 ms) */
    uint8_t  aux[NAUX], aux_on;               /* Ausgaenge; Bit je eingeschaltetem */
    uint8_t  warn;
    uint8_t  sfo[11];                             /* Serienfunktionen, SO_... */
    uint8_t  ll_aktiv, nachlauf, fan_min;         /* Leerlaufregler arbeitet; Luefternachlauf; Mindestluefter % (Klima) */
    int16_t  n_plus, luft_plus;                   /* Leerlauf: 1/min und Promille */
    uint16_t ll_soll;
    uint8_t  gp[NGPO], tacho;                     /* freie Ausgaenge (hw/gpo.c) */
} func_t;

void func_init(func_t *f, outs_t *o, const cfg_t *g);
void func_cam_edge(func_t *f, const cfg_t *g, int i, int32_t angle);  /* Flanke der Welle i */
void func_1ms(func_t *f, outs_t *o, const cfg_t *g, const engine_t *e, const sensors_t *s,
              uint8_t sensor_fault_map, uint8_t sensor_fault_clt, int run, uint32_t now);
#endif
