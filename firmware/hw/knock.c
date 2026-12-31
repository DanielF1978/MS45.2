#include "knock.h"

enum { K_IDLE, K_WAIT, K_OPEN, K_READ };
#define SETTLE (TICKS_PER_MS / 5)       /* 200 us nach dem Fenster: Ausgang eingeschwungen */

static void window(const cfg_t *g, int open, uint16_t t_end, uint32_t now)
{
    if (open) tpu_oc(TPU_A, KNK_CH, g->knk_win_inv ? OC_PULSE_LOW : OC_PULSE_HIGH, t_end);   /* Ende steht in der Hardware */
    else      tpu_oc(TPU_A, KNK_CH, g->knk_win_inv ? OC_FORCE_HIGH : OC_FORCE_LOW, (uint16_t)now);
}

/* Einstellungen fuer das naechste Fenster; nur senden, solange INT/HOLD auf Halten steht */
static void program(const cfg_t *g, const engine_t *e, int cyl)
{
    uint8_t tx[5] = { 0x40,                                   /* Vorteiler 4 MHz */
                      (uint8_t)(g->knk_freq & 0x3F),
                      (uint8_t)(0x80 | (curve_get(&g->knk_gain, e->rpm) & 0x3F)),
                      (uint8_t)(0xC0 | (curve_get(&g->knk_int, e->rpm) & 0x1F)),
                      (uint8_t)(0xE0 | (g->knk_sensor[cyl] & 1)) };
    knk_xfer(tx, 5);
}

/* Messfenster fuer die aktuelle Drehzahl */
static void fenster(knock_t *k, const engine_t *e)
{
    const cfg_t *g = e->cfg;
    int a = g->knk_start, l = g->knk_len;
    if (g->knk_win) {
        a = curve_get(&g->knk_win_a, e->rpm); l = curve_get(&g->knk_win_l, e->rpm);
        if (a + l > 900) l = 900 - a;
    }
    k->wa = a; k->wl = l;
}

void knk_init(knock_t *k, const engine_t *e)
{
    const cfg_t *g = e->cfg;
    uint8_t *p = (uint8_t *)k;
    for (unsigned i = 0; i < sizeof *k; i++) p[i] = 0;
    if (!g->knk_on) return;
    for (int c = 0; c < e->ncyl; c++) {
        int i = 0;
        while (i < k->npos && k->tdc[i] != g->cyl_tdc[c] % REV_ANG) i++;
        if (i == k->npos) { k->tdc[i] = g->cyl_tdc[c] % REV_ANG; k->cyl[i] = c; k->npos++; }
        k->lage[c] = i | (g->cyl_tdc[c] >= REV_ANG) << 7;
    }
    fenster(k, e);
    window(g, 0, 0, 0);
    tpu_channel(TPU_A, KNK_CH, FN_OC, 0, PRIO_LOW);
    window(g, 0, 0, 0);
}

/* gewertet wird nur unter Last und warm */
static int enabled(const cfg_t *g, const engine_t *e, const sensors_t *s)
{
    int load = ec_load(g, s);
    return e->rpm >= g->knk_min_rpm && s->clt_c >= g->knk_min_clt && load >= g->knk_min_load && !e->dfco && !e->limit && !e->scut && !e->als_on && !e->ocut;
}

/* Schwelle in % des Grundpegels fuer das laufende Fenster */
static unsigned schwelle(const knock_t *k, const engine_t *e, const sensors_t *s)
{
    const cfg_t *g = e->cfg;
    int t = g->knk_kf ? (int)kf_get(&g->knk_thr_kf, e->rpm, ec_load(g, s)) * 2 : curve_get(&g->knk_thr, e->rpm);
    int z = g->knk_zyl[k->zyl];
    if (!e->seq)                                    /* Fenster zaehlt fuer zwei Zylinder: der unempfindlichere entscheidet */
        for (int c = 0; c < e->ncyl; c++) if ((k->lage[c] & 7) == k->pos && g->knk_zyl[c] > z) z = g->knk_zyl[c];
    if (z) { t += t * z / 100; if (t < 105) t = 105; }
    return k->dyn ? t + g->knk_dyn_thr : t;
}

