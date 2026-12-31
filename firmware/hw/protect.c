/* Motorschutz. Liegt komplett im Flash (2. Teil). */
#include "fw.h"
#include "save.h"

#define BIT(n) (1u << (n))
#define LATER(t, limit) ((t) < (limit) ? ++(t) >= (limit) : 1)     /* 1 = lange genug */

/* Abmagerung unter Last, alle 10 ms */
static void lean(fw_t *f, const cfg_t *g)
{
    prot_t *p = &f->prot;
    const engine_t *e = &f->e;
    int gas = g->etc_on ? f->s.pedal_pct : f->s.tps_pct;
    if (!g->lean_on) { p->lean = 0; p->lean_10 = 0; return; }
    if (p->lean) { if (gas < 5 || !e->rpm) p->lean = 0; return; }        /* Gas weg hebt auf */
    int load = ec_load(g, &f->s), mager = 0;
    if (load >= g->lean_load && e->rpm >= g->lean_rpm && !e->dfco && !e->limit && !e->ocut && !e->scut && !e->als_on) {
        int soll = lam_get(g, e->rpm, load) + 10 * g->lean_delta;
        for (int i = 0; i < 2 && i < g->lam_on; i++)
            if (f->lam.b[i].ready && f->lam.b[i].lambda > soll) mager = 1;
    }
    if (!mager) p->lean_10 = 0;
    else if (LATER(p->lean_10, g->lean_ms10)) { p->lean = 1; p->lean_10 = 0; }
}

static int can_value(const fw_t *f, int ch, int16_t *v)
{
    if (!(f->can.ext_valid & BIT(ch - CH_EXT))) return 0;
    *v = f->can.ext[ch - CH_EXT];
    return 1;
}

/* -> 1 = Geber fehlt oder unplausibel */
static int oil_sensors(fw_t *f, const cfg_t *g)
{
    prot_t *p = &f->prot;
    int bad = 0;
    p->oil_c = -1000; p->oil_kpa = -1;
    if (g->oilt_src == PS_AN) {
        int raw = adc_read(&f->adc, AD_OILT);
        if (raw < 10 || raw > 1020) bad = 1; else p->oil_c = ntc_get(&g->clt_ntc, raw);
    } else if (g->oilt_src == PS_CAN && !can_value(f, CH_OILT, &p->oil_c)) bad = 1;
    if (g->oilp_src == PS_AN) {
        int raw = adc_read(&f->adc, AD_OILP);
        if (raw < 10 || raw > 1020) bad = 1;
        else p->oil_kpa = g->oilp_kpa0 + (g->oilp_kpa1023 - (int)g->oilp_kpa0) * raw / 1023;
    } else if (g->oilp_src == PS_CAN && !can_value(f, CH_OILP, &p->oil_kpa)) bad = 1;
    return bad;
}

static void debounce(prot_t *p, int n, int on)
{
    if (!on) { p->t[n] = 0; p->active[0] &= ~BIT(n); return; }
    if (LATER(p->t[n], 50)) p->active[0] |= BIT(n);
}

/* Fehlerbits fuer den Speicher, alle 10 ms; nur eingerichtete Geber zaehlen */
static void errors(fw_t *f, const cfg_t *g)
{
    prot_t *p = &f->prot;
    for (int i = AD_CLT; i <= AD_VBAT; i++)
        debounce(p, i, (f->fault & BIT(i)) && (i != AD_MAP || g->load_mode == LM_MAP || g->boost_out || g->baro_on));
    debounce(p, DT_HFM, f->hfm_fail && g->load_mode == LM_HFM);
    fw_atem();
    debounce(p, DT_ETC, f->etc.fault && g->etc_on);
    debounce(p, DT_KNOCK, g->knk_on && f->knk.fault);
    debounce(p, DT_CONFIG, f->io.f.err);
    for (int i = 0; i < 2; i++) {
        fw_atem();
        debounce(p, DT_LAM1 + i, g->lam_on > i && f->lam.b[i].fault);
        debounce(p, DT_VVT_IN + i, g->vvt_ch[i] && f->io.f.vvt[i].fault);
        debounce(p, DT_NK1 + i, g->nk_on > i && f->nk.b[i].fault);
    }
}

/* Oel und Hoehenwert, alle 10 ms */
static void oil(fw_t *f, const cfg_t *g)
{
    prot_t *p = &f->prot;
    engine_t *e = &f->e;
    /* Hoehenwert: Saugrohrdruck bei stehendem Motor */
    unsigned roh = g->ch_baro != g->ch_clt ? adc_read(&f->adc, AD_BARO) : 0;
    if (roh >= 0x33 && roh <= 0x3CD) e->baro = k4_get(&g->baro_kl, roh);       /* eigener Sensor im Steuergeraet, Grenzen wie Serie */
    else if (!e->rpm) {
        if (!(f->fault & BIT(AD_MAP)) && f->s.map_kpa >= 60 && f->s.map_kpa <= 110) {
            if (LATER(p->off_10, 20)) e->baro = f->s.map_kpa;
        }
    } else p->off_10 = 0;

    debounce(p, DT_OILSENS, oil_sensors(f, g));
    if (e->rpm < 500 || e->rpm < g->crank_rpm) p->run_10 = 0; else if (p->run_10 < 300) p->run_10++;
    if (!e->rpm) p->oilp = 0;
    int low = p->run_10 >= 300 && p->oil_kpa >= 0 && p->oil_kpa < curve_get(&g->oilp_min, e->rpm);
    if (!low) p->oilp_10 = 0;
    else if (LATER(p->oilp_10, 50)) p->oilp = 1;                         /* bleibt bis Motorstillstand */
    e->oil_ok = p->oil_c != -1000; e->oil_c = p->oil_c;
    if (p->oil_c == -1000 || !g->oilt_max) p->oilt = 0;
    else if (p->oil_c > g->oilt_max) p->oilt = 1;
    else if (p->oil_c < g->oilt_max - 5) p->oilt = 0;
}

