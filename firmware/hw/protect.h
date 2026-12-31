/* Motorschutz: Magerabschaltung, Oeldruck, Oeltemperatur, Hoehenwert, Fehlerspeicher. */
#ifndef PROTECT_H
#define PROTECT_H
#include "../engine.h"

/* Fehlerspeicher. Reihenfolge = Fehlernummern, nur hinten anfuegen. */
enum { DT_CLT, DT_IAT, DT_TPS, DT_MAP, DT_VBAT, DT_HFM, DT_ETC, DT_LAM1, DT_LAM2, DT_KNOCK,
       DT_VVT_IN, DT_VVT_EX, DT_LEAN, DT_OILP, DT_OILT, DT_BOOST, DT_OILSENS, DT_CONFIG, DT_NK1, DT_NK2,
       /* ab hier diag.c und fahr.c */
       DT_AUS1, DT_AUS2, DT_AUS3, DT_AUS4, DT_AUS5, DT_AUS6, DT_AUS, DT_KAT1, DT_KAT2, DT_SL, DT_TEV, DT_THERMO, DT_CLTSPR,
       DT_BREMSE, DT_KUPPL, DT_VSS, DT_CAN, DT_GEM1, DT_GEM2, DT_LL, DT_DKWACHE, DT_DK, DT_NOCKE, DT_KURBEL, DT_LAST, DT_WFS, DT_GEN, DT_ENDST, DT_TAUSCH, NDTC };
#define DTC_BASE 0x09C0u                   /* zwischen BMW-Bloecken (bis 0x960) und Speicherplaetzen (0x0A00) */
#define DTC_TEIL 64                        /* so viel ab DTC_BASE, der Rest ab DTC_BAS2 */
#define DTC_BAS2 0x0CC0u                   /* hinter dem ersten Speicherplatz (save.h) */
#define DTC_LEN  (4 + 2 * NDTC)

typedef struct {
    uint16_t run_10;                       /* alle Zeiten in 10 ms */
    uint8_t  lean_10, oilp_10, off_10, div;
    uint8_t  t[DT_AUS1];                     /* Entprellung je Fehler */
    uint32_t active[2];                    /* Bit je Fehler, gerade anliegend */
    uint32_t gesehen[2];                   /* seit Zuendung ein vorgekommen */
    uint8_t  lean, oilp, oilt;             /* verriegelt */
    int16_t  oil_c, oil_kpa;               /* -1000 / -1 = kein Wert */
} prot_t;

typedef struct {
    uint8_t  img[DTC_LEN];                 /* 'F','M', Pruefsumme, Version, je Fehler Zaehler und 1/min/100 */
    uint32_t seen[2];                      /* in diesem Einschalten schon gezaehlt */
    uint8_t  dirty, pos, foreign;
} dtc_t;

void dtc_load(dtc_t *d);
void dtc_step(dtc_t *d, const uint32_t active[2], uint16_t rpm, int ee_free);
void dtc_clear(dtc_t *d);
#endif
