/* Bauvariante ohne Seriensoftware: Einsprungpunkte, die der Bootbereich ueber seine eigene
 * Sprungtabelle anspringt (0xFFF717B4 die Anwendung, die uebrigen 13 Adressen alle Arten von
 * Ausnahmen/Interrupts). Hier genuegt hier ein gemeinsamer eigener Behandler (_fault): Wartet auf den Hardware-
 * Watchdog, der den Bootbereich unveraendert wieder durchlaeuft. Author: DanielF1978 */
    .section .e_app,"ax"
    .globl _entry
_entry:
    b       _start

    .section .e_fault,"ax"
    .globl _fault
_fault:
    b       _fault                  /* keine Ausnahme wird erwartet; der Watchdog setzt zurueck */

/* 13 Adressen aus der Sprungtabelle im internen Flash (0x8 ist die Anwendung, siehe .e_app oben;
   die uebrigen 13 Eintraege fuehren alle hierher). */
    .section .f01,"ax"
    b       _fault
    .section .f02,"ax"
    b       _fault
    .section .f03,"ax"
    b       _fault
    .section .f04,"ax"
    b       _fault
    .section .f05,"ax"
    b       _fault
    .section .f06,"ax"
    b       _fault
    .section .f07,"ax"
    b       _fault
    .section .f08,"ax"
    b       _fault
    .section .f09,"ax"
    b       _fault
    .section .f10,"ax"
    b       _fault
    .section .f11,"ax"
    b       _fault
    .section .f12,"ax"
    b       _fault
    .section .f13,"ax"
    b       _fault
