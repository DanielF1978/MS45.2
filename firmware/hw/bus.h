/* Leitungen der Serie, die eine eigene Zeitrechnung brauchen: BSD zur Lichtmaschine (X60003-19), Tasten am
 * Multifunktionslenkrad (TPU_B 8), Oelstandsgeber (X60003-50), Wegimpulse (X60004-22).
 * Zeiten und Telegramme durch Analyse ermittelt, nichts davon an Hardware gemessen. Author: DanielF1978 */
#ifndef BUS_H
#define BUS_H
#include "../engine.h"
#include "tpu.h"

#define BUS_RX   6                   /* TPU_B: BSD-Eingang, low = aktiv */
#define BUS_TX   7                   /* TPU_B: BSD-Ausgang, high = Leitung low */
#define MFL_CH   8                   /* TPU_B: Tastentelegramm, high = aktiv */
#define US(x)    ((x) * 5 / 2)       /* Mikrosekunden -> TPU-Ticks */

/* bus_t.st, erscheint so im Live-Block */
#define BST_GEN   0x01               /* Lichtmaschine antwortet */
#define BST_MFL   0x02               /* Lenkradtasten senden */
#define BST_FEHL  0x1C               /* Fehlerbits 5..7 der Lichtmaschine */
#define BST_SPI   0x20               /* Endstufenbausteine antworten */
#define BST_PIN0  0x40               /* Pegel MPIO14 */
#define BST_PIN1  0x80               /* Pegel MPWMSM1 */

typedef struct {
    uint16_t m;                      /* Kanaele an TPU_B, deren Ereignisse abzuholen sind */
    uint8_t  st;
    /* BSD */
    uint8_t  tn, pause, job, rn, stumm;      /* noch zu sendende Bits; Synchronimpulse seit dem Telegramm; 0 schreiben, 1/2 lesen */
    uint8_t  soll, ist, last;                /* Datenbyte an die Lichtmaschine, zurueckgelesen, Auslastung 0..31 */
    uint32_t tx, rx, rs;                     /* Bits, zuerst das hoechste; empfangen; davon ungueltige oder nur Synchronimpuls */
    /* Lenkradtasten */
    uint8_t  mv, mn, tasten, mfl_an, m_ms;   /* Tasten: 1 ein/aus, 2 +, 4 -, 8 Wiederaufnahme */
    uint32_t mt;
    /* Oelstand */
    uint32_t ol_t; uint16_t ol_ms; uint8_t ol_pin;
    uint16_t v_alt;
} bus_t;

struct fw_s;
void bus_init(struct fw_s *f);
void bus_poll(struct fw_s *f);               /* sobald einer der Kanaele etwas meldet, spaetestens alle 0,25 ms */
void bus_1ms(struct fw_s *f);
#endif
