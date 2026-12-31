#include "lambda.h"

#define CMD_IDENT 0x48AAu
#define CMD_INIT  0x6CAAu
#define CMD_DIAG  0x78AAu
#define CMD_WR    0x5600u
#define INIT_RUN  0x89u                 /* wie Serie */
#define INIT_OFS  0x8Du                 /* zusaetzlich Bit 2: Lambda-Offsetabgleich */
#define INIT_AUS  0xC9u                 /* Bit 6: Pumpstrom aus */
/* CJ125 (Bosch-Datenblatt 1 279 923 679): zweites INIT-Register. Bit 4 ENSCUN schaltet die Kurzschlusserkennung nach
 * Plus an UN ein, die nach dem Reset aus ist. Bits 3:0 = Pumpreferenzstrom fuer die LSU 4.9, bei der LSU 4.2 aus. */
#define CMD_INIT2 0x7EAAu
#define CMD_WR2   0x5A00u
#define INIT2_RUN 0x10u
#define OFS_SOLL  307                   /* c_vls_lsl_ofs_sp */

static int clamp(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }

static int cj(int i, uint16_t cmd, uint8_t *data)
{
    uint16_t rx = 0;
    cj_xfer(i ? CJ_CS2 : CJ_CS1, cmd, &rx);
    if (data) *data = rx & 0xFF;
    return (rx & 0x3900) == 0x2800;
}

/* Kennung lesen: CJ125 = 0x60..0x67 (Datenblatt 5.4.2), CJ120 = Bit 4 und 3 gesetzt.
 * Die beiden schliessen sich aus. Ohne gueltige Antwort bleibt id_ok 0. */
static void kennung(lam_bank_t *b, int i, int cj125)
{
    uint8_t v;
    if (b->id_ok || !cj(i, CMD_IDENT, &v)) return;
    b->id_ok = 1;
    if (cj125 ? (v & 0xF8) != 0x60 : (v & 0x18) != 0x18) b->fault |= LF_IDENT;
}

int16_t ntc_get(const ntc_t *c, uint16_t x);     /* fw.c */

/* Innenwiderstand der Nernstzelle aus dem Wandlerwert nach Datenblatt CJ125, 4.8: Ur = 5 V / 17 + 15,5 * 5 V * Ri / (10 kOhm + Ri).
 * Mit x = 4 * Wandlerwert - ofs (ofs = 4 * 1023 / 17 = 241): Ri = 10000 * x / (4 * 1023 * 15,5 - x) */
static unsigned ri_ohm(unsigned counts, unsigned ofs)
{
    int x = (int)(4 * counts) - (int)ofs;
    if (x <= 0) return 0;
    int den = 31713 - x / 2;
    return den > 0 ? clamp(5000 * x / den, 0, 9999) : 9999;
}

static void heat(lambda_t *l, outs_t *o, int i, unsigned veff, unsigned vbat, uint32_t now)
{
    unsigned duty = 0;
    if (veff && vbat > 6000) {                        /* Tastgrad = (Ueff/Ubatt)^2 */
        uint32_t q = veff * 1000u / vbat;
        duty = q >= 1000 ? 1000 : q * q / 1000;
    }
    l->b[i].veff = veff;
    if (l->out[i]) out_set(o, l->out[i], duty, now);
}

static void state(lam_bank_t *b, int s) { b->state = s; b->t = 0; }

void lam_init(lambda_t *l, const cfg_t *g, outs_t *o)
{
    uint8_t *p = (uint8_t *)l;
    for (unsigned i = 0; i < sizeof *l; i++) p[i] = 0;
    if (!g->lam_on) return;
    l->n = g->lam_on > 1 ? 2 : 1;
    if (g->lam_src == LQ_CJ120 || g->lam_src == LQ_CJ125) {
        WR(MPIO_DR, RD(MPIO_DR) | CJ_CS1 | CJ_CS2);   /* erst inaktiv, dann Ausgang */
        WR(MPIO_DDR, RD(MPIO_DDR) | CJ_CS1 | CJ_CS2);
    }
    for (int i = 0; i < l->n; i++) {
        int id = g->lam_heat_out[i];
        if (id > 0 && id < OUT_N && out_can_pwm(id) && !(o->used & (1u << id))) {
            out_setup(o, id, 200);
            l->out[i] = id;
        }
    }
}

