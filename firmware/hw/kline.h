/* K-Line (SCI1) der eigenen Firmware: Live-Werte lesen, Kalibrierung im RAM lesen und verstellen.
 * 38400 Baud 8E1. Rahmen wie bei BMW: B8 <Ziel> <Quelle> <Laenge> <Daten> <XOR ueber alles>,
 * Anfrage an 12 von F1. */
#ifndef KLINE_H
#define KLINE_H
#include "fw.h"
#include "save.h"
#include "protect.h"
#include "../features.h"

#define KL_DYN_N 42                     /* wie beim Original: SID 2C F0, je Eintrag Groesse+Adresse */

#define SCC1R0  0x305008u
#define SCC1R1  0x30500Au
#define SC1SR   0x30500Cu
#define SC1DR   0x30500Eu
#define KL_BAUD 38400u
#define KL_MAX  255                    /* groesste Datenlaenge */
#define KL_UPMAX 128                   /* Block beim Laden einer ganzen Konfiguration */
#define KL_WMAX 72                     /* groesster Schreibblock */
#define KL_STAND 2027010202u           /* Ausgabestand JJJJMMTTnn, bei jeder neuen BIN erhoehen (auch in flasher/src/Program.cs) */
#define KL_VERSION 33                  /* bei jeder Aenderung an cfg_t erhoehen */
#define KL_LIVE 253                     /* Laenge des Live-Blocks */

typedef struct {
    cfg_t   *cal;
    uint8_t  buf[KL_MAX + 5];
    uint16_t n, len, pos;
    uint8_t  tx;                       /* 0 = empfangen, 1 = senden, 2 = Sendeende abwarten */
    uint32_t t_last;
    save_t   sv;
    dtc_t    dtc;
#if FEAT_KSP
    uint8_t  neustart;                 /* 1 = nach Antwort und EEPROM-Schreiben neu starten */
    uint32_t t_neu;
#endif
    uint32_t t_test;                   /* Ende des Stellgliedtests */
    /* OBD ueber dieselbe Leitung (obd.c) */
    uint8_t  obd, folge, dienst;       /* 1 = Dienste nach ISO 14230 mit 10400 Baud; laufende Fehlernummer; Dienst */
    uint32_t t_obd, t_send;            /* letzte gueltige Anfrage; fruehester Sendebeginn */
    uint8_t  rx[16], rx_in, rx_out, rx_err;   /* Zwischenpuffer: ein Byte dauert nur 0,29 ms */
#if FEAT_BMW_DIAG
    uint8_t  dyn_n;                     /* SID 2C F0: frei definierte Messwertliste statt live_t, wie beim Original */
    struct { uint8_t size; uintptr_t off; } dyn[KL_DYN_N];   /* schon aufgeloeste Adresse (Kalibrierung oder Laufzustand) */
#endif
} kline_t;

/* ref = geflashter Stand der Kalibrierung; laedt dabei Gespeichertes in cal */
void kl_init(kline_t *k, cfg_t *cal, const cfg_t *ref);
void kl_rx(void *k);                                       /* Empfang abholen, auch mitten im 1-ms-Block */
void kl_step(kline_t *k, fw_t *f, uint32_t now);    /* in jedem Durchlauf */
void kl_baud(int obd);
void kl_lader(void);                                       /* Programmiermodus des Originals */
void kl_reset(void);                                       /* flash/app_standalone.c: Neustart des Steuergeraets */
/* obd.c */
void obd_byte(kline_t *k, fw_t *f, uint8_t b, uint32_t now);
int  obd_weiter(kline_t *k, fw_t *f, uint32_t now);        /* naechste Botschaft einer mehrteiligen Antwort */
unsigned obd_code(int dt);                                 /* genormter Fehlercode */
#endif
