#include "out.h"

const outdef_t outdef[OUT_N] = {
    [OUT_X4_10]  = { OT_TPU, 7, 1, 0 },        /* Pumpenrelais, low = ein */
    [OUT_X4_3]   = { OT_TPU, 8, 1, 0 },        /* Sekundaerluftpumpe */
    [OUT_X3_6]   = { OT_TPU, 4, 0, 0 },        /* Einspritzendstufe BMW-Zyl 2 */
    [OUT_X3_7]   = { OT_TPU, 5, 0, 0 },        /* Einspritzendstufe BMW-Zyl 4 */
    [OUT_X4_4]   = { OT_MPWM, 0, 0, 0x88 },    /* E-Luefter */
    [OUT_X3_21]  = { OT_MPWM, 0, 0, 0x90 },    /* Tankentlueftung */
    [OUT_ISA_A]  = { OT_MPWM, 0, 1, 0x80 },    /* Leerlaufsteller, Spule A (Pin 22 oder 23) */
    [OUT_ISA_B]  = { OT_MPWM, 0, 0, 0x98 },    /* Leerlaufsteller, Spule B */
    [OUT_VANOS0] = { OT_MDA, 0, 1, 0xF8 },
    [OUT_VANOS1] = { OT_MDA, 0, 1, 0x70 },
    [OUT_X2_1]   = { OT_MDA, 0, 1, 0xE8 },     /* Lambdaheizungen */
    [OUT_X2_2]   = { OT_MDA, 0, 1, 0xF0 },
    [OUT_X2_6]   = { OT_MDA, 0, 0, 0xD8 },
    [OUT_X2_12]  = { OT_MDA, 0, 0, 0xE0 },
    [OUT_X3_40]  = { OT_SPI, 0x0A, 0, 0 },
    [OUT_X3_39]  = { OT_SPI, 0x0B, 0, 0 },
    [OUT_X4_18]  = { OT_SPI, 0x0E, 0, 0 },
    [OUT_X4_19]  = { OT_SPI, 0x18, 0, 0 },
    [OUT_X4_2]   = { OT_SPI, 0x19, 0, 0 },
    [OUT_X4_20]  = { OT_SPI, 0x1A, 0, 0 },
    [OUT_X4_30]  = { OT_SPI, 0x1B, 0, 0 },
    [OUT_X4_29]  = { OT_SPI, 0x1D, 0, 0 },
    [OUT_X4_21]  = { OT_SPI, 0x1E, 0, 0 },
    [OUT_X3_12]  = { OT_SPI, 0x13, 0, 0 },     /* Kennfeldthermostat, Serie: 1 Hz */
    [OUT_X4_17]  = { OT_TPU, 0x19, 0, 0 },     /* Drehzahlsignal: 3 Impulse je Umdrehung */
};

/* MDASM-Betriebsart (OPWM) und Periode: 16, 15, 14, 13, 12, 11, 9, 7 Bit */
static const struct { uint8_t mode; uint16_t per; } mda[8] = {
    {0x8,0xFFFF}, {0x9,0x7FFF}, {0xA,0x3FFF}, {0xB,0x1FFF}, {0xC,0x0FFF}, {0xD,0x07FF}, {0xE,0x01FF}, {0xF,0x007F} };

int out_can_pwm(int id) { return id > 0 && id < OUT_N && outdef[id].type != OT_SPI && outdef[id].type != OT_NONE; }

void out_init(outs_t *o, const cfg_t *g)
{
    uint8_t *p = (uint8_t *)o;
    for (unsigned i = 0; i < sizeof *o; i++) p[i] = 0;
    o->tpu_inv_inj = g->inj_invert;
    WR(MCPSMSCR, 0x8002);                       /* MIOS-Vorteiler ein, Teiler 2 wie Serie: 20 MHz (0x8000 waere Teiler 16) */
    WR(MMCSM22 + 6, 0x0600 | (256 - 160));
    WR(MMCSM22 + 2, 0);
    WR(MMCSM22 + 0, 0xFFFF);
}

/* arg = Kanal, Bit 4 = TPU_B (wie die BMW-Kanalnummer) */
static void tpu_befehl(const outs_t *o, int id, uint16_t was, uint32_t t)
{
    int ch = outdef[id].arg, b = ch >> 4;
    tpu_oc(b ? TPU_B : TPU_A, ch & 15, was, (uint16_t)(t + (b ? o->off_b : 0)));
}

static void tpu_pin(const outs_t *o, int id, int active, uint32_t now)
{
    int low_active = outdef[id].inv;
    if (!low_active && o->tpu_inv_inj && id != OUT_X4_17) low_active = 1;       /* Einspritz-Endstufen invertiert */
    tpu_befehl(o, id, active != low_active ? OC_FORCE_HIGH : OC_FORCE_LOW, now);
}

static void mda_set(const outs_t *o, int id, unsigned d)
{
    uint32_t base = 0x306000u + outdef[id].addr, p = o->per[id], x = p * d / 1000;
    uint32_t b = outdef[id].inv ? x : p - x;                 /* wie Serie: Flag bestimmt die Zaehlweise */
    WR(base + 2, b == p ? 0xFFFF : b);
}

