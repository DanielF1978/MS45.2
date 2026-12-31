/* Frei programmierbare Ausgaenge und Drehzahlmesser-Signal. Liegt komplett im Flash (2. Teil).
 * Nicht an Hardware. Author: DanielF1978 */
#include "fw.h"

void gpo_init(fw_t *f)
{
    uint8_t *p = (uint8_t *)f->gpo;
    for (unsigned i = 0; i < sizeof f->gpo; i++) p[i] = 0;
    f->gpo_div = 0;
    f->e.gp_adv = 0; f->e.gp_fuel = 0;
}

static int cond(const fw_t *f, unsigned ch, int less, int32_t val, int32_t hys, uint8_t *st)
{
    int32_t x;
    if (!fw_wert(f, ch, &x)) return *st = 0;
    if (*st) val += less ? hys : -hys;
    return *st = less ? x < val : x > val;
}

static int duty(const struct gpo_s *g, const fw_t *f)
{
    int32_t x;
    if (!g->dvar) return g->duty;
    if (!fw_wert(f, g->dvar, &x)) return 0;
    if (x <= g->dx[0]) return g->dy[0];
    for (int i = 1; i < 4; i++)
        if (x <= g->dx[i]) return g->dy[i-1] + (g->dy[i] - g->dy[i-1]) * (x - g->dx[i-1]) / (g->dx[i] - g->dx[i-1]);
    return g->dy[3];
}

/* ein Ausgang (10 ms Raster) */
static void slot(fw_t *f, int i)
{
    const cfg_t *cfg = f->e.cfg;
    const engine_t *e = &f->e;
    const struct gpo_s *g = &cfg->gpo[i];
    gpo_t *s = &f->gpo[i];
    int out = f->io.f.gp[i];
    int run = e->rpm > 0 && f->io.on && !f->inhibit;
    int effect = g->adv || g->fuel;
    /* Ausgang verlangt, aber nicht vergeben (Doppelbelegung): auch keine Wirkung auf den Motor */
    int usable = g->var1 && (!g->out || out);
    if (!usable && !out) { s->on = s->active = 0; return; }
    int want = 0;
    if (usable) {
        int a = cond(f, g->var1, g->flags & GF_LT1, g->val1, g->hys1, &s->c1);
        fw_atem();
        if (g->var2) {
            int b = cond(f, g->var2, g->flags & GF_LT2, g->val2, g->hys2, &s->c2);
            a = g->flags & GF_OR ? a || b : a && b;
        }
        want = a && (run || (g->flags & GF_ALWAYS));
        /* mit Wirkung auf den Motor: nie bei Begrenzer, Schutz oder abgeschalteter Einspritzung */
        if (effect && (e->limit || e->ocut || e->dfco || e->prot || e->rpm < cfg->crank_rpm)) want = 0;
    }
    if (want) {
        s->t_off = 0;
        if (s->t_on < 60000) s->t_on++;
        if (!s->on && s->t_on > g->on_ds * 10u) s->on = 1;
    } else {
        s->t_on = 0; s->locked = 0;
        if (s->t_off < 60000) s->t_off++;
        /* Wirkung auf den Motor endet sofort, die Nachlaufzeit gilt nur fuer reine Schaltausgaenge */
        if (s->on && (effect || !usable || s->t_off > g->off_ds * 10u)) s->on = 0;
    }
    if (s->on && want) { if (s->t_run < 60000) s->t_run++; } else if (!s->on) s->t_run = 0;
    if (g->max_ds && s->t_run >= g->max_ds * 10u) s->locked = 1;
    s->active = s->on && !s->locked && (run || (g->flags & GF_ALWAYS));
    fw_atem();
    if (out) {
        unsigned pm = 0;
        if (s->active) pm = g->flags & GF_PWM ? duty(g, f) * 10u : 1000;
        if ((g->flags & GF_INV) && (run || (g->flags & GF_ALWAYS))) pm = 1000 - (pm > 1000 ? 1000 : pm);
        if (f->inhibit) pm = 0;
        out_set(&f->io.o, out, pm, f->now);
    }
}

/* Je Millisekunde nur ein Teilschritt, damit die Zahnabfrage dazwischen kommt:
 * 0..5 die Ausgaenge, 6 Wirkung zusammenzaehlen, 7 Drehzahlmesser */
void gpo_1ms(fw_t *f)
{
    unsigned step = f->gpo_div;
    f->gpo_div = step >= 9 ? 0 : step + 1;
    const cfg_t *cfg = f->e.cfg;
    engine_t *e = &f->e;
    if (step < NGPO) slot(f, step);
    else if (step == 6) {
        int adv = 0, fuel = 0;
        for (int i = 0; i < NGPO; i++)
            if (f->gpo[i].active) { adv += cfg->gpo[i].adv; fuel += cfg->gpo[i].fuel; }
        e->gp_adv = adv < -300 ? -300 : adv > 100 ? 100 : adv;
        e->gp_fuel = fuel < -30 ? -30 : fuel > 60 ? 60 : fuel;
    } else if (step == 7 && f->io.f.tacho) {
        int t = f->io.f.tacho, run = e->rpm > 0 && f->io.on && !f->inhibit;
        unsigned hz100 = run ? (unsigned)e->rpm * cfg->tacho_ppr * 100u / 60u : 0;    /* 0,01 Hz */
        if (hz100 >= 200) {
            f->io.o.sp[TPU_SLOT(t)].per = TICKS_PER_MS * 1000u * 100u / hz100;
            out_set(&f->io.o, t, 500, f->now);
        } else out_set(&f->io.o, t, 0, f->now);
    }
}
