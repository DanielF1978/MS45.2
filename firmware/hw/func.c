#include "func.h"

void fw_atem(void);            /* fw.c: zwischendurch Zahnflanken abholen */

static int take(func_t *f, outs_t *o, uint32_t *used, int id, int pwm, unsigned freq, uint8_t bit)
{
    if (!id) return 0;
    if (id >= OUT_N || (*used & (1u << id)) || (pwm && !out_can_pwm(id))) { f->err |= bit; return 0; }
    *used |= 1u << id;
    out_setup(o, id, freq);
    return id;
}

void func_init(func_t *f, outs_t *o, const cfg_t *g)
{
    uint8_t *p = (uint8_t *)f;
    for (unsigned i = 0; i < sizeof *f; i++) p[i] = 0;
    uint32_t used = 1;
    unsigned mi = 0, mj = 0;
    int ncyl = g->ncyl >= 1 && g->ncyl <= MAXCYL ? g->ncyl : 0;
    if (!ncyl) f->err |= CE_ENGINE;
    for (int i = 0; i < ncyl; i++) {                   /* Motorausgaenge: jeder Kanal nur einmal */
        if (g->cyl_tdc[i] >= (g->zyl_paar ? REV_ANG : 2 * REV_ANG) || g->ch_inj[i] >= MAXCYL || g->ch_ign[i] >= MAXCYL ||
            (mi & (1u << (g->ch_inj[i] & 7))) || (mj & (1u << (g->ch_ign[i] & 7))))
            f->err |= CE_ENGINE;
        mi |= 1u << (g->ch_inj[i] & 7); mj |= 1u << (g->ch_ign[i] & 7);
    }
    if (mi & (1u << 4)) used |= 1u << OUT_X3_6;        /* Endstufe wird zum Einspritzen gebraucht */
    if (mi & (1u << 5)) used |= 1u << OUT_X3_7;
    f->pump  = take(f, o, &used, g->fp_out,    g->fp_pwm,    g->fp_freq_hz,    CE_PUMP);
    int cut_ok = g->boost_cut_kpa && g->boost_cut_kpa + 5 <= g->map_kpa1023;
    if (g->boost_out && !cut_ok) f->err |= CE_BOOST;   /* ohne messbare Ueberdruckabschaltung keine Regelung */
    else f->boost = take(f, o, &used, g->boost_out, 1, g->boost_freq_hz, CE_BOOST);
    f->idle  = take(f, o, &used, g->idle_out,  1,            g->idle_freq_hz,  CE_IDLE);
    f->idle2 = take(f, o, &used, g->idle_out2, 1,            g->idle_freq_hz,  CE_IDLE);
    f->fan   = take(f, o, &used, g->fan_out,   g->fan_mode,  g->fan_mode ? g->fan_freq_hz : 100, CE_FAN);
    f->shift = take(f, o, &used, g->shift_out, 0,            100,              CE_SHIFT);
    f->th    = take(f, o, &used, g->th_out,    0,            100,              CE_AUX);
    f->warn  = take(f, o, &used, g->warn_out,  0,            100,              CE_AUX);
    for (int i = 0; i < NAUX; i++) f->aux[i] = take(f, o, &used, g->aux[i].out, 0, 100, CE_AUX);
    for (int i = 0; i < NGPO; i++)
        f->gp[i] = take(f, o, &used, g->gpo[i].out, g->gpo[i].flags & GF_PWM ? 1 : 0,
                        g->gpo[i].flags & GF_PWM ? g->gpo[i].freq : 100, CE_AUX);
    if ((g->tacho_out >= OUT_N_TPU && g->tacho_out != OUT_X4_17) || (g->tacho_out && (!g->tacho_ppr || g->tacho_ppr > 6))) f->err |= CE_AUX;   /* nur TPU-Ausgaenge */
    else f->tacho = take(f, o, &used, g->tacho_out, 1, 100, CE_AUX);
    for (int i = 0; i < 2; i++) {
        vvt_t *v = &f->vvt[i];
        int ch = g->vvt_ch[i];
        if (!ch && !g->vvt_out[i]) continue;
        int bad = (ch != 10 && ch != 12) || (i && g->vvt_ch[0] == ch) || (g->vvt_dir[i] != 1 && g->vvt_dir[i] != -1)
               || (g->cam_on && ch == g->cam_ch && g->vvt_rising[i] != g->cam_rising)   /* TPU: eine Flankenrichtung */
               || (!g->vvt_learn && g->vvt_ref[i] >= REV_ANG) || !g->vvt_range[i] || g->vvt_range[i] > 800;
        if (bad) { f->err |= CE_VVT; continue; }
        v->on = 1;
        if (!g->vvt_learn) { v->ref = g->vvt_ref[i]; v->known = 1; }
        v->out = take(f, o, &used, g->vvt_out[i], 1, g->vvt_freq_hz, CE_VVT);
    }
    const uint8_t sf[11] = { g->tev_out, g->sl_pumpe, g->sl_ventil, g->ac_out, g->eb_out, g->kk_out, g->mil_out,
                             g->ll_step[0], g->ll_step[1], g->ll_step[2], g->ll_step[3] };
    for (int i = 0; i < 11; i++) f->sfo[i] = take(f, o, &used, sf[i], !i, i ? 100 : g->tev_hz, CE_AUX);
    if (!f->sfo[7] || !f->sfo[8] || !f->sfo[9] || !f->sfo[10]) f->sfo[7] = 0;       /* Schrittmotor nur vollstaendig */
}

