/* QSPI-Treiber fuer die MU-Kanaele. Registerwerte aus dem Originaltreiber
 * (Init 0x7BA0, Start 0x849C) im Emulator abgegriffen. */
#include "mu.h"
#define R16(a) (*(volatile uint16_t *)(a))
#define R8(a)  (*(volatile uint8_t  *)(a))
#define QSMCMMCR R16(0x305000)
#define PORTQS   R16(0x305014)
#define PQSPAR   R8 (0x305016)
#define DDRQS    R8 (0x305017)
#define SPCR0    R16(0x305018)
#define SPCR1    R16(0x30501A)
#define SPCR2    R16(0x30501C)
#define SPSR     R8 (0x30501F)
#define RECRAM(n) R16(0x305140 + 2 * (n))
#define TRANRAM(n) R16(0x305180 + 2 * (n))
#define CMDRAM(n)  R8 (0x3051C0 + (n))
#define MPIO    R16(0x306100)
#define FIRST 13             /* Queue-Plaetze wie im Original */

void spi_init(void)
{
    SPCR1 = 0;               /* QSPI anhalten */
    PORTQS = 0xFFFF;         /* Ruhepegel: Chip Selects inaktiv */
    PQSPAR = 0x7B;
    DDRQS  = 0x7E;
    SPCR0  = 0xA314;         /* Master, 8 Bit, CPOL=1, CPHA=1, 40 MHz/40 = 1 MHz */
}

/* Gemeinsamer Ablauf: Queue-Plaetze a..b senden. Beim Warten holt spi_idle() die Zahnflanken ab: das
 * MU-Telegramm dauert mit den 20 us Pause je Byte rund 0,23 ms, also laenger als ein Zahn ab 4400/min (60-2). */
static void run(uint16_t spcr0, uint16_t spcr1, int a, int b)
{
    SPCR1 = 0;
    SPCR0 = spcr0;
    (void)SPSR; SPSR = 0;                             /* SPIF loeschen */
    SPCR2 = (b << 8) | a;                             /* ENDQP, NEWQP  */
    SPCR1 = spcr1;                                    /* Start         */
    for (uint32_t t = 0; t < 2000 && !(SPSR & 0x80); t++) spi_idle();
    SPCR1 = 0;
    SPCR0 = 0xA314;                                   /* zurueck auf die MU-Einstellung */
}

/* n Byte ab Queue-Platz first; der Chip Select bleibt bis zum letzten Byte aktiv */
static void bytes(uint16_t spcr0, uint16_t spcr1, uint8_t cmd, int first, const uint8_t *tx, uint8_t *rx, int n)
{
    for (int i = 0; i < n; i++) {
        TRANRAM(first + i) = tx[i];
        CMDRAM(first + i)  = (i < n - 1) ? cmd : cmd & 0x7F;
    }
    run(spcr0, spcr1, first, first + n - 1);
    if (rx) for (int i = 0; i < n; i++) rx[i] = (uint8_t)RECRAM(first + i);
}

/* MU an PCS0, 1 MHz */
void spi_xfer(const uint8_t tx[8], uint8_t rx[8]) { bytes(0xA314, 0x9419, 0xBE, FIRST, tx, rx, 8); }
/* EEPROM an PCS1: CPOL=0, CPHA=0, 1,8 MHz wie im Original (Chip Select bleibt ueber n Byte aktiv) */
void ee_xfer(const uint8_t *tx, uint8_t *rx, int n) { bytes(0x800B, 0x8A01, 0xBD, 2, tx, rx, n); }
/* Endstufenbausteine an PCS2, eigene Einstellungen wie im Original: 2 MHz, CPOL=0, CPHA=1 */
void atic_xfer(const uint8_t *tx, uint8_t *rx, int n) { bytes(0xA10A, 0x9402, 0xBB, 2, tx, rx, n); }

static void qspi_run(uint16_t spcr0, uint16_t spcr1, uint8_t cmd, uint16_t tx, uint16_t *rx)
{
    TRANRAM(1) = tx;
    CMDRAM(1)  = cmd;
    run(spcr0, spcr1, 1, 1);
    if (rx) *rx = RECRAM(1);
}

/* CJ120: 16 Bit, CPOL=0, CPHA=1, 3,3 MHz; Chip Select ueber MPIO (PCS alle inaktiv) */
void cj_xfer(uint16_t cs, uint16_t tx, uint16_t *rx)
{
    MPIO &= (uint16_t)~cs;
    qspi_run(0x8106, 0x9515, 0x7F, tx, rx);
    MPIO |= cs;
}

/* Klopfbaustein: 8 Bit, CPOL=0, CPHA=1, 4 MHz, PCS3; jedes Byte einzeln */
void knk_xfer(const uint8_t *tx, int n)
{
    for (int i = 0; i < n; i++) qspi_run(0xA105, 0x8C08, 0x37, tx[i], 0);
}

__attribute__((weak)) void spi_idle(void) { }