/* alle 10 ms je Sonde */
static void bank(lambda_t *l, const cfg_t *g, outs_t *o, const engine_t *e, const sensors_t *s,
                 int i, unsigned lam_raw, unsigned ri_raw, int run, uint32_t now)
{
    lam_bank_t *b = &l->b[i];
    uint8_t v = 0;
    int ok, cj125 = g->lam_src == LQ_CJ125;

    /* Baustein: Start mit RD_IDENT, Offsetabgleich, dann Betrieb mit Ruecklesen und Diagnose */
    if (b->t_start < 25) {
        b->t_start++;
        if (b->t_start == 1) { b->id_ok = 0; cj(i, CMD_IDENT, 0); }
        else if (b->t_start == 2) kennung(b, i, cj125);
        else if (b->t_start == 3) cj(i, CMD_WR | INIT_OFS, 0);
        else if (b->t_start == 4 && cj125) cj(i, CMD_WR2 | INIT2_RUN, 0);
        else if (b->t_start == 20) {
            int d = (int)lam_raw - OFS_SOLL;
            if (d < -30 || d > 30) b->fault |= LF_OFS; else b->ofs = d;
            cj(i, CMD_WR | INIT_RUN, 0);
        }
        return;
    }
    kennung(b, i, cj125);
    unsigned init = b->fault & LF_IDENT ? INIT_AUS : INIT_RUN;
    ok = cj(i, CMD_DIAG, &v);
    b->diag = v;
    int diag_bad = ok && (v & 0x3F) != 0x3F;
    ok &= cj(i, CMD_INIT, &v);
    b->init_ok = ok && v == init;
    if (ok && v != init) cj(i, CMD_WR | init, 0);             /* Baustein hat zurueckgesetzt */
    if (cj125) {                                             /* nach einem Reset steht INIT1 wieder richtig, INIT2 nicht */
        int ok2 = cj(i, CMD_INIT2, &v);
        if (ok2 && v != INIT2_RUN) cj(i, CMD_WR2 | INIT2_RUN, 0);
        b->init_ok &= ok2 && v == INIT2_RUN;
    }
    b->t_bad = ok && b->init_ok && b->id_ok ? 0 : b->t_bad + 1;
    if (b->t_bad >= 10) b->fault |= LF_SPI;

    b->ri = ri_ohm(ri_raw, g->lam_ri_ofs);
    int hot = b->state == LH_CTRL && b->ri && b->ri <= g->lam_ri_ready;
    b->t_diag = diag_bad && hot ? b->t_diag + 1 : 0;          /* kalt ist die Diagnose ohne Aussage */
    if (b->t_diag >= 50) b->fault |= LF_DIAG;

    /* Heizung: nur bei laufendem Motor */
    int running = run && e->rpm >= g->crank_rpm && s->vbat_mv > 9000 && s->vbat_mv < 16500;
    if (!run) {                                             /* Zuendung aus: Fehler vergessen */
        if (b->fault & (LF_OFS | LF_IDENT)) b->t_start = 0;
        b->fault = 0; b->t_bad = b->t_diag = 0; state(b, LH_OFF);
    }
    if (!running && b->state != LH_FAULT) { state(b, LH_OFF); b->integ = 0; }
    if (b->fault && b->state != LH_FAULT) state(b, LH_FAULT);
    b->t += 10;
    unsigned veff = 0;
    switch (b->state) {
    case LH_OFF:
        if (running) state(b, LH_PRE);
        break;
    case LH_PRE:                                              /* Kondenswasser: nur 2 V */
        veff = 2000;
        if (b->t >= g->lam_pre_s * 1000u) state(b, LH_RAMP);
        break;
    case LH_RAMP:                                             /* 8,5 V, dann 0,4 V/s */
        veff = 8500 + b->t * 4 / 10;
        if (veff > 13000) veff = 13000;
        if (b->ri && b->ri <= g->lam_ri_target + g->lam_ri_target / 10) { state(b, LH_CTRL); b->integ = 0; }
        else if (b->t > 40000 || (b->t > 1000 && !b->ri)) {   /* auch: Messsignal kurz */ b->fault |= LF_HEAT; state(b, LH_FAULT); veff = 0; }
        break;
    case LH_CTRL: {                                           /* PI auf den Innenwiderstand */
        int err = (int)(b->ri ? b->ri : 9999) - g->lam_ri_target;     /* + = zu kalt */
        err = clamp(err, -100, 100);
        b->integ = clamp(b->integ + err * 200, -4000000, 4000000);
        veff = clamp(10000 + err * 20 + b->integ / 1000, 2000, 13000);
        if (b->ri < g->lam_ri_target / 2 && b->t > 2000) { b->fault |= LF_HEAT; state(b, LH_FAULT); veff = 0; }
        else if (b->ri > g->lam_ri_ready && b->t > 20000) { b->fault |= LF_HEAT; state(b, LH_FAULT); veff = 0; }
        else if (b->ri <= g->lam_ri_ready && b->t > 20000) b->t = 2000;     /* Zeituhr neu */
        break; }
    }
    heat(l, o, i, veff, s->vbat_mv, now);

    b->ready = b->state == LH_CTRL && b->ri && b->ri <= g->lam_ri_ready && !b->fault && b->init_ok;
    b->lambda = 0;
    if (b->ready) {
        int raw = ntc_get(&g->lam_curve, (int)lam_raw > b->ofs ? lam_raw - b->ofs : 0);
        b->lambda = raw * 1000 / 1024;
    }
}

