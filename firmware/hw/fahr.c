/* Geschwindigkeitsregelung, momentengefuehrte Laststeuerung, Ueberwachung, Klappe lernen. Liegt im Flash (3. Teil).
 * Die Ueberwachung rechnet im selben Prozessor. Sie ersetzt das Sicherheitskonzept der Serie NICHT. Author: DanielF1978 */
#include "fw.h"

static int grenze(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }
static int groesser(int a, int b) { return a > b ? a : b; }
static int s_tq(const fw_t *f) { return f->s.tq_ok ? f->s.tq_val : -1; }

/* Pegel von Kupplung, Bremslicht und Testschalter. Ruhepegel egal: gewertet wird nur die Aenderung. */
static unsigned pins(void)
{
    return ((RD(MPIO_DR) & MPIO_CLUTCH) != 0) | (RD(SW_BLS_REG) >> 15) << 1 | (RD(SW_BTS_REG) >> 15) << 2;
}

/* Geschwindigkeitsregelung und Hoechstgeschwindigkeit, alle 10 ms */
void fahr_gra(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    if (f->s.vss_ok) x->v16 += ((int)f->s.vss * 160 - x->v16) / 16;            /* 1/160 km/h, 0,16 s */
    else x->v16 = 0;
    int v10 = x->v16 / 16, p = 0;
    unsigned sw = f->s.sw, neu = sw & ~x->sw_alt, pin = pins();
    x->sw_alt = sw;

    if (g->vmax && g->etc_on && f->s.vss_ok) {
        int err = g->vmax * 10 - v10;
        x->pmax = err > 80 ? 400 : grenze(x->pmax + err / 8, 0, 1000);         /* I-Anteil, davor Startwert */
        f->etc.pmax = grenze(x->pmax + err * 8, 0, 1000);                      /* 8 % Pedal je km/h */
    } else f->etc.pmax = 1000;

    fw_atem();
    int bereit = g->gra_on && g->etc_on && (sw & SWB_GRAH) && f->s.vss_ok && !f->etc.fault && !e->prot && !f->fault
              && e->rpm > g->crank_rpm + 300u && v10 >= g->gra_vmin * 10 - (x->gra ? 50 : 0) && v10 <= g->gra_vmax * 10 + 50;
    if (!(sw & SWB_GRAH)) x->gra_soll = 0;
    if (x->gra) {
        /* zu weit unter dem Soll (Berg, Gang) oder deutlich ueber Soll ohne Gas: nach 10 s aus */
        int ab = x->gra_soll * 10 - v10;
        x->gra_aus = ab > 200 ? x->gra_aus + 1 : 0;
        if (!bereit || pin != x->pins || (neu & SWB_GRAW) || x->gra_aus > 1000 || (e->lim & (LIM_TC | LIM_REV))) x->gra = 0;
    } else if (bereit && !f->etc.brake) {
        int soll = neu & (SWB_GRAP | SWB_GRAM) ? (v10 + 5) / 10 : neu & SWB_GRAW ? x->gra_soll : 0;
        if (soll >= g->gra_vmin && soll <= g->gra_vmax) {
            x->gra = 1; x->gra_soll = soll; x->pins = pin; x->gra_t = 0; x->gra_aus = 0;
            x->gra_i = (int32_t)f->etc.pedal * 1000; neu = 0;
        }
    }
    fw_atem();
    if (x->gra) {
        int d = sw & SWB_GRAP ? 1 : sw & SWB_GRAM ? -1 : 0;                    /* tippen 1 km/h, halten 2,5 km/h je s */
        if (neu & (SWB_GRAP | SWB_GRAM)) { x->gra_t = 0; x->gra_soll += d; }
        else if (d && ++x->gra_t >= 60) { x->gra_t = 20; x->gra_soll += d; }
        x->gra_soll = grenze(x->gra_soll, g->gra_vmin, g->gra_vmax);
        int err = grenze(x->gra_soll * 10 - v10, -100, 50), max = g->gra_max * 10;
        x->gra_i = grenze(x->gra_i + err * g->gra_ki, 0, max * 1000);          /* Promille Pedal je km/h und s */
        p = grenze(err * g->gra_kp / 10 + x->gra_i / 1000, 0, max);
    }
    f->etc.gra = p;
}