void prot_5ms(fw_t *f)
{
    prot_t *p = &f->prot;
    engine_t *e = &f->e;
    const cfg_t *g = e->cfg;
    if (p->div) errors(f, g);
    else { lean(f, g); fw_atem(); oil(f, g); }
    p->div = !p->div;

    /* Wirkung auf den Motor */
    e->prot = p->lean * PR_LEAN | p->oilp * PR_OILP | p->oilt * PR_OILT;
    e->prot_cut = p->lean || (p->oilp && g->oilp_act == 2);
    e->prot_rpm = (p->oilp && g->oilp_act == 1) || p->oilt ? g->prot_rpm : 0;
    uint32_t a = p->active[0] & ~(BIT(DT_LEAN) | BIT(DT_OILP) | BIT(DT_OILT) | BIT(DT_BOOST));
    p->active[0] = a | p->lean * BIT(DT_LEAN) | p->oilp * BIT(DT_OILP) | p->oilt * BIT(DT_OILT) | (e->ocut != 0) * BIT(DT_BOOST);
    if (f->io.on) for (int i = 0; i < 2; i++) p->gesehen[i] |= p->active[i];
}

void dt_set(fw_t *f, int n, int an)
{
    uint32_t *a = &f->prot.active[n >> 5], b = BIT(n & 31);
    if (an) *a |= b; else *a &= ~b;
}

/* ---- Fehlerspeicher ------------------------------------------------------------------ */
static uint8_t csum(const uint8_t *p) { uint8_t s = 0x5A; for (int i = 4; i < DTC_LEN; i++) s += p[i]; return s; }
static void seal(dtc_t *d) { d->img[0] = 'F'; d->img[1] = 'M'; d->img[2] = csum(d->img); d->img[3] = 2; }
static unsigned ort(unsigned i) { return i < DTC_TEIL ? DTC_BASE + i : DTC_BAS2 + i - DTC_TEIL; }

void dtc_load(dtc_t *d)
{
    uint8_t *p = d->img;
    for (int i = 0; i < DTC_LEN; i += 4) ee_rd(ort(i), p + i, i + 4 > DTC_LEN ? DTC_LEN - i : 4);
    if (p[0] == 'F' && p[1] == 'M' && p[2] == csum(p) && p[3] == 2) return;
    /* der zweite Teil gehoerte frueher zum Speicherplatz: fremd ist er nur, wenn auch der erste es ist */
    int ff = 1, nul = 1;
    for (int i = 0; i < DTC_TEIL; i++) { ff &= p[i] == 0xFF; nul &= !p[i]; }
    uint8_t h[4];
    ee_rd(SV_BASE, h, 4);
    if (h[0] != 'M' || h[1] != '5')
        for (int i = DTC_TEIL; i < DTC_LEN; i++) { ff &= p[i] == 0xFF; nul &= !p[i]; }
    d->foreign = !ff && !nul && !(p[0] == 'F' && p[1] == 'M');       /* fremde Daten nie ueberschreiben */
    for (int i = 0; i < DTC_LEN; i++) p[i] = 0;
}

void dtc_clear(dtc_t *d)
{
    for (int i = 4; i < DTC_LEN; i++) d->img[i] = 0;
    d->seen[0] = d->seen[1] = 0; d->dirty = 1; d->pos = 0;
}

void dtc_step(dtc_t *d, const uint32_t active[2], uint16_t rpm, int ee_free)
{
    const uint32_t neu[2] = { active[0] & ~d->seen[0], active[1] & ~d->seen[1] };
    if (neu[0] | neu[1]) {
        for (int i = 0; i < NDTC; i++) {
            if (!(neu[i >> 5] & BIT(i & 31))) continue;
            uint8_t *x = d->img + 4 + 2 * i;
            if (x[0] < 255) x[0]++;
            x[1] = rpm >= 25500 ? 255 : rpm / 100;
        }
        d->seen[0] |= neu[0]; d->seen[1] |= neu[1]; d->dirty = 1; d->pos = 0;
    }
    if (d->foreign || !ee_free || (!d->pos && !d->dirty) || ee_busy()) return;
    if (!d->pos) { seal(d); d->dirty = 0; }
    ee_wr2(ort(d->pos), d->img + d->pos);                     /* 2 Byte je Schreibbefehl */
    if ((d->pos += 2) >= DTC_LEN) d->pos = 0;
}
