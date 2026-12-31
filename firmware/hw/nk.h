/* Nachkatsonden (Sprungsonden LSF): Heizung, Spannung, Trim der Vorkatregelung. */
#ifndef NK_H
#define NK_H
#include <stdint.h>
enum { NK_OFF, NK_PRE, NK_HEAT };
#define NKF_HIGH 1          /* Signal ueber 1,2 V: Kurzschluss nach Plus */
#define NKF_LOW  2          /* dauerhaft unter 20 mV: Kurzschluss nach Masse */

typedef struct {
    uint8_t  state, ready, fault;
    uint16_t mv, t_high, t_low;
    uint32_t t;                          /* ms im Zustand */
} nk_bank_t;
typedef struct { nk_bank_t b[2]; uint8_t n, div, out[2]; } nk_t;
#endif
