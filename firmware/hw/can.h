/* Frei belegbarer CAN ueber die beiden TouCAN des MPC555.
 * Bus 0 = TouCAN A (Fahrzeug-CAN der Serie), Bus 1 = TouCAN B (LOCAN, X60004-35 High / -31 Low).
 * Botschaft i belegt Botschaftsspeicher i ihres Busses. Bit-Timing:
 * 10 Zeitquanten, Abtastung bei 70 %, bei 500 kbit/s PRESDIV 7. */
#ifndef CAN_H
#define CAN_H
#include "../engine.h"
#include "tpu.h"

#define TOUCAN_A 0x307080u
#define TOUCAN_B 0x307480u
#define CANMCR   0x00
#define CANCTRL  0x06          /* CANCTRL0 | CANCTRL1 */
#define CANPRES  0x08          /* PRESDIV | CANCTRL2 */
#define CANTIMER 0x0A
#define RXGMASK  0x10
#define ESTAT    0x20
#define IMASK    0x22
#define IFLAG    0x24
#define CANMB(n) (0x100u + (n) * 16u)

typedef struct {
    int16_t  ext[CAN_NEXT];            /* empfangene Groessen (CH_VSS ...) */
    int16_t  spez[CAN_NSPEZ];          /* CH_TQAIR ... (nur Empfang) */
    uint8_t  spez_ok;                  /* Bit je Eintrag */
    uint32_t ext_valid;                /* Bit je Groesse: aktuell */
    uint16_t rest[CAN_NFRAME];         /* ms bis zum naechsten Senden bzw. bis der Empfang als ausgefallen gilt; 0 = nie */
    uint8_t  first[CAN_NFRAME], last[CAN_NFRAME];   /* Bereich der Signale je Botschaft; last = erstes dahinter */
    uint16_t counter[CAN_NFRAME];      /* 0..3839, teilbar durch 15, 16 und 256 */
    uint16_t rx_ok;                    /* Bit je Botschaft: Empfang innerhalb der Zeit */
    uint16_t tx_fail;                  /* nicht abgesetzte Botschaften */
    uint16_t hoert[2];                 /* je Bus: Bit je Botschaft, die empfangen wird */
    uint8_t  up;                       /* Bit je Bus: eingerichtet */
} can_t;

/* Belegung geaendert (K-Line): Bit je Botschaft, deren Speicher neu einzurichten ist; CAN_SIGNALE = Signale */
#define CAN_SIGNALE 0x10000u
extern uint32_t can_neu;
void can_init(can_t *c, const cfg_t *g);
#endif
