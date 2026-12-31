/* TPU3 des MPC555 mit den ROM-Funktionen NITC (Zahneingang) und OC (Ausgaenge).
 * Quellen: MPC555 User's Manual Kap. 17 und Anhang D, Programming Notes TPUPN08 und TPUPN12. */
#ifndef TPU_H
#define TPU_H
#include <stdint.h>

#ifdef SIMULATE
uint16_t sim_rd(uint32_t a);
void     sim_wr(uint32_t a, uint16_t v);
void     sim_cost(uint32_t us);
#define RD(a)   sim_rd(a)
#define WR(a,v) sim_wr((a), (uint16_t)(v))
#else
#define RD(a)   (*(volatile uint16_t *)(a))
#define WR(a,v) (*(volatile uint16_t *)(a) = (uint16_t)(v))
#define sim_cost(us) ((void)0)
#endif

#define TPU_A 0x304000u
#define TPU_B 0x304400u
/* Register-Offsets */
#define TPUMCR 0x00
#define CIER   0x0A
#define CFSR0  0x0C        /* CH15..12; CFSR3 = CH3..0 */
#define HSQR0  0x14        /* CH15..8;  HSQR1 = CH7..0 */
#define HSRR0  0x18
#define CPR0   0x1C
#define CISR   0x20
#define PRAM(m,ch,w) ((m) + 0x100u + (ch) * 16u + (w))   /* w = Byte-Offset 0..0xE */

enum { FN_PWM = 0x3, FN_OC = 0x4, FN_NITC = 0xA, FN_PTA = 0xF };     /* PWM: TPUPN17, PTA: TPUPN06 */
enum { PRIO_OFF, PRIO_LOW, PRIO_MID, PRIO_HIGH };

/* TCR1 = 40 MHz / 4 (PSCK=1) / 4 (TCR1P=10) = 2,5 MHz = 0,4 us je Tick, TPU3-Modus, Supervisor */
#define TPUMCR_VAL 0x40E0u

/* OC CHANNEL_CONTROL (TCR1) */
#define OC_HIGH_AT_MATCH 0x0087u
#define OC_LOW_AT_MATCH  0x008Bu
#define OC_FORCE_LOW     0x008Au
#define OC_FORCE_HIGH    0x0085u     /* sofort high, bleibt high */
/* Puls mit einem einzigen Befehl: Pegel sofort setzen, am Vergleichszeitpunkt zurueck.
 * Damit steht das Ende schon in der Hardware, wenn die Spule zu laden beginnt. */
#define OC_PULSE_HIGH    0x0089u     /* sofort high, low am Vergleich (TPUPN12 Beispiel C) */
#define OC_PULSE_LOW     0x0086u     /* invertiert: sofort low, high am Vergleich */

void     tpu_init_module(uint32_t m);
void     tpu_channel(uint32_t m, int ch, int func, int hsq, int prio);
int      tpu_hsr(uint32_t m, int ch, int code);              /* 0 = Anforderung abgesetzt */
void     tpu_oc(uint32_t m, int ch, uint16_t control, uint16_t time);
uint16_t tpu_tcr1(uint32_t m);                               /* TCR1 ueber den Hilfskanal */
void     tpu_nitc_init(uint32_t m, int ch, int rising);
int      tpu_flag(uint32_t m, int ch);                       /* Ereignis? loescht das Bit */
#define  TPU_TIMECH 14     /* Hilfskanal zum Lesen von TCR1 (Ergebnis in Kanal 14, Wort 6); Kanal 15 = Klopffenster */
#endif
