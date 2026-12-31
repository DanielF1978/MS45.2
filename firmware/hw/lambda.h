/* Breitbandsonden ueber 2x CJ120 oder CJ125 (QSPI, Chip Select per Portpin). Ablauf und
 * Heizstrategie nach den Bosch-Datenblaettern CJ125 und LSU 4.2. Nicht an Hardware. */
#ifndef LAMBDA_H
#define LAMBDA_H
#include "../engine.h"
#include "tpu.h"
#include "io.h"

#define CJ_CS1 0x2000u                  /* MPIO, low = gewaehlt */
#define CJ_CS2 0x0200u
void cj_xfer(uint16_t cs, uint16_t tx, uint16_t *rx);      /* ein 16-Bit-Telegramm */

enum { LH_OFF, LH_PRE, LH_RAMP, LH_CTRL, LH_FAULT };
#define LF_SPI    0x01                  /* Baustein antwortet nicht */
#define LF_DIAG   0x02                  /* Baustein meldet Leitungsfehler */
#define LF_HEAT   0x04                  /* wird nicht warm / ueberhitzt */
#define LF_OFS    0x08                  /* Offsetabgleich unplausibel */
#define LF_IDENT  0x10                  /* anderer Baustein bestueckt als in lam_src gewaehlt */

typedef struct {
    uint8_t  state, fault, ready, diag, init_ok, id_ok;
    uint16_t lambda, ri, veff;          /* Lambda*1000 (0 = ungueltig), Ohm, mV */
    int16_t  ofs;                       /* Offset in Wandlerschritten */
    uint32_t t;                         /* ms im Zustand */
    int32_t  integ;                     /* Heizregler, 0,001 mV */
    int32_t  corr;                      /* Gemischkorrektur, 0,001 Promille */
    uint16_t t_bad, t_diag, t_start;
} lam_bank_t;

typedef struct {
    lam_bank_t b[2];
    uint8_t    div, n, out[2];
} lambda_t;

void lam_init(lambda_t *l, const cfg_t *g, outs_t *o);
/* jede Millisekunde; raw = Lambda1, Lambda2, Ri1, Ri2 */
void lam_5ms(lambda_t *l, const cfg_t *g, outs_t *o, engine_t *e, const sensors_t *s,
             const uint16_t raw[4], int run, uint32_t now);      /* e->trim setzt serie.c */
#endif
