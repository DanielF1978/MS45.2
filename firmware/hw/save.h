/* Kalibrierung dauerhaft speichern: Unterschiede zum geflashten Stand im seriellen EEPROM.
 * Zwei Plaetze im Wechsel, BMW-Bloecke (unter 0x960) werden nie beschrieben. */
#ifndef SAVE_H
#define SAVE_H
#include <stdint.h>
#include "../features.h"

#define SV_BASE  0x0A00u
#define SV_SLOT  0x0300u                  /* zwei Plaetze: 0x0A00 und 0x0D00 */
#define SV_LEN   0x02C0u                  /* davon benutzt; dahinter Fehlerspeicher Teil 2 (0x0CC0) und OBD (0x0FC0) */
#define SV_HDR   12                       /* 'M' '5' Version 0, Folge, Laenge, CRC Basis, CRC Daten */

enum { SV_DEFAULT, SV_LOADED, SV_BUSY, SV_SAVED, SV_TOO_BIG, SV_FOREIGN, SV_ERROR, SV_STALE, SV_FULL };
enum { SVS_IDLE, SVS_CHECK, SVS_WRITE, SVS_VERIFY, SVS_ERASE, SVS_LOAD };

typedef struct {
    uint8_t *cal;
    const uint8_t *ref;                   /* geflashter Stand, 0 = Speichern nicht moeglich */
    uint16_t size, seq, pos, total, ref_crc, crc, len;
    uint8_t  state, status, slot, ver;
    uint8_t  neu;                         /* waehrend des Schreibens verstellt: von vorn beginnen */
    /* Die Unterschiede liegen nicht als Kopie im RAM, sie werden beim Schreiben laufend erzeugt */
    uint8_t  n, k;                        /* laufender Satz: Laenge der Daten, naechstes Byte (0..2 Kopf) */
    uint16_t i;                           /* Offset des Satzes bzw. Suche ab hier */
    uint32_t t_write;
#if FEAT_KSP
    uint8_t  steht;                       /* Motor steht: Loeschen erlaubt */
    uint8_t  nach;                        /* nach dem Loeschen: 1 = sichern, 2 = Werksstand, 3 = sichern, dann Annahme */
    uint8_t  versuche;
    uint16_t platz, up_len, up_crc;       /* naechster freier Platz; erwartete Laenge und Pruefsumme */
#endif
} save_t;

void sv_load(save_t *s, void *cal, const void *ref, unsigned size, unsigned ver);
int  sv_save(save_t *s);                  /* 1 = angenommen */
int  sv_erase(save_t *s);
void sv_touch(save_t *s);                 /* Kalibrierung wurde verstellt */
void sv_step(save_t *s, uint32_t now);    /* je Durchlauf hoechstens ein kurzes Telegramm */

uint16_t sv_crc(const uint8_t *p, unsigned n);
#if FEAT_KSP
/* Ganze Konfiguration annehmen: beginnen (Platz belegen), Bloecke der Reihe nach, abschliessen */
int  sv_up_begin(save_t *s, unsigned len, unsigned crc);
int  sv_up_data(save_t *s, unsigned off, const uint8_t *d, unsigned n);
const void *sv_up_pruefen(save_t *s);     /* 0 = Pruefsumme falsch */
int  sv_up_end(save_t *s, int ok);
#endif

void ee_rd(unsigned a, uint8_t *p, int n);      /* n <= 4 */
int  ee_busy(void);
void ee_wr2(unsigned a, const uint8_t *p);      /* 2 Byte, gerade Adresse */

/* QSPI, Chip Select PCS1; n <= 8 Byte */
void ee_xfer(const uint8_t *tx, uint8_t *rx, int n);
#endif
