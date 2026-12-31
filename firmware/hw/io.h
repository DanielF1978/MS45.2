/* Hauptrelais, Kraftstoffpumpe und die Schaltausgaenge der Endstufenbausteine.
 * Durch Analyse ermittelt, im Emulator geprueft, nicht an Hardware. */
#ifndef IO_H
#define IO_H
#include "../engine.h"
#include "tpu.h"
#include "func.h"

/* MIOS-Portpins (MPIOSM): direkte Eingaenge der Endstufe, low = ein */
#define MPIO_DR      0x306100u
#define MPIO_DDR     0x306102u
#define MPIO_MREL    0x0020u            /* Hauptrelais */
#define MPIO_STARTER 0x8000u            /* Anlasserrelais */

/* Schalter der Serie (Pegel am Geraet nicht geprueft) */
#define MPIO_CLUTCH  0x0800u            /* Kupplungsschalter, MPIO-Datenregister */
#define SW_BLS_REG   0x30607Eu          /* Bremslichtschalter, Bit 15 */
#define SW_BTS_REG   0x306066u          /* Bremslicht-Testschalter, Bit 15 */
#define MPIO_FREI    0x4000u            /* MPIO14 und MPWMSM1: als Eingang eingerichtet, vom Seriencode nie gelesen */
#define SW_FREI_REG  0x30600Eu
#define SW_OEL_REG   0x30606Eu          /* Oelstandsgeber X60003-50 */
#define KL15_ON_MV   8000u              /* ab hier gilt Zuendung ein (20 ms) */
#define KL15_OFF_MV  5000u              /* darunter aus (200 ms) */
#define MREL_HOLD_MS 1000u              /* so lange bleibt das Relais danach noch an */

typedef struct {
    uint8_t  on;                /* Zuendung ein: der Motor darf laufen */
    uint8_t  relay, pump;       /* Zustand Hauptrelais und Pumpe */
    uint8_t  duty;              /* Tastgrad der Pumpe in Prozent */
    uint16_t t_key, t_hold, prime;
    uint8_t  anlasser, halten;  /* von serie.c: Starter ein, Hauptrelais nach Zuendung aus halten */
    uint32_t es_kand, es_fehl;  /* Endstufen (BMW-Kanal 0..31): im laufenden Fenster dauernd gestoert; Ergebnis */
    uint8_t  es_n, es_ok;       /* Umlaeufe im Fenster; Bausteine antworten */
    uint8_t  step;              /* naechster Rahmen an die Endstufenbausteine */
    outs_t   o;                 /* frei zuordenbare Ausgaenge */
    func_t   f;                 /* Funktionen darauf */
} io_t;

void io_init(io_t *io, const cfg_t *g);
void io_1ms(io_t *io, const cfg_t *g, const engine_t *e, const sensors_t *s, uint16_t kl15_mv,
            uint8_t fault_map, uint8_t fault_clt, int inhibit, uint32_t now);
void io_fast(io_t *io, uint32_t now);                 /* in jedem Durchlauf: PWM-Flanken */
/* Uebertragung an die Endstufenbausteine (QSPI, Chip Select PCS2) */
void atic_xfer(const uint8_t *tx, uint8_t *rx, int n);
#endif