/* Fahrerwunsch als Moment, daraus Klappe: Vorsteuerkennfeld plus Regler auf das gerechnete Moment */
void fahr_moment(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    if (!g->mf_on || !g->etc_on || !g->tq_on || f->etc.fault || e->rpm < g->crank_rpm) { f->etc.mf = -1; x->mf_i = 0; x->mf_soll = 0; return; }
    int p = grenze(groesser(f->etc.pedal, f->etc.gra), 0, f->etc.pmax) / 10;
    int soll = kf_get(&g->mf_pedal, e->rpm, p);
    if (soll > g->mf_max) soll = g->mf_max;
    /* langsamer Weg des Getriebe- oder Schlupfeingriffs: eine verlangte Obergrenze gilt auch fuer die Luft */
    int luft = f->s.tq_air_ok && f->s.tq_air_val >= 0 ? f->s.tq_air_val : s_tq(f);
    if (g->tq_req == TQ_NM && luft >= 0 && g->tq_max_nm) { int m = luft * 100 / g->tq_max_nm; if (m < soll) soll = m; }
    x->mf_soll = soll;
    fw_atem();
    int dk = 0, err = soll - e->tq_pct;
    if (soll > 2) {
        int frei = !e->dfco && !e->limit && !e->scut && !e->ocut && !e->blip && !e->tq_ret;
        if (frei) x->mf_i = grenze(x->mf_i + err * g->mf_ki, -10000, 10000);   /* 0,01 Promille */
        dk = kf_get(&g->mf_dk, e->rpm, soll) * 10 + (frei ? err * g->mf_kp : 0) + x->mf_i / 100;
    } else x->mf_i -= x->mf_i / 32;
    f->etc.mf = grenze(dk, 0, g->etc_max_tps * 10);
}

/* Zweite Rechnung gegen den Fahrerwunsch: mehr Moment (oder ohne Momentenmodell mehr Klappe) als zulaessig -> E-Gas aus */
void fahr_wache(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    if (!g->mon_on || !g->etc_on || !f->io.on) { f->etc.wache = 0; x->mon_t = 0; return; }
    /* absichtlich nicht aus etc.gra oder etc.mf, sondern aus den Rohwerten des Pedals */
    int p1 = ((int)f->etc.raw[2] - g->pps1_adc0) * 100 / ((int)g->pps1_adc100 - g->pps1_adc0 ? (int)g->pps1_adc100 - g->pps1_adc0 : 1);
    int p = grenze(p1, 0, 100), ist, zul;
    if (x->gra && p < g->gra_max) p = g->gra_max;
    if (e->blip && g->tq_up_on) p = groesser(p, 40);
    /* Rev-Match: nur der verlangte Zuschlag und nur begrenzt lange, auch wenn dort etwas haengt */
    int rm = f->rm.frei && g->tq_max_nm ? f->rm.frei * 100 / g->tq_max_nm + 1 : 0;
    if (!rm) f->rm.frei_t = 0;
    else if (f->rm.frei_t < 255 && f->rm.frei_t <= g->rm_t_max + g->rm_t_nach) f->rm.frei_t++;
    else rm = 0;
    fw_atem();
    if (g->tq_on) {
        ist = e->tq_pct;
        zul = groesser(kf_get(&g->mf_pedal, e->rpm, p), p) + g->mon_tol + rm;
    } else {
        ist = f->etc.pos / 10;
        zul = groesser(curve_get(&g->etc_pedal, p), p) + g->etc_idle_pct + g->mon_tol;
    }
    int zuviel = ist > zul && e->rpm > 1200 && !f->etc.fault;
    if (!zuviel) x->mon_t = 0;
    else if (++x->mon_t >= (g->mon_ds > 25 ? 250 : g->mon_ds * 10)) { f->etc.wache = 1; x->mon_t = 0; }
}

/* Nach Zuendung ein, vor dem ersten Start: Klappe zu -> Nullpunkt messen; stromlos -> Feder muss sie anheben */
void fahr_klappe(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    etc_t *c = &f->etc;
    c->null[0] = g->dk_lern ? x->ad.null[0] : 0;
    c->null[1] = g->dk_lern ? x->ad.null[1] : 0;
    if (!g->dk_lern || !g->etc_on || !f->io.on || f->inhibit) { x->dk_t = 0; c->lern = 0; return; }
    if (f->e.rpm || c->fault) { c->lern = 0; if (x->dk_t && x->dk_t < 250) x->dk_t = 250; return; }   /* Start geht vor */
    if (x->dk_t >= 250) return;
    if (!x->dk_t && f->s.vbat_mv < 10000) return;
    x->dk_t++;
    if (x->dk_t < 60) c->lern = 1;                                             /* 0,6 s zudruecken */
    else if (x->dk_t == 60) {
        int a = (int)c->raw[0] - g->tps_adc0, b = (int)c->raw[1] - g->tps2_adc0;
        int gut = a > -40 && a < 40 && b > -40 && b < 40;
        if (gut) { x->ad.null[0] = a; x->ad.null[1] = b; }
        dt_set(f, DT_DK, !gut);
        c->lern = 2;                                                           /* stromlos */
    } else if (x->dk_t == 120) {
        if (c->pos < 25) dt_set(f, DT_DK, 1);                                  /* Notlaufstellung nicht erreicht */
        c->lern = 0; x->dk_t = 250;
    }
}
