/* Bauvariante ohne Seriensoftware: eigener Einsprung ohne Lader-Abbild-Pruefung (die gibt es
 * hier nicht mehr, es gibt nichts, worauf zurueckgefallen werden koennte). _start laeuft selbst
 * noch aus dem Flash (er kopiert ja gerade erst den zeitkritischen Teil ins RAM) und springt erst
 * danach, nach dem Nullen von .bss, in den schon im RAM liegenden Teil (_ram_entry). Author: DanielF1978 */
    .section .ftext,"ax"
    .globl _start
_start:
    lis     1,__stack_top@ha
    addi    1,1,__stack_top@l
    li      2,0
    li      13,0
    li      0,0
    stwu    0,-16(1)
    lis     3,__ram_src@ha
    addi    3,3,__ram_src@l
    lis     4,__ram_dst@ha
    addi    4,4,__ram_dst@l
    lis     5,__ram_len@ha
    addi    5,5,__ram_len@l
0:  cmplwi  5,0
    beq     1f
    lwz     6,0(3)
    stw     6,0(4)
    addi    3,3,4
    addi    4,4,4
    subi    5,5,4
    b       0b
1:  lis     3,__bss_start@ha
    addi    3,3,__bss_start@l
    lis     4,__bss_end@ha
    addi    4,4,__bss_end@l
2:  cmplw   3,4
    bge     3f
    stw     0,0(3)
    addi    3,3,4
    b       2b
3:  b       _ram_entry

    .section .ramtext,"ax"
_ram_entry:
    bl      app_main
4:  b       4b

/* Rueckweg in den Programmiermodus des Bootbereichs. Derselbe Ablauf wie nach einem Reset ohne Endmarken
 * (0xFFF032CC), nur ohne Hardware-Grundeinstellung (steht schon) und ohne Pruefung auf ein startbares Programm.
 * Der Warmeinsprung 0xFFF04EC4 mit r3 = 1 passt hier nicht.
 * Laeuft aus dem Flash, weil der Bootbereich seinen RAM-Bereich loescht. */
    .section .ftext,"ax"
    .globl lader_start
lader_start:
    li      3,0x3972                /* Ausnahmen beim Bootbereich, Unterbrechungen aus */
    mtmsr   3
    li      3,0
    mtspr   560,3                   /* Ausnahmetabelle nicht mehr verlegt */
    isync
    li      0,0
    lis     1,0x40
    lis     13,0x40
    ori     13,13,0x17F0
    lis     2,0xFFE4
    ori     2,2,0x7FF0
    stwu    0,-8(1)
    lis     12,0xFFF0
    ori     12,12,0x51F8            /* RAM des Bootbereichs loeschen */
    mtlr    12
    blrl
    lis     12,0xFFF0
    ori     12,12,0x3460            /* Baustein pruefen */
    mtlr    12
    blrl
    lis     12,0xFFF0
    ori     12,12,0xA1B0            /* Kennungen laden */
    mtlr    12
    blrl
    li      3,0
    lis     12,0xFFF0
    ori     12,12,0x367C            /* Kaltstart des Programmiermodus, 9600 Baud */
    mtlr    12
    blrl
5:  b       5b