static void judge(knock_t *k, engine_t *e, const sensors_t *s, unsigned level)
{
    const cfg_t *g = e->cfg;
    int i = k->pos;
    uint16_t *base = &k->base[i][k->phase];
    k->last_level = level;
    /* Sensor oder Baustein tot: bei Drehzahl ueber lange Zeit praktisch kein Pegel */
    if (e->rpm >= g->knk_min_rpm) k->dead = level < 3 ? k->dead + 1 : 0;
    if (k->dead >= 100) k->fault = 1;
    if (*base < 3 * 16) { *base = level * 16 + 1; return; }     /* noch kein brauchbarer Grundpegel */
    k->thr = schwelle(k, e, s);
    unsigned v = level * 800u / *base;                          /* Pegel zu Grundpegel in 2 % */
    if (v > 255) v = 255;
    if (v > k->spitze[k->zyl]) k->spitze[k->zyl] = v;
    int knock = enabled(g, e, s) && level >= g->knk_min_level && !(k->dyn && g->knk_dyn_thr == 255) &&
                level * 100u * 16u > (uint32_t)*base * k->thr;
    /* Grundpegel folgt einem Klopfer hoechstens bis zum Doppelten: ein einzelner harter Klopfer soll ihn nicht mitnehmen */
    int soll = level * 16, zwei = *base * 2;
    if (soll > zwei && (knock || k->dyn)) soll = zwei;
    /* mit Nockengeber gehoert das Fenster zu einem Zylinder, ohne zum Paar */
    int p0 = e->seq ? k->phase : 0, p1 = e->seq ? k->phase : 1;
    if (g->knk_gp) {                                            /* wie Serie: zwei Klopfer in Folge halten ihn fest, danach war es doch Geraeusch */
        uint8_t *z = &k->folge[i][k->phase];
        if (!knock) *z = 0; else if (*z < 3) ++*z;
        if (!knock || *z >= 3) {
            int d = (int)level * 16 - *base, r = d * (k->dyn ? g->knk_gp_dyn : g->knk_gp_n) / 256;
            *base += r ? r : (d > 0) - (d < 0);
        }
    }
    if (knock) {
        k->knocks++;
        k->clean[i][k->phase] = 0;
        if (g->knk_nachf && !g->knk_gp) *base += (soll - (int)*base) * g->knk_nachf / 256 + 1;
        for (int p = p0; p <= p1; p++) {
            int r = k->retard[i][p] + g->knk_step;
            k->retard[i][p] = r > g->knk_max ? g->knk_max : r;
        }
    } else {
        if (!g->knk_gp) *base += (soll - (int)*base) / (k->dyn ? 4 : 16);          /* nach schnellem Lastwechsel rasch zum neuen Geraeusch */
        if (e->gst) return;                                    /* solange die vorbeugende Ruecknahme wirkt, sagt Ruhe nichts */
        if (++k->clean[i][e->seq ? k->phase : 0] >= g->knk_recover) {
            k->clean[i][e->seq ? k->phase : 0] = 0;
            for (int p = p0; p <= p1; p++) if (k->retard[i][p]) k->retard[i][p]--;
        }
    }
}

static void apply(const knock_t *k, engine_t *e)
{
    const cfg_t *g = e->cfg;
    for (int c = 0; c < e->ncyl; c++) {
        const int16_t *x = k->retard[k->lage[c] & 7];
        int r = e->seq ? x[k->lage[c] >> 7] : x[0] > x[1] ? x[0] : x[1];
        if (k->fault && r < g->knk_fail) r = g->knk_fail;
        e->retard[c] = r;
    }
}

