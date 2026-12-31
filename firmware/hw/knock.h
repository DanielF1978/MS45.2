/* Klopferkennung: Baustein mit TPIC8101-Befehlssatz (QSPI PCS3), Fenster TPU_A Kanal 15,
 * Ergebnis analog an A AN50. Aus dem Seriencode abgeleitet, nicht an Hardware. */
#ifndef KNOCK_H
#define KNOCK_H
#include "../engine.h"
#include "tpu.h"
#include "adc.h"

#define KNK_CH     15                   /* TPU_A */
#define KNK_PHASE  2                    /* ohne Nockengeber: gerade/ungerade Umdrehung */
void knk_xfer(const uint8_t *tx, int n);                    /* je Byte ein Chip Select */

typedef struct {
    uint8_t  fault, state, pos, phase, npos, last_level;
    uint16_t knocks;                    /* Zaehler */
    uint16_t tdc[MAXCYL];               /* verschiedene OT-Lagen */
    uint8_t  cyl[MAXCYL];               /* erster Zylinder dieser Lage */
    uint8_t  lage[MAXCYL];              /* je Zylinder: Index der Lage, Bit 7 = zweite Umdrehung */
    uint32_t done[MAXCYL];              /* Gesamtwinkel des letzten Fensters */
    uint16_t base[MAXCYL][KNK_PHASE];   /* Grundpegel * 16 */
    uint8_t  clean[MAXCYL][KNK_PHASE];
    uint8_t  folge[MAXCYL][KNK_PHASE];  /* Klopfer hintereinander, bis 3 */
    int16_t  retard[MAXCYL][KNK_PHASE]; /* je Lage; ohne Nockengeber beide gleich */
    uint16_t dead;                      /* Fenster hintereinander ohne Signal */
    uint32_t t_on, t_off, t_last;
    uint8_t  zyl;                       /* Zylinder des laufenden Fensters */
    uint8_t  dyn;                       /* Restzeit des schnellen Lastwechsels, 4 ms */
    uint16_t dyn_z;                     /* Zahl der erkannten Lastwechsel */
    uint16_t lp_last, lp_tps;           /* gleitende Mittel * 8, rund 32 ms */
    int16_t  wa, wl;                    /* wirksames Messfenster, 0,1 Grad */
    uint16_t thr;                       /* zuletzt benutzte Schwelle, % */
    uint8_t  spitze[MAXCYL];            /* hoechster Pegel seit dem letzten Lesen, 2 % des Grundpegels */
} knock_t;

void knk_init(knock_t *k, const engine_t *e);
void knk_run(knock_t *k, engine_t *e, const sensors_t *s, const adc_t *a, int adc_i, uint32_t now); /* jeder Durchlauf */
void knk_4ms(knock_t *k, engine_t *e, const sensors_t *s, uint32_t now);
#endif
