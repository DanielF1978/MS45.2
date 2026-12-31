/* Nachkatsonden. Liegt komplett im Flash. Nicht an Hardware. */
#include "fw.h"

void nk_init(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    nk_t *n = &f->nk;
    uint8_t *p = (uint8_t *)n;
    for (unsigned i = 0; i < sizeof *n; i++) p[i] = 0;
    f->e.lam_ofs[0] = f->e.lam_ofs[1] = 0;
    if (!g->nk_on) return;
    n->n = g->nk_on > 1 ? 2 : 1;
    for (int i = 0; i < n->n; i++) {
        int id = g->nk_heat_out[i];
        if (id > 0 && id < OUT_N && out_can_pwm(id) && !(f->io.o.used & (1u << id))) {
            out_setup(&f->io.o, id, 200);
            n->out[i] = id;
        }
    }
}

/* alle 100 ms je Bank */
static void bank(fw_t *f, int i)
{
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    nk_t *n = &f->nk;
    nk_bank_t *b = &n->b[i];
    unsigned vbat = f->s.vbat_mv, veff = 0;
    int run = f->io.on && !f->inhibit && e->rpm >= g->crank_rpm && vbat > 9000 && vbat < 16500;

    b->mv = (uint32_t)adc_read(&f->adc, AD_NK1 + i) * 5000u / 1023u;
    if (!f->io.on) b->fault = 0;
    if (!run) { b->state = NK_OFF; b->t = 0; b->ready = 0; b->t_high = b->t_low = 0; }
    else {
        b->t += 100;
        if (b->state == NK_OFF) { b->state = NK_PRE; b->t = 0; }
        if (b->state == NK_PRE) {                            /* Kondenswasser: nur 2 V */
            veff = 2000;
            if (b->t >= g->nk_pre_s * 1000u) { b->state = NK_HEAT; b->t = 0; }
        } else veff = g->nk_heat_mv;

        if (b->mv > 1200) { if (++b->t_high >= 20) b->fault |= NKF_HIGH; } else b->t_high = 0;
        if (b->state == NK_HEAT && b->mv < 20) { if (++b->t_low >= 300) b->fault |= NKF_LOW; } else b->t_low = 0;
        /* betriebsbereit, sobald die warme Sonde die Ruhespannung (um 0,45 V) verlassen hat */
        if (b->state == NK_HEAT && b->t > 20000 && (b->mv < 350 || b->mv > 550)) b->ready = 1;
        if (b->fault) b->ready = 0;
    }
    if (n->out[i]) {
        uint32_t duty = 0;
        if (veff && vbat > 6000) {
            uint32_t q = veff * 1000u / vbat;
            duty = q >= 1000 ? 1000 : q * q / 1000;
        }
        out_set(&f->io.o, n->out[i], duty, f->now);
    }
}

/* Langsamer Trim: hinten mager (Spannung tief) -> vorne fetter regeln */
static void trim(fw_t *f, int i)
{
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    const nk_bank_t *b = &f->nk.b[i];
    int ofs = e->lam_ofs[i];
    if (!g->nk_ctl || b->fault) ofs = 0;
    else if (b->ready && g->lam_ctl && f->lam.b[i].ready && !f->lam.b[i].fault &&
             !e->dfco && !e->limit && !e->ocut && !e->scut && !e->als_on && !e->ae_ms) {
        if (b->mv + 50 < g->nk_target_mv) ofs--;
        else if (b->mv > g->nk_target_mv + 50) ofs++;
    }
    int lim = g->nk_limit;
    e->lam_ofs[i] = ofs > lim ? lim : ofs < -lim ? -lim : ofs;
}

void nk_10ms(fw_t *f)
{
    nk_t *n = &f->nk;
    if (!n->n) return;
    int step = n->div;
    if (++n->div >= 10) n->div = 0;
    int i = step == 2 ? 0 : step == 7 ? 1 : -1;
    if (i >= 0 && i < n->n) { bank(f, i); trim(f, i); }
    if (n->n == 1) f->e.lam_ofs[1] = f->e.lam_ofs[0];      /* eine Sonde fuer beide Baenke */
}
