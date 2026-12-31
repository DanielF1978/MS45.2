#include "etc.h"
#include "io.h"

void fw_atem(void);            /* fw.c: zwischendurch Zahnflanken abholen */

static void port(int on) { uint16_t d = RD(MPIO_DR); WR(MPIO_DR, on ? d | ETC_ENABLE : d & ~ETC_ENABLE); }
static int span_ok(uint16_t a, uint16_t b) { int d = (int)b - a; return d >= 200 || d <= -200; }
static int in_range(uint16_t r) { return r >= 10 && r <= 1013; }
static int iabs(int x) { return x < 0 ? -x : x; }
static int scale(int r, uint16_t a0, uint16_t a100) { return (r - a0) * 1000 / ((int)a100 - a0); }
static int clamp(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }

static void drive(etc_t *c, const cfg_t *g, int duty)
{
    int neg = (duty < 0) != (g->etc_dir_inv != 0);
    unsigned v = iabs(duty);
    WR(ETC_DIRSCR, 0x4000 | (neg ? 0x0800 : 0));
    WR(ETC_PWM + 2, c->per - (uint32_t)c->per * v / 1000);
    c->duty = duty;
}

static void off(etc_t *c, const cfg_t *g)
{
    port(0);
    drive(c, g, 0);
    c->active = 0; c->integ = 0; c->e_old = 0;
    c->t_track = c->t_open = c->t_sat = c->t_stop = 0;
}

void etc_init(etc_t *c, const cfg_t *g)
{
    uint8_t *p = (uint8_t *)c;
    for (unsigned i = 0; i < sizeof *c; i++) p[i] = 0;
    port(0);                                               /* erst gesperrt, dann Ausgang */
    WR(MPIO_DDR, RD(MPIO_DDR) | ETC_ENABLE);
    c->per = 20000000u / ETC_HZ;
    c->pmax = 1000; c->mf = -1;
    WR(ETC_PWM + 6, 0x08FF);
    WR(ETC_PWM + 0, c->per);
    WR(ETC_PWM + 2, c->per);
    WR(ETC_PWM + 6, 0x0CFF);
    drive(c, g, 0);
}

static int config_ok(const cfg_t *g)
{
    return span_ok(g->tps_adc0, g->tps_adc100) && span_ok(g->tps2_adc0, g->tps2_adc100) &&
           span_ok(g->pps1_adc0, g->pps1_adc100) && span_ok(g->pps2_adc0, g->pps2_adc100) &&
           g->ch_tps != g->ch_tps2 && g->ch_pps1 != g->ch_pps2;
}

/* true, sobald die Bedingung ms Millisekunden am Stueck gilt */
static int held(uint16_t *t, int cond, unsigned ms)
{
    if (!cond) { *t = 0; return 0; }
    if (*t < ms) (*t)++;
    return *t >= ms;
}

void etc_1ms(etc_t *c, const cfg_t *g, const uint16_t raw[4], uint16_t vbat_mv, int key, int run, unsigned idle)
{
    for (int i = 0; i < 4; i++) c->raw[i] = raw[i];
    if (!g->etc_on) return;                                /* Gaszug: Endstufe bleibt gesperrt */
    c->wunsch = 0;
    if (!key) c->fault = 0;                                /* Fehler gelten bis Zuendung aus */
    if (!config_ok(g)) { c->fault |= ETC_F_CFG; c->pedal = c->target = 0; off(c, g); return; }

    /* Pedal: beide Geber muessen passen, gewertet wird der kleinere */
    int p1 = scale(raw[2], g->pps1_adc0, g->pps1_adc100), p2 = scale(raw[3], g->pps2_adc0, g->pps2_adc100);
    int bad = !in_range(raw[2]) || !in_range(raw[3]) || iabs(p1 - p2) > 80;
    if (held(&c->t_pps, bad && key, 100)) c->fault |= ETC_F_PEDAL;
    int pedal = bad || (c->fault & ETC_F_PEDAL) ? 0 : clamp(p1 < p2 ? p1 : p2, 0, 1000);
    c->pedal = pedal;
    if (c->gra > pedal && !bad && !(c->fault & ETC_F_PEDAL)) pedal = c->gra;
    if (pedal > c->pmax) pedal = c->pmax;
    c->wunsch = pedal;
    if (c->wache && key) c->fault |= ETC_F_WACHE;
    c->brake = ((RD(BLS_SCR) & 0x8000) != 0) != (g->etc_brake_inv != 0);

    fw_atem();
    /* Klappe */
    int t1 = scale(raw[0] - c->null[0], g->tps_adc0, g->tps_adc100), t2 = scale(raw[1] - c->null[1], g->tps2_adc0, g->tps2_adc100);
    int tbad = !in_range(raw[0]) || !in_range(raw[1]) || iabs(t1 - t2) > 80;
    if (held(&c->t_tps, tbad && key, 40)) c->fault |= ETC_F_TPS;
    c->pos = clamp(t1, 0, 1000);

    if (!run || (c->fault & ETC_F_OFF) || tbad) { c->target = 0; off(c, g); return; }

    if (c->lern) {                                         /* Nullpunkt und Feder pruefen (Motor steht) */
        c->target = 0; c->integ = 0;
        if (c->lern == 2) { off(c, g); return; }
        drive(c, g, -(g->etc_hold_duty > 20 ? (int)g->etc_hold_duty * 10 : 200)); port(1); c->active = 1;
        return;
    }
    fw_atem();
    /* Sollwert: Fahrerwunsch (Bremse hat Vorrang) plus Leerlaufluft */
    int drv = 0;
    if (!(c->brake && pedal > 100)) {
        if (c->mf >= 0) drv = c->mf;
        else {
        int a = curve_get(&g->etc_pedal, pedal / 10), b = curve_get(&g->etc_pedal, pedal / 10 + 1);
        drv = a * 10 + (b - a) * (pedal % 10);
        }
    }
    int target = drv + (int)idle * g->etc_idle_pct / 100;
    if (target < c->blip) target = c->blip;
    c->target = clamp(target, 0, g->etc_max_tps * 10);

    if (++c->div >= 5) {                                   /* Regler alle 5 ms wie die Serie */
        c->div = 0;
        int err = (int)c->target - c->pos;
        int max = g->etc_max_duty * 10;
        int step = curve_get(&g->etc_i, err);
        fw_atem();
        int u = c->integ + step + curve_get(&g->etc_p, err) + curve_get(&g->etc_d, err - c->e_old);
        c->e_old = err;
        int vb = clamp(vbat_mv, 8000, 16000);
        u = u * 13500 / vb;
        if (!((u > max && step > 0) || (u < -max && step < 0))) c->integ = clamp(c->integ + step, -max, max);
        u = clamp(u, -max, max);
        if (c->t_stop >= 200) u = -(int)g->etc_hold_duty * 10;   /* am Anschlag nur noch halten */
        drive(c, g, u);
        c->active = 1;
        port(1);
    }
    int low = vbat_mv < 8000;                              /* Anlassen: nicht bewerten */
    held(&c->t_stop, c->target <= 10 && c->pos <= 20, 200);
    if (held(&c->t_track, !low && iabs((int)c->target - c->pos) > 100, 500)) c->fault |= ETC_F_TRACK;
    if (held(&c->t_open, !low && (int)c->pos > (int)c->target + 150, 300)) c->fault |= ETC_F_TRACK;
    if (held(&c->t_sat, !low && iabs(c->duty) >= 800, 1000)) c->fault |= ETC_F_TRACK;
    if (c->fault & ETC_F_OFF) { c->target = 0; off(c, g); }
}