static int32_t wrap(int32_t a)                        /* auf -1800..1799 */
{
    while (a >= REV_ANG / 2) a -= REV_ANG;
    while (a < -REV_ANG / 2) a += REV_ANG;
    return a;
}

/* Eine Flanke je 720 Grad. Der Winkel zaehlt nur mod 360, die Phase muss dafuer nicht bekannt sein. */
void func_cam_edge(func_t *f, const cfg_t *g, int i, int32_t angle)
{
    vvt_t *v = &f->vvt[i];
    if (!v->on) return;
    if (angle < 0) { v->n = 0; return; }
    int32_t m = angle % REV_ANG;
    v->age = 0;
    v->fault &= ~VF_SIGNAL;
    if (!v->known) {                                  /* Ruhelage lernen: 8 Flanken innerhalb 3 Grad */
        if (!f->vvt_learning) { v->n = 0; return; }
        if (!v->n) { v->base = m; v->sum = 0; v->lo = v->hi = 0; }
        int32_t d = wrap(m - v->base);
        if (d < v->lo) v->lo = d;
        if (d > v->hi) v->hi = d;
        if (v->hi - v->lo > 30) { v->n = 0; return; }
        v->sum += d;
        if (++v->n < 8) return;
        v->ref = (v->base + v->sum / 8 + REV_ANG) % REV_ANG;
        v->n = 0;
        int32_t off = wrap(v->ref - g->vvt_ref[i]);
        if (g->vvt_ref[i] < REV_ANG && (off > 100 || off < -100)) { v->fault |= VF_RANGE; return; }
        v->known = 1;
        return;
    }
    int32_t pos = g->vvt_dir[i] * wrap(m - v->ref);
    if (pos < -150 || pos > g->vvt_range[i] + 150) {
        if (g->vvt_mehr) return;                      /* einer der anderen Zaehne des Geberrads */
        if (v->bad < 8 && ++v->bad == 8) v->fault |= VF_RANGE;
        return;
    }
    v->bad = 0;
    v->still = v->ctl && pos - v->pos <= 10 && v->pos - pos <= 10;
    v->pos = pos;
    v->ctl = 1;
}

/* Verstellregelung, alle 10 ms: Haltetastgrad plus PI, auf die Batteriespannung bezogen.
 * Stromlos = Ruhelage. */
