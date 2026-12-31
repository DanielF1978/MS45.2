/* Frei zuordenbare Ausgaenge. Register, Takte und Polaritaet der PWM-Kanaele sind durch
 * Analyse ermittelt. Nicht an Hardware gemessen. */
#ifndef OUT_H
#define OUT_H
#include "../engine.h"
#include "tpu.h"

#define MCPSMSCR  0x306816u
#define MMCSM22   0x3060B0u          /* Zaehlerbus der MDASM-Ausgaenge: +0 Zaehler, +2 Modulus, +6 SCR */
#define MDA_CLK   (20000000u / 160u) /* 8 us je Takt, 7,6 Hz (14 Bit) und 244 Hz (9 Bit) */

enum { OT_NONE, OT_TPU, OT_MPWM, OT_MDA, OT_SPI };
typedef struct { uint8_t type, arg, inv; uint16_t addr; } outdef_t;   /* addr = Offset ab 0x306000 */
extern const outdef_t outdef[OUT_N];

typedef struct {                     /* Software-PWM ueber die TPU-Funktion OC */
    uint8_t  level, armed, run;
    uint32_t edge, t_start, high, per;
} spwm_t;

typedef struct {
    uint16_t duty[OUT_N];            /* aktueller Tastgrad in Promille ("Last ein") */
    uint16_t per[OUT_N];             /* Periode in Zaehlertakten (MPWM, MDASM) */
    spwm_t   sp[OUT_N_TPU];
    uint32_t used;                   /* Bit je eingerichtetem Ausgang */
    uint32_t spi;                    /* Schaltausgaenge 0..31 (BMW-Kanal), 1 = ein */
    uint32_t spi_m;                  /* davon als Ausgang eingerichtet */
    uint16_t off_b;                  /* Zeitversatz TPU_B gegen TPU_A */
    uint8_t  tpu_inv_inj;            /* Ruhepegel der Einspritz-Endstufen */
    uint8_t  test, test_pct;         /* Stellgliedtest: dieser Ausgang bekommt den Tastgrad statt des angeforderten */
} outs_t;

#define TPU_SLOT(id) ((id) == OUT_X4_17 ? OUT_N_TPU - 1 : (id) - OUT_X4_10)
int  out_can_pwm(int id);
void out_init(outs_t *o, const cfg_t *g);
void out_setup(outs_t *o, int id, unsigned freq_hz);        /* richtet ein, Ausgang aus */
void out_set(outs_t *o, int id, unsigned permille, uint32_t now);
void out_fast(outs_t *o, uint32_t now);                     /* in jedem Durchlauf: TPU-Flanken */
#endif
