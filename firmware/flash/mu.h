/* MS45.1: Kommunikation Hauptrechner (MPC555) <-> Ueberwachungseinheit (MU)
 * Eigene Nachbildung des Protokolls. Nur im Emulator getestet, nie auf Hardware. */
#ifndef MU_H
#define MU_H
#include <stdint.h>

#define MU_ST_PREDRIVE 0x12
#define MU_ST_HANDOVER 0xCF
#define MU_ST_RUN      0xAD
#define MU_ST_LOCKED   0x3B

typedef struct {
    uint8_t  state;          /* MU_ST_...                                        */
    uint8_t  tx[8], rx[8];
    uint8_t  fault;          /* 0 = ok, sonst Fehlercode wie im Funktionsrahmen  */
    uint8_t  mu_disable;     /* MU verlangt Endstufen aus (RX Byte 2 Bit 0)      */
    uint16_t adc[4];         /* Werte aus dem 0x7E-Telegramm, 0xFFFF = ungueltig */
    /* intern */
    uint8_t  rx_bad, half;
    uint8_t  tog_cnt, tog_prev, filt, filt_prev;
    uint8_t  alive_cnt, alive_prev, force_wrong;
    uint8_t  q, q_expect, q_last, cnt_mu, cnt_last;
    int8_t   q_calc;         /* -1 = noch keine Frage bearbeitet */
    uint8_t  db_sum, db_head, db_alive, db_quest, db_tog;
    uint8_t  err_code, rst_ctr, sent;
} mu_t;

/* err_code und rst_ctr: Fehlerspeicher der eigenen Firmware, ohne Fehler 0 */
void mu_init(mu_t *m, uint8_t err_code, uint8_t rst_ctr);
/* ein Zeitschritt (letzte Antwort auswerten, neues Telegramm senden) in zwei Teilen: mu_begin liefert 1,
 * wenn ca. 1 ms spaeter mu_poll folgen muss */
int  mu_begin(mu_t *m);
void mu_poll(mu_t *m);

void spi_init(void);
void spi_xfer(const uint8_t tx[8], uint8_t rx[8]);
void spi_idle(void);         /* laeuft, solange auf ein Telegramm gewartet wird (app.c) */
#endif
