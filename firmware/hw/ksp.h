/* Kennfeldspeicher der eigenstaendigen Variante: ganze Konfigurationen im externen Flash, 0x80000..0xBFFFF
 * (ein Sektor, 256 KB). Jede Sicherung wird hinten angehaengt; geloescht wird erst, wenn der Sektor voll ist
 * und der Motor steht. Gueltig ist der letzte Platz mit Abschlussmarke, passender Version und Pruefsumme.
 * Ein Abbruch (Spannung weg) laesst den vorigen Stand gueltig. Author: DanielF1978 */
#ifndef KSP_H
#define KSP_H
#include <stdint.h>
#define KSP_LEN   0x40000u
#define KSP_KOPF  16u                      /* 'MK' Version Laenge Folge Pruefsumme - - Marke */
#define KSP_MARKE 0x5A5Au
#ifdef __powerpc__
#define KSP_ADR(o) ((const uint8_t *)(0xFFF80000u + (o)))
#else
extern uint8_t sim_ksp[KSP_LEN];
#define KSP_ADR(o) ((const uint8_t *)(sim_ksp + (o)))
#endif
/* Zugriff auf den Baustein (flash/fl.c bzw. Modell). n Halbworte; 0 = in Ordnung */
int  fl_schreiben(unsigned off, const uint16_t *d, int n);
/* Loeschen in kurzen Scheiben: 0 = laeuft noch, 1 = fertig, -1 = Fehler. Dazwischen ist der Rest lesbar. */
int  fl_loeschen(void);
#endif