void knk_run(knock_t *k, engine_t *e, const sensors_t *s, const adc_t *a, int adc_i, uint32_t now)
{
    const cfg_t *g = e->cfg;
    if (!k->npos) return;
    switch (k->state) {
    case K_IDLE:
        if (e->sync != SYNC_FULL || !e->per) return;
        {
            uint32_t ang = (e->idx * e->tang - g->tooth0_btdc + 2 * REV_ANG) % REV_ANG;
            for (int i = 0; i < k->npos; i++) {
                int d = (int)((k->tdc[i] + k->wa - ang + 3 * REV_ANG) % REV_ANG);
                uint32_t tgt = e->angle + d;                       /* Gesamtwinkel des Fensterbeginns */
                if (d > (e->missing + 2) * (int)e->tang || tgt - k->done[i] < 1800) continue;
                uint32_t t = e->t_last + d * e->per / e->tang;
                if ((int32_t)(t - now) < -(int32_t)(e->per / 2)) continue;
                k->done[i] = tgt;
                k->pos = i;
                /* Phase = Umdrehung, in der der OT dieses Fensters liegt */
                k->phase = e->seq ? ((e->rev * REV_ANG + ang + d - k->wa + 2 * REV_ANG) / REV_ANG) & 1
                                  : (tgt / REV_ANG) & 1;
                k->t_on = t; k->t_off = t + k->wl * e->per / e->tang;
                int cyl = k->cyl[i];
                if (e->seq)
                    for (int c = 0; c < e->ncyl; c++)
                        if (g->cyl_tdc[c] == k->tdc[i] + k->phase * REV_ANG) cyl = c;
                k->zyl = cyl;
                program(g, e, cyl);
                k->state = K_WAIT;
                break;
            }
        }
        break;
    case K_WAIT:
        if ((int32_t)(now - k->t_on) < 0) return;
        if ((int32_t)(k->t_off - now) <= 0 || k->t_off - now > 0x6000) { k->state = K_IDLE; return; }
        window(g, 1, (uint16_t)k->t_off, now);
        k->state = K_OPEN;
        break;
    case K_OPEN:
        if ((int32_t)(now - k->t_off - SETTLE) < 0) return;
        {
            unsigned level = adc_read(a, adc_i) >> 2;              /* 8 Bit wie Serie */
            judge(k, e, s, level);
            apply(k, e);
        }
        k->state = K_IDLE;
        break;
    }
}

/* Eine neue Synchronisation braucht mehr als eine Umdrehung, 4 ms genuegen also */
void knk_4ms(knock_t *k, engine_t *e, const sensors_t *s, uint32_t now)
{
    const cfg_t *g = e->cfg;
    if (!k->npos) return;
    fenster(k, e);
    /* schneller Gas- oder Lastwechsel: Abstand zum gleitenden Mittel */
    int l = ec_load(g, s), d = l - k->lp_last / 8, w = 0;
    k->lp_last += l - k->lp_last / 8;
    if (g->knk_dyn_last && (d >= g->knk_dyn_last || d <= -g->knk_dyn_last)) w = 1;
    d = s->tps_pct - k->lp_tps / 8;
    k->lp_tps += s->tps_pct - k->lp_tps / 8;
    if (g->knk_dyn_tps && (d >= g->knk_dyn_tps || d <= -g->knk_dyn_tps)) w = 1;
    if (w && g->knk_dyn_ms10) { if (!k->dyn) k->dyn_z++; k->dyn = g->knk_dyn_ms10 * 5 / 2; }
    else if (k->dyn) k->dyn--;
    if (e->sync != SYNC_FULL) {                 /* Zuordnung der Umdrehungen geht verloren */
        if (k->state == K_OPEN) window(e->cfg, 0, 0, now);
        k->state = K_IDLE;
        for (int i = 0; i < k->npos; i++) { k->done[i] = e->angle - REV_ANG; k->base[i][0] = k->base[i][1] = 0; }
    }
    apply(k, e);
}
