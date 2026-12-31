#include "tpu.h"
#include "../engine.h"

static void field(uint32_t reg_hi, int ch, int width, int val)
{   /* Feld je Kanal in einer Registerfamilie: hoechste Kanaele im ersten Wort */
    int per = 16 / width, words = 16 / per;
    uint32_t r = reg_hi + 2u * (words - 1 - ch / per);
    int sh = (ch % per) * width;
    uint16_t v = RD(r);
    v = (v & ~(((1u << width) - 1) << sh)) | (val << sh);
    WR(r, v);
}

IN_FLASH void tpu_init_module(uint32_t m)
{
    WR(m + TPUMCR, TPUMCR_VAL);      /* Vorteiler sind nach Reset nur einmal schreibbar */
    WR(m + CIER, 0);                 /* kein Interrupt, die Hauptschleife fragt CISR ab */
    WR(m + CPR0, 0); WR(m + CPR0 + 2, 0);
    /* Hilfskanal: OC mit Host-Sequenz %10 kopiert nur TCR1/TCR2 nach $EC/$EE */
    tpu_channel(m, TPU_TIMECH, FN_OC, 2, PRIO_LOW);
}

IN_FLASH void tpu_channel(uint32_t m, int ch, int func, int hsq, int prio)
{
    field(m + CPR0, ch, 2, PRIO_OFF);
    field(m + CFSR0, ch, 4, func);
    field(m + HSQR0, ch, 2, hsq);
    field(m + CPR0, ch, 2, prio);
}

int tpu_hsr(uint32_t m, int ch, int code)
{
    uint32_t r = m + HSRR0 + (ch < 8 ? 2u : 0u);
    int sh = (ch % 8) * 2;
    for (int n = 0; (RD(r) >> sh) & 3; n++)
        if (n > 1000) return 1;      /* TPU antwortet nicht */
    WR(r, code << sh);               /* Nullen lassen andere Anforderungen unberuehrt */
    return 0;
}

void tpu_oc(uint32_t m, int ch, uint16_t control, uint16_t time)
{
    uint32_t r = m + HSRR0 + (ch < 8 ? 2u : 0u);
    for (int n = 0; (RD(r) >> ((ch % 8) * 2)) & 3; n++)
        if (n > 1000) return;
    WR(PRAM(m, ch, 0x0C), time);                  /* Referenzzeit (freies Wort) */
    WR(PRAM(m, ch, 0x00), control);
    WR(PRAM(m, ch, 0x02), 0);                     /* OFFSET */
    WR(PRAM(m, ch, 0x04), ch * 16 + 0x0C);        /* REF_ADDR1 -> Wort mit der Zielzeit */
    tpu_hsr(m, ch, 1);                            /* host-initiierter Vergleich */
}

int tpu_flag(uint32_t m, int ch)
{
    if (!((RD(m + CISR) >> ch) & 1)) return 0;
    WR(m + CISR, ~(1u << ch));                    /* 0 schreiben loescht, 1 laesst stehen */
    return 1;
}

uint16_t tpu_tcr1(uint32_t m)
{
    tpu_flag(m, TPU_TIMECH);
    tpu_hsr(m, TPU_TIMECH, 1);
    for (int n = 0; n < 10000 && !tpu_flag(m, TPU_TIMECH); n++) ;
    return RD(PRAM(m, 14, 0x0C));                 /* $EC */
}

IN_FLASH void tpu_nitc_init(uint32_t m, int ch, int rising)
{
    field(m + CPR0, ch, 2, PRIO_OFF);
    WR(PRAM(m, ch, 0x00), rising ? 0x0007 : 0x000B);  /* Eingang, TCR1, Flanke */
    WR(PRAM(m, ch, 0x02), 0);
    WR(PRAM(m, ch, 0x04), 1);                          /* MAX_COUNT: jede Flanke */
    WR(PRAM(m, ch, 0x06), 0);
    tpu_channel(m, ch, FN_NITC, 1, PRIO_HIGH);         /* %01 = fortlaufend */
    tpu_hsr(m, ch, 1);                                 /* Start im TCR-Modus */
    tpu_flag(m, ch);
}
