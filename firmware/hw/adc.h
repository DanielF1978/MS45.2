/* QADC64 des MPC555: beide Module tasten die eingestellten Kanaele fortlaufend ab. */
#ifndef ADC_H
#define ADC_H
#include "../engine.h"
#include "tpu.h"                    /* RD/WR */

#define QADC_A 0x304800u
#define QADC_B 0x304C00u
#define QADCMCR 0x000
#define QACR0   0x00A
#define QACR1   0x00C
#define QACR2   0x00E
#define CCW     0x200
#define RJURR   0x280               /* Ergebnisse rechtsbuendig, 0..1023 */

enum { AD_CLT, AD_IAT, AD_TPS, AD_MAP, AD_VBAT, AD_KL15, AD_TPS2, AD_PPS1, AD_PPS2, AD_LAM1, AD_LAM2, AD_RI1, AD_RI2, AD_KNK, AD_HFM, AD_SW1, AD_SW2, AD_OILT, AD_OILP, AD_NK1, AD_NK2, AD_KAUS, AD_ECU, AD_BARO, AD_N };
typedef struct { uint32_t reg[AD_N]; } adc_t;   /* Adresse des Ergebnisregisters je Sensor */

void     adc_init(adc_t *a, const cfg_t *g);
uint16_t adc_read(const adc_t *a, int i);
#endif