static void vvt(func_t *f, outs_t *o, const cfg_t *g, const engine_t *e, const sensors_t *s,
                int fault_clt, int run, uint32_t now)
{
    f->vvt_learning = run && e->sync == SYNC_FULL && e->rpm >= g->crank_rpm && e->run_ms > 2000;
    uint16_t load = ec_load(g, s);
    for (int i = 0; i < 2; i++) {
        vvt_t *v = &f->vvt[i];
        if (!v->on) continue;
        if (!run) {                                   /* Zuendung aus: neu lernen, Fehler loeschen */
            v->fault = 0; v->n = 0; v->bad = 0; v->ctl = 0; v->integ = 0; v->track = 0;
            if (g->vvt_learn) v->known = 0;
        }
        if (v->age < 60000) v->age += 10;
        if (v->age > 1000) {
            v->n = 0; v->ctl = 0;
            if (run && e->rpm >= g->vvt_rpm_min) v->fault |= VF_SIGNAL;
        }
        v->target = 0;
        unsigned duty = 0;
        if (run && v->out && v->known && v->ctl && !(v->fault & (VVT_LATCH | VF_SIGNAL)) && !fault_clt &&
            e->rpm >= g->vvt_rpm_min && s->clt_c >= g->vvt_clt_min) {
            int32_t t = map_get(i ? &g->vvt_map_ex : &g->vvt_map_in, e->rpm, load) * 10;
            v->target = t > g->vvt_range[i] ? g->vvt_range[i] : t;
        }
        if (v->target >= 20) {                        /* darunter: stromlos, Feder und Oeldruck halten die Ruhelage */
            int32_t err = v->target - v->pos;
            int32_t lo = g->vvt_min * 10, hi = g->vvt_max * 10;
            int32_t vb = s->vbat_mv < 8000 ? 8000 : s->vbat_mv;
            int32_t u = curve_get(&g->vvt_hold, s->clt_c) + err * g->vvt_kp / 10 + v->integ / 1000;
            u = u * 13500 / vb;
            /* I-Anteil nahe am Soll, oder wenn die Welle trotz Abweichung stehen bleibt (Haltetastgrad falsch) */
            if (((err < 80 && err > -80) || v->still) && !((u >= hi && err > 0) || (u <= lo && err < 0))) {
                v->integ += err * g->vvt_ki;
                if (v->integ > 300000) v->integ = 300000;
                if (v->integ < -300000) v->integ = -300000;
            }
            duty = u < lo ? lo : u > hi ? hi : u;
            v->track = err > 100 || err < -100 ? v->track + 10 : 0;
            if (v->track >= 5000) { v->fault |= VF_TRACK; duty = 0; }
        } else v->track = 0;
        v->duty = duty;
        if (v->out) out_set(o, v->out, duty, now);
        fw_atem();
    }
}

/* Ladedruck: Vorsteuerung ueber Drehzahl plus PI auf den Saugrohrdruck. 0 = Wastegatefeder.
 * Aufruf alle 10 ms. */
static unsigned boost(func_t *f, const cfg_t *g, const engine_t *e, const sensors_t *s, int fault)
{
    int32_t t = curve_get(&g->boost_target, e->rpm);
    if (t > 100) t = 100 + (t - 100) * e->boost_pct / 100;          /* nur der Ueberdruck */
    f->boost_target = t;
    if (fault || !e->rpm || s->tps_pct < g->boost_tps_min ||
        (g->boost_cut_kpa && s->map_kpa >= g->boost_cut_kpa)) { f->integ = 0; return 0; }
    int32_t err = (int32_t)f->boost_target - s->map_kpa;                       /* kPa */
    int32_t max = g->boost_duty_max * 10;
    int32_t u = curve_get(&g->boost_base, e->rpm) * e->boost_pct / 10 + err * g->boost_kp + f->integ / 1000;
    if (err < 30 && err > -30 && !((u >= max && err > 0) || (u <= 0 && err < 0))) {
        f->integ += err * g->boost_ki * 10;                                    /* ki in Promille je kPa und s */
        if (f->integ > 1000000) f->integ = 1000000;
        if (f->integ < -1000000) f->integ = -1000000;
    }
    return u < 0 ? 0 : u > max ? max : u;
}

/* Leerlauf: Vorsteuerung ueber die Temperatur, auf Wunsch PI auf die Solldrehzahl. Geregelt wird
 * nur bei geschlossenem Gas und bis 500/min ueber Soll (sonst zieht der Schub den I-Anteil leer).
 * Aufruf alle 10 ms. */
static unsigned idle(func_t *f, const cfg_t *g, const engine_t *e, const sensors_t *s)
{
    int32_t base = curve_get(&g->idle_duty, s->clt_c) * 10;
    base += f->luft_plus;
    base = base < 0 ? 0 : base > 1000 ? 1000 : base;
    f->ll_aktiv = 0;
    f->ll_soll = curve_get(&g->idle_target, s->clt_c) + f->n_plus;
    if (e->als_on) return g->als_air > 100 ? 1000 : g->als_air * 10;       /* Luft fuer Anti-Lag */
    if (!g->idle_mode) return base;
    if (e->rpm < g->crank_rpm) { f->idle_integ = 0; return base; }
    int32_t err = (int32_t)f->ll_soll - e->rpm;
    if ((g->etc_on ? s->pedal_pct : s->tps_pct) > g->idle_tps || err < -500 || e->blip) return base;          /* I-Anteil bleibt gemerkt */
    f->ll_aktiv = 1;
    int32_t lo = g->idle_min * 10, hi = g->idle_max * 10;
    int32_t u = base + err * g->idle_kp / 100 + f->idle_integ / 1000;
    if (err < 500 && !((u >= hi && err > 0) || (u <= lo && err < 0))) {
        f->idle_integ += err * g->idle_ki / 10;
        if (f->idle_integ > 500000) f->idle_integ = 500000;
        if (f->idle_integ < -500000) f->idle_integ = -500000;
    }
    return u < lo ? lo : u > hi ? hi : u;
}

