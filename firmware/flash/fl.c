/* Am29BL802CB am MPC555: Halbworte programmieren und Sektor 0x80000 loeschen, waehrend das Programm aus demselben
 * Baustein laeuft. Deshalb liegt alles hier im RAM, und waehrend eines Zugriffs darf nichts aus dem Flash geholt
 * werden (keine Konstantentabellen, keine Hilfsfunktionen). Der Baustein laeuft im Blockmodus: fuer die Dauer der
 * Befehle wird er auf Einzelzugriff gestellt, danach zurueck. Beim Loeschen bleibt er bis zum Ende darauf.
 * Author: DanielF1978 */
#include "../hw/ksp.h"
#include "../hw/fw.h"
#define BASIS 0xFFF00000u
#define SEKTOR 0xFFF80000u
#define F16(a) (*(volatile uint16_t *)(a))
#define BR0    (*(volatile uint32_t *)0x2FC100)
#define SWSR   (*(volatile uint16_t *)0x2FC00E)
#define SCHEIBE 10000                                   /* Durchlaeufe mit je 3 bis 4 Buszugriffen, rund 5 ms */
#define SYNC   __asm__ volatile("sync; isync")
#define RAMF   __attribute__((section(".ramtext"), noinline, minsize))
static uint32_t br_alt, bbc_alt;
static uint8_t  einzeln, loescht;

RAMF static void cmd(uint16_t c) { F16(BASIS + 0xAAA) = 0xAA; F16(BASIS + 0x554) = 0x55; F16(BASIS + 0xAAA) = c; }
RAMF static void auf_einzeln(void)
{
    F16(BASIS) = 0xF0; SYNC;
    br_alt = BR0;
    __asm__ volatile("mfspr %0, 560" : "=r"(bbc_alt));
    if (!(br_alt & 2)) {
        __asm__ volatile("mtspr 560, %0; isync" : : "r"(0));
        cmd(0xC0); F16(BASIS + 0xAAA) = 0x00; SYNC;
    }
    BR0 = (br_alt | 2) & ~0x118u; SYNC;                 /* kein Blockzugriff, kein Schreibschutz */
    einzeln = 1;
}
RAMF static void auf_block(void)
{
    F16(BASIS) = 0xF0; SYNC;
    if (!(br_alt & 2)) { cmd(0xC0); F16(BASIS + 0xAAA) = 0x01; SYNC; }
    BR0 = br_alt; SYNC;
    __asm__ volatile("mtspr 560, %0; isync" : : "r"(bbc_alt));
    einzeln = 0;
}

RAMF int fl_schreiben(unsigned off, const uint16_t *d, int n)
{
    int fehler = 0, vorher = einzeln;
    if (loescht || off + 2u * n > KSP_LEN || (off & 1)) return -1;
    if (!vorher) auf_einzeln();
    for (int i = 0; i < n && !fehler; i++) {
        uint32_t a = SEKTOR + off + 2 * i;
        uint16_t w = d[i];                               /* liegt auf dem Stack bzw. im RAM */
        if (F16(a) == w) continue;
        cmd(0xA0); F16(a) = w; SYNC;
        for (int k = 0;; k++) {
            uint16_t x = F16(a);
            if (x == w) break;
            if (((x & 0x20) && F16(a) != w) || k > 4000) { F16(BASIS) = 0xF0; fehler = -1; break; }
        }
    }
    if (!vorher) auf_block();
    return fehler;
}

/* Eine Scheibe von rund 5 ms je Aufruf, dazwischen angehalten: K-Line, Eingaenge und Ueberwachung laufen weiter */
RAMF int fl_loeschen(void)
{
    static uint16_t scheiben;
    int r = 0;
    if (!loescht) {
        auf_einzeln();
        cmd(0x80); F16(BASIS + 0xAAA) = 0xAA; F16(BASIS + 0x554) = 0x55; F16(SEKTOR) = 0x30; SYNC;
        loescht = 1; scheiben = 0;
    } else { F16(SEKTOR) = 0x30; SYNC; }
    /* fertig = zweimal hintereinander leer gelesen (waehrend des Loeschens ist DQ7 = 0 und DQ6 wechselt) */
    for (int i = 0; i < SCHEIBE; i++) {
        uint16_t x = F16(SEKTOR), y = F16(SEKTOR);
        SWSR = 0x556C; SWSR = 0xAA39;
        if (x == 0xFFFF && y == 0xFFFF) { r = 1; break; }
        if ((x & 0x20) && x != y && F16(SEKTOR) != 0xFFFF) { r = -1; break; }
    }
    if (!r) {
        F16(SEKTOR) = 0xB0; SYNC;                        /* anhalten, hoechstens 20 us */
        for (int i = 0; i < 2000 && !(F16(SEKTOR) & 0x80); i++) ;
        if (++scheiben > 20000) r = -1;                  /* ueber eine Minute */
    }
    if (r) { loescht = 0; auf_block(); }
    return r;
}
