/* Frei programmierbare Ausgaenge und Drehzahlmesser-Signal. Author: DanielF1978 */
#ifndef GPO_H
#define GPO_H
#include "../engine.h"
#include "adc.h"

typedef struct {
    uint8_t  on, active, locked;       /* Bedingung erfuellt / Ausgang ein / Hoechstdauer abgelaufen */
    uint8_t  c1, c2;                   /* Einzelbedingungen (fuer die Hysterese) */
    uint16_t t_on, t_off, t_run;       /* 10-ms-Schritte */
} gpo_t;

#endif
