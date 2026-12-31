/* BSD, Lenkradtasten, Oelstand, Wegimpulse. Liegt im Flash (4. Teil).
 * BSD: 1200 Bit/s, jedes Bit beginnt mit einem Impuls: 104 us = Takt, 364 us = 0, 676 us = 1. Der Takt laeuft immer.
 * Telegramm: Start 0, Adresse 3, Register 4 (hoechstes Bit = schreiben), Paritaet, dann 8 Daten, Paritaet, Bestaetigung.
 * Beim Lesen sendet das Steuergeraet nur Takte, die Lichtmaschine verlaengert sie.
 * Jeder Baustein (BSD, Lenkrad, Oelstand) laesst sich ueber features.h abwaehlen, siehe dort. Author: DanielF1978 */
#include "fw.h"
#include "../features.h"

#define GEN_ADR 6u
#if FEAT_BSD_GEN
static int gerade(unsigned x) { x ^= x >> 8; x ^= x >> 4; x ^= x >> 2; return (x ^ x >> 1) & 1; }
#endif

IN_FLASH void bus_init(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    bus_t *b = &f->bus;
    (void)g; (void)b;
#if FEAT_BSD_GEN || FEAT_MFL
    for (int ch = BUS_RX; ch <= MFL_CH; ch++) {
#if !FEAT_BSD_GEN
        if (ch <= BUS_TX) continue;
#endif
#if !FEAT_MFL
        if (ch == MFL_CH) continue;
#endif
        if (!(ch == MFL_CH ? g->mfl_on : g->bsd_on)) continue;
        b->m |= 1u << ch;
        int tx = ch == BUS_TX;
        WR(PRAM(TPU_B, ch, 0), tx ? 0x0091 : 0x000F);      /* PWM bzw. PTA (beide Flanken), TCR1 */
        WR(PRAM(TPU_B, ch, 2), 0x0100);                    /* PTA: jeder Impuls */
        WR(PRAM(TPU_B, ch, 4), US(104));                   /* PWM: Impulsdauer und Periode */
        WR(PRAM(TPU_B, ch, 6), tx ? US(832) : 0);
        tpu_channel(TPU_B, ch, tx ? FN_PWM : FN_PTA, ch == BUS_RX, PRIO_MID);
        tpu_hsr(TPU_B, ch, tx ? 2 : 3);
    }
#endif
    if (f->fq_ch == FQ_X4_22) {                            /* Flanken zaehlt MMCSM6, die Zeit haelt MDASM11 fest */
        WR(0x306032, 0); WR(0x306036, 0x0400);
        WR(0x30605E, 0x0022);
    }
}

#if FEAT_BSD_GEN
/* Telegramm auswerten und das naechste vorbereiten: schreiben 0, lesen 0, lesen 2 */
__attribute__((noinline)) static void naechstes(fw_t *f)
{
    bus_t *b = &f->bus;
    if (b->job) {
        unsigned d = b->rx >> 2 & 0xFF;
        if (b->rn == 19 && !(b->rs & 0x7FFFE) && !gerade(b->rx & 0x3FC00) && !gerade(b->rx & 0x3FE)) {
            b->stumm = 0; b->st |= BST_GEN;
            if (b->job == 1) b->ist = d;
            else { b->last = d & 31; b->st = (b->st & ~BST_FEHL) | (d >> 5) << 2; }
        } else if (b->stumm < 12) b->stumm++;
        else { b->st &= ~(BST_GEN | BST_FEHL); b->last = 0; }
    }
    b->job = b->job >= 2 ? 0 : b->job + 1;
    unsigned k = GEN_ADR << 4 | (b->job == 0 ? 8 : b->job == 2 ? 2 : 0);
    k = k << 1 | gerade(k);
    b->tx = k << 23; b->tn = 9;
    if (!b->job) { b->tx |= (uint32_t)(b->soll << 1 | gerade(b->soll)) << 14; b->tn = 18; }
    b->rn = 0; b->pause = 0;
}
#endif