void out_setup(outs_t *o, int id, unsigned freq_hz)
{
    if (id <= 0 || id >= OUT_N || outdef[id].type == OT_NONE) return;
    const outdef_t *d = &outdef[id];
    unsigned f = freq_hz < 1 ? 1 : freq_hz > 1000 ? 1000 : freq_hz;
    o->used |= 1u << id;
    o->duty[id] = 0;
    if (d->type == OT_TPU) {
        o->sp[TPU_SLOT(id)].per = TICKS_PER_MS * 1000u / f;
        tpu_pin(o, id, 0, 0);
        tpu_channel(d->arg >> 4 ? TPU_B : TPU_A, d->arg & 15, FN_OC, 0, PRIO_LOW);
        tpu_pin(o, id, 0, 0);
    } else if (d->type == OT_SPI) o->spi_m |= 1u << d->arg;
    else if (d->type == OT_MPWM) {
        uint32_t base = 0x306000u + d->addr, div = 1;
        while (20000000u / div / f > 65535u && div < 256) div++;
        uint32_t p = 20000000u / div / f;
        if (p > 65535u) p = 65535u;
        o->per[id] = p;
        WR(base + 6, (d->inv << 11) | ((256 - div) & 0xFF));  /* noch gesperrt */
        WR(base + 0, p);
        WR(base + 2, p);                                     /* aus */
        WR(base + 6, 0x0400 | (d->inv << 11) | ((256 - div) & 0xFF));
    } else if (d->type == OT_MDA) {
        uint32_t base = 0x306000u + d->addr;
        int best = 0;
        uint32_t err = ~0u;
        for (int i = 0; i < 8; i++) {                        /* naechstliegende Stufe */
            uint32_t got = MDA_CLK * 10u / (mda[i].per + 1u), want = f * 10u;
            uint32_t e = got > want ? got * 100u / want : want * 100u / got;
            if (e < err) { err = e; best = i; }
        }
        o->per[id] = mda[best].per;
        WR(base + 6, 0);
        WR(base + 0, 0);
        mda_set(o, id, 0);
        WR(base + 6, (d->inv << 11) | 0x20 | mda[best].mode);    /* Bus wie Serie (MMCSM22) */
    }
}

void out_set(outs_t *o, int id, unsigned permille, uint32_t now)
{
    if (id <= 0 || id >= OUT_N || !(o->used & (1u << id))) return;
    const outdef_t *d = &outdef[id];
    unsigned v = o->test == id ? o->test_pct * 10u : permille;
    if (v > 1000) v = 1000;
    if (d->type == OT_SPI) {
        v = v >= 500 ? 1000 : 0;
        if (v) o->spi |= 1u << d->arg; else o->spi &= ~(1u << d->arg);
    } else if (d->type == OT_MPWM) {
        if (v != o->duty[id]) WR(0x306000u + d->addr + 2, o->per[id] - (uint32_t)o->per[id] * v / 1000);
    } else if (d->type == OT_MDA) {
        if (v != o->duty[id]) mda_set(o, id, v);
    } else {
        spwm_t *s = &o->sp[TPU_SLOT(id)];
        if (v == 0 || v == 1000) {                           /* Dauerpegel */
            if (s->run || o->duty[id] != v) tpu_pin(o, id, v != 0, now);
            s->run = 0;
        } else {
            s->high = s->per * v / 1000;                     /* gilt ab der naechsten Flanke */
            if (!s->run) {
                s->run = 1; s->armed = 0; s->level = 0; s->t_start = now; s->edge = now + s->high;
                tpu_pin(o, id, 1, now);
            }
        }
    }
    o->duty[id] = v;
}

void out_fast(outs_t *o, uint32_t now)
{
    for (int i = 0; i < OUT_N_TPU; i++) {
        spwm_t *s = &o->sp[i];
        if (!s->run) continue;
        int id = i == OUT_N_TPU - 1 ? OUT_X4_17 : OUT_X4_10 + i;
        if ((int32_t)(now - s->edge) >= 0) {                 /* Flanke vorbei */
            if (!s->armed) tpu_pin(o, id, s->level, now);    /* nicht mehr rechtzeitig: sofort */
            s->armed = 0;
            if (s->level) { s->level = 0; s->edge = s->t_start + s->high; }
            else {
                s->level = 1; s->t_start += s->per;
                if ((int32_t)(now - s->t_start) > (int32_t)s->per) s->t_start = now;
                s->edge = s->t_start;
            }
        }
        if (!s->armed && (int32_t)(s->edge - now) > 0 && (int32_t)(s->edge - now) <= 0x6000) {
            int low_active = outdef[id].inv || (o->tpu_inv_inj && id != OUT_X4_17);
            tpu_befehl(o, id, s->level != low_active ? OC_HIGH_AT_MATCH : OC_LOW_AT_MATCH, s->edge);
            s->armed = 1;
        }
    }
}