/* Luefter mit Hysterese: Relais oder Tastgrad aus der Kennlinie */
static unsigned fan(func_t *f, const cfg_t *g, const sensors_t *s, int fault)
{
    if (fault || s->clt_c >= g->fan_on_c) f->fan_on = 1;
    else if (s->clt_c <= g->fan_off_c) f->fan_on = 0;
    if (!f->fan_on) return 0;
    if (!g->fan_mode) return 1000;
    int d = fault ? g->fan_fail : curve_get(&g->fan_duty, s->clt_c);
    return d < 0 ? 0 : d > 100 ? 1000 : d * 10;
}

/* E-Thermostat und freie Schaltausgaenge, alle 10 ms */
static void extras(func_t *f, outs_t *o, const cfg_t *g, const engine_t *e, const sensors_t *s,
                   int fault, int run, uint32_t now)
{
    if (f->th) {
        int d = 0;
        if (run && e->rpm) {
            if (fault) d = g->th_fail;
            else {
                d = (s->clt_c - curve_get(&g->th_target, ec_load(g, s))) * g->th_gain;
                d = d < 0 ? 0 : d > g->th_max ? g->th_max : d;
            }
        }
        if (++f->th_ms >= 100) f->th_ms = 0;
        f->th_duty = d;
        out_set(o, f->th, f->th_ms < d ? 1000 : 0, now);
    }
    fw_atem();
    int gas = g->etc_on ? s->pedal_pct : s->tps_pct;
    for (int i = 0; i < NAUX; i++) {
        if (!f->aux[i]) continue;
        const struct aux_s *a = &g->aux[i];
        int was = (f->aux_on >> i) & 1, h = was ? a->hyst : 0;
        int hi = e->rpm + h >= a->rpm_on, last = gas + (was ? 3 : 0) >= a->tps_min;
        int on = a->mode ? hi || (a->tps_min && last)
                         : hi && last && (!a->rpm_off || e->rpm < a->rpm_off + h) && !fault && s->clt_c >= a->clt_min;
        if (a->sw && (s->sw & SWB_AUX)) on = 1;
        on = on && run && e->rpm;
        f->aux_on = (f->aux_on & ~(1 << i)) | on << i;
        out_set(o, f->aux[i], (on ^ (a->inv & 1)) && run ? 1000 : 0, now);
    }
}

void func_1ms(func_t *f, outs_t *o, const cfg_t *g, const engine_t *e, const sensors_t *s,
              uint8_t fault_map, uint8_t fault_clt, int run, uint32_t now)
{
    if (++f->div < 10) { if (run) return; }
    f->div = 0;
    vvt(f, o, g, e, s, fault_clt, run, now);
    if (!run) f->integ = 0;
    if (f->boost) {
        f->boost_duty = run ? boost(f, g, e, s, fault_map) : 0;
        if (e->prot) { f->boost_duty = 0; f->integ = 0; }        /* Motorschutz: kein Ladedruck */
        out_set(o, f->boost, f->boost_duty, now);
        fw_atem();
    }
    if (!run) f->idle_integ = 0;
    if (!run) f->ll_aktiv = 0;
    if (f->idle || g->etc_on || f->sfo[7]) {
        f->idle_duty = run ? idle(f, g, e, s) : 0;
        if (f->idle) out_set(o, f->idle, f->idle_duty, now);
        if (f->idle2) out_set(o, f->idle2, f->idle_duty, now);
        fw_atem();
    }
    if (f->fan) {
        f->fan_duty = run ? fan(f, g, s, fault_clt) : f->nachlauf ? (g->fan_mode ? 400 : 1000) : 0;
        if (run && f->fan_duty < f->fan_min * 10) f->fan_duty = g->fan_mode ? f->fan_min * 10 : 1000;
        out_set(o, f->fan, f->fan_duty, now);
    }
    if (f->warn) out_set(o, f->warn, run && e->prot ? 1000 : 0, now);
    if (f->shift) out_set(o, f->shift, run && e->rpm >= g->shift_rpm ? 1000 : 0, now);
    fw_atem();
    extras(f, o, g, e, s, fault_clt, run, now);
    fw_atem();
}