IN_FLASH void bus_poll(fw_t *f)
{
    bus_t *b = &f->bus;
    (void)b;
#if FEAT_BSD_GEN
    if (tpu_flag(TPU_B, BUS_RX)) {                         /* Leitung war so lange low; das eigene Senden kommt mit zurueck */
        unsigned w = RD(PRAM(TPU_B, BUS_RX, 0x0A));
        int daten = w >= US(268) && w <= US(756);
        if ((b->rn || daten) && b->rn < 19) {
            b->rx = b->rx << 1 | (w >= US(470)); b->rs = b->rs << 1 | !daten;
            if (++b->rn == 1) b->rs = b->rx = 0;           /* Startbit */
        }
    }
    if (tpu_flag(TPU_B, BUS_TX)) {                         /* Bit beginnt: Dauer des naechsten festlegen */
        unsigned w = US(104);
        if (b->tn) { w = b->tx >> 31 ? US(676) : US(364); b->tx <<= 1; b->tn--; }
        else if (++b->pause >= 100) naechstes(f);
        WR(PRAM(TPU_B, BUS_TX, 4), w);
    }
#endif
#if FEAT_MFL
    if (tpu_flag(TPU_B, MFL_CH)) {                         /* 8 Impulse, 168 us = 0, 336 us = 1, hoechstes Bit zuerst */
        unsigned w = RD(PRAM(TPU_B, MFL_CH, 0x0A));
        if (f->now - b->mt > 4 * TICKS_PER_MS) b->mn = 0;
        b->mt = f->now;
        b->mv = b->mv << 1 | (w >= US(250));
        if (w < US(120) || w > US(400)) b->mn = 100;
        if (++b->mn == 8) {
            unsigned v = ~b->mv & 0xFF, t = 0;
            if ((v & 0x4A) != 0x4A) t = ((v & 0x24) == 0x24) | ((v & 0x48) == 0x48) << 1 | (v & 2) << 1 | ((v & 0x90) == 0x90) << 3;
            if (t & ~b->tasten & 1) b->mfl_an ^= 1;
            b->tasten = t; b->m_ms = 250; b->st |= BST_MFL;
        }
    }
#endif
}

void bus_1ms(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    bus_t *b = &f->bus;
    (void)g;
#if FEAT_OIL_LEVEL
    if (g->ol_on) {                                        /* Dauer des gewaehlten Pegels: 254 ms = 147, 698 ms = 61 */
        int p = RD(SW_OEL_REG) >> 15 ^ (g->ol_on & 1);
        if (p != b->ol_pin) {                              /* nach der Uhr: bei Ueberlast fallen 1-ms-Takte aus */
            unsigned ms = (f->now - b->ol_t) / TICKS_PER_MS;
            if (p && ms >= 150 && ms <= 800) b->ol_ms = ms;
            b->ol_t = f->now; b->ol_pin = p;
        }
    }
#endif
    if (f->takt & 3) return;                               /* alle 4 ms */
#if FEAT_MFL
    if (!b->m_ms || !f->io.on) { b->mfl_an = b->tasten = 0; b->st &= ~BST_MFL; } else b->m_ms--;
#endif
    b->st = (b->st & ~(BST_PIN0 | BST_PIN1)) | (RD(MPIO_DR) & MPIO_FREI ? BST_PIN0 : 0) | (RD(SW_FREI_REG) >> 15 ? BST_PIN1 : 0);
#if FEAT_BSD_GEN
    if (g->bsd_on) {                                       /* beim Start entlasten: niedrigste Spannung */
        int u = f->e.rpm < 500 ? 0 : k4_get(&g->bsd_ug, f->s.iat_c) - 106;
        b->soll = (g->bsd_lr & 3) << 6 | (u < 0 ? 0 : u > 54 ? 54 : u);
    }
#endif
    if (f->fq_ch == FQ_X4_22) {
        uint16_t z = RD(0x306030), t = RD(0x306058);
        f->sf.fq_z = z; f->sf.fq_t += (uint16_t)(t - b->v_alt) * 20u; b->v_alt = t;         /* 8 us -> 0,4 us */
    }
}