/* andere Quellen als CJ120/CJ125, alle 10 ms: fertiger Breitbandregler (0..5 V oder CAN) oder Sprungsonde vor dem Kat */
static void fremd(lambda_t *l, const cfg_t *g, outs_t *o, const engine_t *e, const sensors_t *s, int i, unsigned raw, int run, uint32_t now)
{
    lam_bank_t *b = &l->b[i];
    int running = run && e->rpm >= g->crank_rpm;
    if (!run) { b->fault = 0; b->t_bad = 0; }
    if (!running) { state(b, LH_OFF); b->lambda = 0; b->ready = 0; heat(l, o, i, 0, s->vbat_mv, now); return; }
    if (b->t < 60000) b->t += 10;
    int pre = b->t < g->lam_pre_s * 1000u, lam, gut;
    b->state = pre ? LH_PRE : LH_CTRL;
    heat(l, o, i, pre ? 2000 : g->nk_heat_mv ? g->nk_heat_mv : 10000, s->vbat_mv, now);      /* nur mit eigenem Heizausgang */
    if (g->lam_src == LQ_CAN) { lam = raw; gut = lam >= 500; }
    else if (g->lam_src == LQ_ANALOG) { gut = raw >= 5 && raw <= 1020; lam = g->lam_v0 + ((int)g->lam_v5 - g->lam_v0) * (int)raw / 1023; }
    else {                                                    /* Sprungsonde: nur fett oder mager */
        int mv = raw * 5000u / 1023u;
        gut = mv < 1200; lam = mv > 450 ? 980 : 1020;
        if (mv > 600 || mv < 300) b->diag = 1;                /* hat die Ruhespannung verlassen */
        if (!b->diag) pre = 1;
    }
    b->t_bad = gut || pre ? 0 : b->t_bad + 1;
    if (b->t_bad >= 200) b->fault |= LF_DIAG;
    b->ready = !pre && gut && !b->fault;
    b->lambda = b->ready ? clamp(lam, 500, 2000) : 0;
}

/* Gemisch: nur I-Regler, alle 10 ms */
static void trim(lambda_t *l, const cfg_t *g, engine_t *e, const sensors_t *s, int i)
{
    lam_bank_t *b = &l->b[i];
    int limit = g->lam_limit_pct * 10;
    if (!g->lam_ctl || b->fault) { b->corr = 0; return; }
    int load = ec_load(g, s);
    int active = b->ready && s->clt_c >= g->lam_min_clt && !e->dfco && !e->ocut && !e->limit && !e->scut && !e->als_on && !e->ae_ms && e->rpm && !e->lam_halt;
    if (!active) return;                                  /* Korrektur bleibt gemerkt */
    int ls = lam_get(g, e->rpm, load);
    int soll = g->lam_src == LQ_SPRUNG ? 1000 : ls + e->lam_ofs[i] + e->lam_soll;
    if (g->lam_src == LQ_SPRUNG && (e->lam_soll < -20 || ls < 970)) return;    /* Volllast: gesteuert */
    int err = (int)b->lambda - soll;    /* + = zu mager -> anfetten */
    err = clamp(err, -100, 100);
    b->corr = clamp(b->corr + err * g->lam_ki, -limit * 1000, limit * 1000);
}

void lam_5ms(lambda_t *l, const cfg_t *g, outs_t *o, engine_t *e, const sensors_t *s,
             const uint16_t raw[4], int run, uint32_t now)
{
    if (!l->n) return;
    int i = l->div;                                       /* Sonden um 5 ms versetzt */
    l->div = !i;
    if (i >= l->n) return;
    if (g->lam_src == LQ_CJ120 || g->lam_src == LQ_CJ125) bank(l, g, o, e, s, i, raw[i], raw[2 + i], run, now);
    else fremd(l, g, o, e, s, i, raw[i], run, now);
    trim(l, g, e, s, i);
}
