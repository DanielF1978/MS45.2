#include "engine.h"


static int32_t lerp(int32_t x, int32_t x0, int32_t x1, int32_t y0, int32_t y1)
{ return x1 == x0 ? y0 : y0 + (y1 - y0) * (x - x0) / (x1 - x0); }

int16_t curve_get(const curve_t *c, int16_t x)
{
    if (x <= c->x[0]) return c->y[0];
    for (int i = 1; i < NC; i++)
        if (x <= c->x[i]) return lerp(x, c->x[i-1], c->x[i], c->y[i-1], c->y[i]);
    return c->y[NC-1];
}

static int axis(const uint16_t *a, uint16_t *x, int n)
{
    if (*x <= a[0]) { *x = a[0]; return 0; }
    if (*x >= a[n-1]) { *x = a[n-1]; return n-2; }
    int i = 0; while (*x > a[i+1]) i++;
    return i;
}

/* Kennfeld: nx Drehzahlen, ny Lasten, dahinter die Zellen v[load][rpm]. Ergebnis in 1/16. flip = 0x80 macht aus
 * int8-Zellen (Zuendkennfelder) Werte mit Versatz 128; lerp ist gegen einen Versatz unempfindlich. */
static int32_t map16(const uint16_t *m, int nx, int ny, uint16_t rpm, uint16_t load, unsigned flip)
{
    const uint16_t *ya = m + nx;
    int r = axis(m, &rpm, nx), l = axis(ya, &load, ny);
    const uint8_t *v = (const uint8_t *)(ya + ny) + l * nx + r;
#define Z16(i) ((int32_t)(v[i] ^ flip) * 16)
    int32_t a = lerp(rpm, m[r], m[r+1], Z16(0), Z16(1));
    int32_t b = lerp(rpm, m[r], m[r+1], Z16(nx), Z16(nx + 1));
#undef Z16
    return lerp(load, ya[l], ya[l+1], a, b);
}
uint32_t map_get16(const map_t *m, uint16_t rpm, uint16_t load) { return map16(m->rpm, NT, NT, rpm, load, 0); }
uint16_t map_get(const map_t *m, uint16_t rpm, uint16_t load) { return (map16(m->rpm, NT, NT, rpm, load, 0) + 8) / 16; }
__attribute__((noinline)) int zw_get(const zmap_t *m, uint16_t rpm, uint16_t load) { return (map16(m->rpm, ZN, ZL, rpm, load, 0x80) * 5 + 8) / 16 - 640; }

/* Grundzuendwinkel, 0,1 Grad. Mit ron_on liegt er zwischen adv (wenig Oktan) und adv2 (viel Oktan). */
IN_FLASH static int zw_misch(const engine_t *e, uint16_t rpm, uint16_t load)
{
    int a = zw_get(&e->cfg->adv, rpm, load);
    return e->ron ? a + (zw_get(&e->cfg->adv2, rpm, load) - a) * e->ron / 200 : a;
}
int zw_basis(const engine_t *e, uint16_t rpm, uint16_t load)
{
    if (e->cfg->ron_on) return zw_misch(e, rpm, load);
    return zw_get(e->map2 ? &e->cfg->adv2 : &e->cfg->adv, rpm, load);
}

/* kleines Kennfeld, Ergebnis in 1/16 */
IM_RAM static int32_t kf16(const kf_t *m, unsigned rpm, unsigned load)
{
    int r = 0, l = 0;
    if (rpm < m->rpm[0]) rpm = m->rpm[0];
    if (rpm > m->rpm[7]) rpm = m->rpm[7];
    if (load < m->load[0]) load = m->load[0];
    if (load > m->load[7]) load = m->load[7];
    while (r < 6 && rpm > m->rpm[r+1]) r++;
    while (l < 6 && load > m->load[l+1]) l++;
    int32_t a = lerp(rpm, m->rpm[r], m->rpm[r+1], m->v[l][r]*16,   m->v[l][r+1]*16);
    int32_t b = lerp(rpm, m->rpm[r], m->rpm[r+1], m->v[l+1][r]*16, m->v[l+1][r+1]*16);
    return lerp(load, m->load[l], m->load[l+1], a, b);
}
IN_FLASH unsigned kf_get(const kf_t *m, unsigned rpm, unsigned load) { return (kf16(m, rpm, load) + 8) / 16; }
int lam_get(const cfg_t *g, uint16_t rpm, uint16_t load) { return (kf16(&g->lam_map, rpm, load) * 5 + 8) / 16; }

IN_FLASH int16_t k4_get(const k4_t *c, int16_t x)
{
    if (x <= c->x[0]) return c->y[0];
    for (int i = 1; i < 4; i++)
        if (x <= c->x[i]) return lerp(x, c->x[i-1], c->x[i], c->y[i-1], c->y[i]);
    return c->y[3];
}

/* Segmente fuer die Aussetzererkennung: je Zylinder ein Zahn, bei allen gleich weit hinter dem OT und nicht in der Luecke */
IN_FLASH static void segmente(engine_t *e)
{
    const cfg_t *g = e->cfg;
    e->segz = 0xFF;
    if (!e->tang || e->ncyl < 2) return;
    for (unsigned z = 0; z < 60 && z < e->present; z++) {
        uint32_t m[4] = { 0, 0, 0, 0 };
        int ok = 1;
        for (int c = 0; c < e->ncyl; c++) {
            unsigned a = (g->cyl_tdc[c] + g->tooth0_btdc) % REV_ANG;
            unsigned i = (a / e->tang + z) % (e->present + e->missing);
            if (a % e->tang != (unsigned)g->tooth0_btdc % e->tang || i >= e->present) { ok = 0; break; }
            m[i >> 5] |= 1u << (i & 31);
        }
        if (!ok) continue;
        for (int i = 0; i < 4; i++) e->segmask[i] = m[i];
        e->segz = z;
        return;
    }
}

static void close_injectors(engine_t *e, uint32_t now)
{
    for (int c = 0; c < e->ncyl; c++) {
        chan_t *k = &e->inj[c];
        if (k->state == CH_ARMED) k->state = CH_IDLE;
        if (k->state == CH_ON && (int32_t)(k->t_off - now) > 0) k->t_off = now;
    }
}

IN_FLASH static void unsync(engine_t *e, uint32_t now)
{
    if (e->sync == SYNC_FULL) e->sync_losses++;
    e->sync = SYNC_NONE; e->rev_ticks = 0; e->t_gap = 0; e->cam_ok = 0; e->seq = 0; e->early = 0;
    for (int c = 0; c < MAXCYL; c++) e->iseq[c] = 0;
    /* Noch nicht begonnene Pulse verwerfen. Laufende Ladungen NICHT abbrechen:
     * Abschalten ist der Funke. Sie enden an ihrem geplanten Zeitpunkt. */
    for (int c = 0; c < e->ncyl; c++) {
        if (e->ign[c].state == CH_ARMED) e->ign[c].state = CH_IDLE;
    }
    close_injectors(e, now);
}

IN_FLASH void ec_init(engine_t *e, const cfg_t *cfg)
{
    uint8_t *p = (uint8_t *)e;
    for (unsigned i = 0; i < sizeof *e; i++) p[i] = 0;
    e->cfg = cfg;
    e->angle = 100000;
    if (cfg->ncyl >= 1 && cfg->ncyl <= MAXCYL) {
        e->ncyl = cfg->ncyl;
        for (int c = 0; c < e->ncyl; c++) if (cfg->cyl_tdc[c] >= (cfg->zyl_paar ? REV_ANG : 2 * REV_ANG)) e->ncyl = 0;
        e->zyl = e->ncyl << (cfg->zyl_paar & 1);
        /* sequentiell nur, wenn die OT-Lagen ueber 720 Grad angegeben sind (nicht bei
         * Doppelbelegung eines Ausgangs wie V8 auf 4 Ausgaengen) */
        e->seq_ok = e->zyl == 1;
        for (int c = 0; c < e->ncyl; c++) if (cfg->cyl_tdc[c] >= REV_ANG) e->seq_ok = 1;
    }
    e->win_early = e->win_late = cfg->cam_win;
    for (int i = 0; i < 2; i++)                        /* Phasengeber wird selbst verstellt */
        if (cfg->vvt_out[i] && cfg->vvt_ch[i] == cfg->cam_ch && cfg->vvt_range[i] <= 800) {
            if (cfg->vvt_dir[i] < 0) e->win_early = cfg->cam_win + cfg->vvt_range[i];
            else e->win_late = cfg->cam_win + cfg->vvt_range[i];
        }
    unsigned n = cfg->teeth, m = cfg->missing;
    if (n >= 12 && n <= 120 && 3600 % n == 0 && m >= 1 && m <= 3 && 2 * m < n) {
        e->tang = 3600 / n; e->present = n - m; e->missing = m;
        e->slow_per = 60u * TICKS_PER_MS * 1000u / 600u / n;
    }
    e->lfsr = 0xACE1;
    e->sf_fuel = 1000;
    segmente(e);
}

static void retire(chan_t *c, uint32_t now)
{
    if (c->state == CH_ARMED && (int32_t)(now - c->t_on) >= 0) c->state = CH_ON;
    if (c->state == CH_ON && (int32_t)(now - c->t_off) >= 0) c->state = CH_IDLE;
}

/* Ein Begrenzer: Kraftstoff hart an der Grenze (mit Hysterese), Funken ab grenze - fenster anteilig.
 * wert/grenze sind Drehzahl oder Geschwindigkeit. */
IN_FLASH static void limit_one(engine_t *e, int bit, int cut, int32_t wert, int32_t grenze, int32_t fenster, int32_t hyst)
{
    if (wert >= grenze) e->hard |= bit;
    else if (wert + hyst < grenze) e->hard &= ~bit;
    int32_t a = 0;
    if (e->hard & bit) a = 256;
    else if (fenster && wert > grenze - fenster) a = (wert - (grenze - fenster)) * 256 / fenster;
    if ((e->hard & bit) && (cut & CUT_FUEL)) e->limit = 1;
    if (a && (cut & CUT_SPARK)) { if (a > e->scut) e->scut = a; }
    else if (!((e->hard & bit) && (cut & CUT_FUEL))) return;
    e->lim |= bit;
}

/* Wirksame Drehzahlgrenze (Zweitkennfeld, Grenze je Gang, Notlauf, Schutz); *voll ohne Notlauf und Schutz */
IN_FLASH static uint16_t grenze_jetzt(const engine_t *e, int etc_fault, int hfm_fail, uint16_t *voll)
{
    const cfg_t *g = e->cfg;
    uint16_t v = e->map2 && g->map2_rev ? g->map2_rev : g->rev_limit;
    if (e->rev_kap && v > e->rev_kap) v = e->rev_kap;
    uint16_t lim = g->etc_on && etc_fault ? g->etc_limp_rpm : v;
    if (g->load_mode == LM_HFM && hfm_fail && lim > g->hfm_limp_rpm) lim = g->hfm_limp_rpm;
    if (e->prot_rpm && lim > e->prot_rpm) lim = e->prot_rpm;
    *voll = v;
    return lim;
}

IN_FLASH unsigned drehzahlgrenze(const engine_t *e, int etc_fault, int hfm_fail)
{
    uint16_t voll;
    return grenze_jetzt(e, etc_fault, hfm_fail, &voll);
}

IN_FLASH static void limiters(engine_t *e, const sensors_t *s, uint8_t gas)
{
    const cfg_t *g = e->cfg;
    int up = s->sw & ~e->sw_old;               /* gerade betaetigt */
    e->sw_old = s->sw;
    e->limit = 0; e->scut = 0; e->fcut = 0; e->lim = 0;

    uint16_t voll, lim = grenze_jetzt(e, s->etc_fault, s->hfm_fail, &voll);
    /* im Notlauf immer beides und hart */
    int notlauf = lim != voll;
    if (e->prot_cut) { e->limit = 1; e->lim |= LIM_PROT; }
    if (e->sperre) { e->limit = 1; e->lim |= LIM_PROT; e->scut = 256; }
    limit_one(e, LIM_REV, notlauf ? CUT_FUEL | CUT_SPARK : g->rev_cut, e->rpm, lim, notlauf ? 0 : g->rev_window, g->rev_hyst);

    /* Launch Control */
    if ((up & SWB_LC) && e->rpm < g->lc_arm_rpm) { e->lc_on = 1; e->lc_ms = 0; }
    if (!(s->sw & SWB_LC)) e->lc_on = 0;
    if (e->lc_on && gas >= g->lc_tps_min && !(s->vss_ok && s->vss > g->lc_vss_max)) {
        if (e->rpm + g->lc_window + 500 >= g->lc_rpm && e->lc_ms < 0xFFFF) e->lc_ms++;   /* Zeit am Begrenzer */
        if (g->lc_max_ms && e->lc_ms > g->lc_max_ms) e->lc_on = 0;
        else limit_one(e, LIM_LC, g->lc_cut, e->rpm, g->lc_rpm, g->lc_window, 50);
    } else e->hard &= ~LIM_LC;

    /* Flatshift */
    if ((up & SWB_FS) && !e->lc_on && gas >= g->fs_tps_min && e->rpm >= g->fs_rpm_min) {
        e->fs_on = 1; e->fs_ms = 0;
        e->fs_lim = e->rpm > g->fs_drop ? e->rpm - g->fs_drop : 0;
        e->hard &= ~LIM_FS;
    }
    if (e->fs_on && (!(s->sw & SWB_FS) || gas < g->fs_tps_min || (g->fs_max_ms && ++e->fs_ms > g->fs_max_ms))) e->fs_on = 0;
    if (e->fs_on) limit_one(e, LIM_FS, g->fs_cut, e->rpm, e->fs_lim, g->fs_window, 50);
    else e->hard &= ~LIM_FS;

    /* Hoechstgeschwindigkeit: mit E-Gas regelt schon das Pedal ab, hier nur die harte Grenze */
    if (g->vmax && s->vss_ok) limit_one(e, LIM_V, CUT_FUEL, s->vss, g->vmax + (g->etc_on ? 5 : 0), 0, 2);
    else e->hard &= ~LIM_V;

    /* Pit Limiter */
    if (s->sw & SWB_PIT) {
        limit_one(e, LIM_PIT, g->pit_cut, e->rpm, g->pit_rpm, g->pit_window, 50);
        if (g->pit_vss && s->vss_ok) {
            uint8_t rpm_hard = e->hard;
            e->hard &= ~LIM_PIT;
            limit_one(e, LIM_PIT, g->pit_cut, s->vss, g->pit_vss, 3, 1);
            e->hard |= rpm_hard & LIM_PIT;
        }
    } else e->hard &= ~LIM_PIT;
}

static uint32_t isqrt(uint32_t x)
{
    uint32_t r = 0, b = 1u << 30;
    while (b > x) b >>= 2;
    for (; b; b >>= 2) { if (x >= r + b) { x -= r + b; r = (r >> 1) + b; } else r >>= 1; }
    return r;
}

/* Einspritzzeit je Zylinder und Arbeitsspiel bei 100 % Fuellung (100 kPa, 20 Grad), stoechiometrisch.
 * Aus Hubraum, Stoechiometrie, Dichte und Duesendurchfluss; Druck: Durchfluss ~ Wurzel(Differenz). */
IN_FLASH static uint32_t req_fuel(const cfg_t *g, const sensors_t *s)
{
    if (!g->inj_flow || !g->stoich || !g->fuel_dens) return g->req_fuel_us;
    uint32_t air = g->load_mode == LM_HFM ? g->air_ref_mg
                 : (uint32_t)g->disp_ccm * 1189u / (1000u * (g->ncyl ? g->ncyl << (g->zyl_paar & 1) : 4));   /* mg */
    if (air > 40000) air = 40000;
    uint32_t ug = air * 100000u / g->stoich;
    uint32_t t = ug * 60000u / ((uint32_t)g->inj_flow * g->fuel_dens);
    if (g->sys_kpa && g->inj_ref_kpa) {
        int dp = g->sys_kpa - (g->sys_fix ? (int)s->map_kpa - 100 : 0);
        if (dp < 50) dp = 50;
        t = t * isqrt((uint32_t)g->inj_ref_kpa * 10000u / dp) / 100;
    }
    return t > 60000 ? 60000 : t;
}

/* Momentenmodell: indiziertes Moment aus der Luftmasse je Arbeitsspiel,
 * Nm = mg * Zylinder * eta * 2,94 J/mg / (4 pi); eta = tq_eta / 500 -> Teiler 2137.
 * Ergebnis: tqi bei optimaler Zuendung (Nm), Verlust (Nm), optimaler Winkel (0,1 Grad). */
typedef struct { int32_t tqi, loss, mbt; } tqm_t;
IN_FLASH static void tq_model(engine_t *e, const sensors_t *s, uint16_t load, tqm_t *m)
{
    const cfg_t *g = e->cfg;
    uint32_t air = s->maf_mg;                       /* HFM: gemessen */
    if (g->load_mode != LM_HFM) {
        air = (uint32_t)g->air_ref_mg * map_get(&g->ve, e->rpm, load) / 100;
        if (g->load_mode == LM_MAP) air = air * s->map_kpa / 100;
        air = air * 293 / (273 + s->iat_c);
        if (g->baro_on && g->load_mode == LM_ALPHAN && e->baro) air = air * e->baro / 101;
    }
    if (air > 3000) air = 3000;
    uint16_t rl = g->air_ref_mg ? air * 100 / g->air_ref_mg : 0;
    int32_t tqi = air * e->zyl * map_get(&g->tq_eta, e->rpm, rl) / 2137;
    ec_pause(e);
    int lam = lam_get(g, e->rpm, load);
    tqi = tqi * curve_get(&g->tq_lam, lam > 500 ? lam : 1000) / 100;
    m->tqi = tqi;
    ec_pause(e);
    int32_t loss = map_get(&g->tq_loss, e->rpm, rl) / 2 + curve_get(&g->tq_loss_t, e->oil_ok ? e->oil_c : s->clt_c);
    m->loss = loss < 0 ? 0 : loss;
    ec_pause(e);
    m->mbt = (int32_t)map_get(&g->tq_mbt, e->rpm, rl) * 5 / 2 - 160;
}

/* indiziertes Moment bei Zuendwinkel adv */
IN_FLASH static int32_t tq_at(const engine_t *e, const tqm_t *m, int32_t adv)
{
    int32_t back = m->mbt - adv;
    return m->tqi * curve_get(&e->cfg->tq_eff, back > 0 ? back : 0) / 100;
}

/* Moment ohne Eingriff in % von tq_max_nm; beim Modell dazu Abstand zum Optimum und Verlustanteil */
IN_FLASH static int tq_vor(engine_t *e, const sensors_t *s, uint16_t load, int32_t adv, int cranking, tqm_t *tm)
{
    const cfg_t *g = e->cfg;
    if (g->tq_on == 1) return map_get(&g->tq_map, e->rpm, load);
    if (cranking) return 0;
    tq_model(e, s, load, tm);
    int32_t i = tq_at(e, tm, adv), c = i - tm->loss, d = (tm->mbt - adv + 5) / 10;
    e->tq_d0_10 = d < 0 ? 0 : d > 60 ? 60 : d;
    e->tq_lf = i > 0 ? (tm->loss >= i ? 100 : tm->loss * 100 / i) : 100;
    return g->tq_max_nm && c > 0 ? c * 100 / g->tq_max_nm : 0;
}

/* Moment nach allen Eingriffen: 1 Kennfeld x Zuendwirkungsgrad, 2 Luftmassenmodell minus Verluste */
IN_FLASH static void tq_nach(engine_t *e, const sensors_t *s, uint16_t load, int cranking, int tq_base, const tqm_t *tm)
{
    const cfg_t *g = e->cfg;
    int cut = e->dfco || e->limit || e->ocut, fired = 256 - (e->scut > 256 ? 256 : e->scut);
    int32_t nm = 0, ind = 0, ohne = 0;           /* ohne: vor Ruecknahme und Ausblendung durch das Getriebe */
    if (g->tq_on == 2 && !cranking && e->rpm) {
        ohne = (cut ? 0 : tq_at(e, tm, e->adv + e->tq_ret)) - tm->loss;
        ind = cut ? 0 : tq_at(e, tm, e->adv) * fired / 256;
        nm = ind - tm->loss;
    } else if (g->tq_on == 1 && !cranking && e->rpm && !cut) {
        int back = zw_basis(e, e->rpm, load) + curve_get(&g->adv_clt, s->clt_c) - e->adv;
        nm = (int32_t)g->tq_max_nm * (tq_base * curve_get(&g->tq_eff, back > 0 ? back : 0) / 100) / 100;
        nm = nm * fired / 256;
        back -= e->tq_ret;
        ohne = (int32_t)g->tq_max_nm * (tq_base * curve_get(&g->tq_eff, back > 0 ? back : 0) / 100) / 100;
    }
    if (!e->blip) e->tqo_nm = ohne > 5000 ? 5000 : ohne;       /* Zwischengas ist kein Fahrerwunsch: Wert von vorher */
    nm = nm < 0 ? 0 : nm > 5000 ? 5000 : nm;
    int pct = g->tq_max_nm ? nm * 100 / g->tq_max_nm : 0;
    e->tq_pct = pct > 255 ? 255 : pct;
    e->tq_nm = nm;
    e->tqi_nm = ind;
    e->tql_nm = tm->loss;
}

/* Momentenreduzierung: erst Zuendung zurueck (ueber tq_eff), den Rest auf Wunsch ueber Funken.
 * Rueckgabe: Ruecknahme 0,1 Grad. base = Moment in % ohne Eingriff. */
IN_FLASH static int torque_req(engine_t *e, const sensors_t *s, int base, int cranking, uint16_t load, int32_t adv)
{
    const cfg_t *g = e->cfg;
    int want = 100;
    if (s->tq_ok && s->tq_val >= 0) {
        if (g->tq_req == TQ_PCT) want = s->tq_val > 100 ? 0 : 100 - s->tq_val;
        else if (g->tq_req == TQ_NM) {
            int nm = g->tq_max_nm * base / 100;
            if (s->tq_val < nm) want = s->tq_val * 100 / nm;
        }
    }
    if (want >= 100) { e->tq_ms = 0; return 0; }
    if (cranking || e->rpm < g->tq_rpm_min) return 0;
    if (e->tq_ms > g->tq_max_ms) return 0;              /* haengende Anforderung: ignorieren */
    e->tq_ms++;
    /* Modell: Ruecknahme relativ zum jetzigen Abstand vom Optimum, Wunsch auf das indizierte Moment umgerechnet */
    int d0 = g->tq_on == 2 ? e->tq_d0_10 * 10 : 0, e0 = g->tq_on == 2 ? curve_get(&g->tq_eff, d0) : 100;
    if (g->tq_on == 2) want += (100 - want) * e->tq_lf / 100;
    if (e0 < 1) e0 = 1;
    int ret = 0, eff = curve_get(&g->tq_eff, d0) * 100 / e0;
    int max = g->tq_ret_max;
    if (g->tq_adv_on) {                                  /* Kennfeld: spaeter als dieser Winkel geht nichts */
        int frei = adv - ((int)kf_get(&g->tq_adv_kf, e->rpm, load) * 5 / 2 - 160);
        if (frei < max) max = frei < 0 ? 0 : frei;
    }
    while (eff > want && ret < max) {
        ret += 10; if (ret > max) ret = max;
        eff = curve_get(&g->tq_eff, d0 + ret) * 100 / e0;
    }
    if (eff > want && g->tq_cut) {
        unsigned a = (eff - want) * 256 / eff;
        /* Einspritzausblendung nur sequentiell: sonst bekaeme ein Arbeitsgang die halbe Menge */
        if (a > e->scut) { e->scut = a; e->fcut = g->tq_cut == 2 && e->seq; }
    }
    e->lim |= LIM_TQ;
    return ret;
}

/* Zwischengas: Klappenwert in % oder 0. Hart begrenzt in Zeit, Drehzahl, Moment und Oeffnung. rm_dk: mit Momenten- und
 * Saugrohrmodell gerechnete Klappe (revmatch.c); ohne Modell gilt fuer Nm die Kurve, eine Zieldrehzahl geht dann nicht. */
IN_FLASH static unsigned tq_up(engine_t *e, const sensors_t *s, int cranking)
{
    const cfg_t *g = e->cfg;
    int req = s->tq_up_ok ? s->tq_up_val : -1;
    if (e->blip_wait) e->blip_wait--;
    if (req <= 0 || !g->tq_max_nm) {
        if (e->blip_ms) e->blip_wait = g->tq_up_pause_ms;
        e->blip_ms = 0; e->blip_lock = 0;
        return 0;
    }
    int ok = g->etc_on && !s->etc_fault && !cranking && !e->limit && !e->ocut && !e->prot
          && e->rpm >= g->tq_up_rpm_min && e->rpm <= g->tq_up_rpm_max;
    if (!e->blip_ms && ok && !e->blip_lock && !e->blip_wait
        && s->pedal_pct <= g->tq_up_pedal && (g->tq_up_on == 2 ? e->rm_dk && req > e->rpm + g->rm_band : req > (int)e->tq_nm + 10)) e->blip_ms = 1;
    if (!e->blip_ms) return 0;
    if (!ok || e->blip_ms > g->tq_up_max_ms) {          /* Ende; neu erst, wenn die Anforderung weg war */
        e->blip_ms = 0; e->blip_lock = 1; e->blip_wait = g->tq_up_pause_ms;
        return 0;
    }
    e->blip_ms++;
    if (e->rm_dk || g->tq_up_on == 2) return e->rm_dk;
    if (g->tq_up_nm && req > g->tq_up_nm) req = g->tq_up_nm;
    int lim = curve_get(&g->tq_up_lim, e->rpm);
    if (lim < 250 && req > lim) req = lim < 0 ? 0 : lim;
    int pct = req * 100 / g->tq_max_nm, t = curve_get(&g->tq_up_tps, pct > 100 ? 100 : pct);
    return t < 0 ? 0 : t > 100 ? 100 : t;
}

/* Gang aus Drehzahl je km/h; 100 ms stabil */
IN_FLASH static void gear(engine_t *e, const sensors_t *s)
{
    const cfg_t *g = e->cfg;
    int x = 0;
    if (s->gear_can) x = s->gear_can > GAENGE ? 0 : s->gear_can;
    else if (s->vss_ok && s->vss >= 5 && e->rpm) {
        uint32_t r = e->rpm * 10u / s->vss, best = 0xFFFF;
        for (int i = 0; i < GAENGE; i++) {
            uint32_t w = gang_rpm(g, i);
            if (!w) continue;
            uint32_t d = (r > w ? r - w : w - r) * 100u / w;
            if (d <= g->gear_tol && d < best) { best = d; x = i + 1; }
        }
    }
    if (x != e->gear_new) { e->gear_new = x; e->gear_ms = 0; }
    else if (e->gear_ms < 100) e->gear_ms++;
    else e->gear = x;
}

/* Menge folgt dem Sensor sofort; der Gewinn (Zuendung, Ladedruck) faellt sofort und steigt nur mit
 * 5 %/s. Ohne Sensorwert: zuletzt gemessener Anteil, vor der ersten Messung ff_sub, kein Gewinn. */
IN_FLASH static void flex(engine_t *e, const sensors_t *s)
{
    const cfg_t *g = e->cfg;
    if (g->ff_src == FF_OFF) { e->eth = e->eth_bonus = 0; e->eth_ramp = 0; e->eth_seen = 0; return; }
    if (s->eth_ok) { e->eth = s->eth > 100 ? 100 : s->eth; e->eth_seen = 1; }
    else if (!e->eth_seen) e->eth = g->ff_sub;
    if (++e->eth_tick >= 10) { e->eth_tick = 0; if (e->eth_ramp < e->eth * 100) e->eth_ramp += 5; }
    if (e->eth_ramp > e->eth * 100) e->eth_ramp = e->eth * 100;
    e->eth_bonus = s->eth_ok ? e->eth_ramp / 100 : 0;
}

/* Anti-Lag: nur bei betaetigtem Schalter, geschlossenem Gas und im Fenster; zeitlich begrenzt */
IN_FLASH static void antilag(engine_t *e, const sensors_t *s, uint8_t gas)
{
    const cfg_t *g = e->cfg;
    int on = (s->sw & SWB_ALS) && gas <= g->als_tps && e->rpm >= g->als_rpm_min && e->rpm <= g->als_rpm_max
          && s->clt_c >= g->als_clt_min && s->clt_c <= g->als_clt_max
          && (!g->als_egt_max || (s->egt_ok && s->egt < g->als_egt_max))
          && !(g->etc_on && s->etc_fault) && !s->hfm_fail && !e->limit && !e->ocut;
    if (e->als_wait) { e->als_wait--; on = 0; }
    if (on) {
        if (++e->als_ms >= g->als_max_ms) { e->als_wait = g->als_pause_ms; e->als_ms = 0; }
    } else if (e->als_ms) e->als_ms--;
    e->als_on = on;
    if (on) { uint16_t a = g->als_cut * 256 / 100; if (a > e->scut) e->scut = a; }
}

/* Schlupf der Antriebsachse gegen die freilaufende; Rueckgabe: Zuendruecknahme 0,1 Grad */
IN_FLASH static int traction(engine_t *e, const sensors_t *s)
{
    const cfg_t *g = e->cfg;
    e->tc_slip = 0;
    if (!s->whl_ok) return 0;
    int front = (s->whl[0] + s->whl[1]) / 2, rear = (s->whl[2] + s->whl[3]) / 2;
    int drive = g->tc_front ? front : rear, ref = g->tc_front ? rear : front;
    int min = g->tc_vss_min ? g->tc_vss_min : 1;
    if (ref < min && drive < min) return 0;
    int slip = (drive - ref) * 100 / (ref > min ? ref : min);
    e->tc_slip = slip > 999 ? 999 : slip < -999 ? -999 : slip;
    int over = slip - g->tc_slip;
    if (!g->tc_on || (s->sw & SWB_TC) || over <= 0) return 0;
    int cut = over * g->tc_cut;
    if (cut > g->tc_cut_max) cut = g->tc_cut_max;
    if (cut * 256 / 100 > e->scut) e->scut = cut * 256 / 100;
    int ret = over * g->tc_ret;
    e->lim |= LIM_TC;
    return ret > g->tc_ret_max ? g->tc_ret_max : ret;
}

/* Ueberdruck in Prozent aus Gang, Kennfeldumschaltung und Ethanol */
IN_FLASH static uint8_t boost_pct(const engine_t *e)
{
    const cfg_t *g = e->cfg;
    int p = gang_boost(g, e->gear);
    if (e->map2) p = p * g->map2_boost / 100;
    p = p * (100 + ((int)g->ff_boost - 100) * e->eth_bonus / 100) / 100;
    return p > 150 ? 150 : p < 0 ? 0 : p;
}

/* Menge mit Ethanolfaktor und Zuschlag */
IN_FLASH static uint32_t flex_fuel(const engine_t *e, uint32_t f, const curve_t *extra, int16_t clt)
{
    const cfg_t *g = e->cfg;
    if (g->ff_src == FF_OFF) return f;
    f = f * curve_get(&g->ff_fac, e->eth) / 100;
    return f * (100 + curve_get(extra, clt) * e->eth / 100) / 100;
}

/* Wandfilm (X-Tau). f = Sollmenge je Arbeitsspiel in us, Rueckgabe: einzuspritzende Menge.
 * Je Arbeitsspiel: Film += X * eingespritzt - verdampft; verdampft = Film * Dauer / tau. */
IN_FLASH static uint32_t wallfilm(engine_t *e, const sensors_t *s, uint32_t f)
{
    const cfg_t *g = e->cfg;
    int x = curve_get(&g->wf_x, s->clt_c), tau = curve_get(&g->wf_tau, s->clt_c) * 10;
    x = x < 0 ? 0 : x > 70 ? 70 : x;
    uint32_t cyc = e->rpm ? 120000u / e->rpm : 0;                  /* ms */
    uint32_t k = tau > (int)cyc ? (cyc << 16) / tau : 1u << 16;    /* Anteil je Arbeitsspiel, Q16 */
    if (!k) k = 1;
    if (!e->wf_valid) {                                            /* eingeschwungen beginnen */
        uint32_t an = f * x / 100u;
        e->wf_film = ((an > 0xFFFF ? 0xFFFF : an) << 16) / k;
        e->wf_valid = 1; e->wf_ang = e->angle;
    }
    uint32_t evap = (uint32_t)(((uint64_t)e->wf_film * k) >> 16);
    uint32_t inj = f > evap ? (f - evap) * 100u / (100u - x) : 0;
    if (inj > 3 * f) inj = 3 * f;
    e->wf_pct = f ? (int32_t)(inj - f) * 100 / (int32_t)f : 0;
    if (e->angle - e->wf_ang >= 2 * REV_ANG) {
        e->wf_ang += 2 * REV_ANG;
        if (e->angle - e->wf_ang >= 2 * REV_ANG) e->wf_ang = e->angle;
        e->wf_film = e->wf_film - evap + inj * x / 100u;
    }
    return inj;
}

/* Laeuft bei jedem Zahn fuer alle Zylinder und kostet bei hoher Drehzahl am meisten: alles, was in der
 * Schleife gleich bleibt, steht deshalb in lokalen Variablen. */
static void schedule(engine_t *e, uint32_t now, int32_t ang, int step)
{
    const cfg_t *g = e->cfg;
    const uint32_t per = e->per, tang = e->tang, angle = e->angle;
    const uint32_t dmin = g->dwell_min_us * TICKS_PER_MS / 1000, dmax = g->dwell_max_us * TICKS_PER_MS / 1000;
    const int32_t dang = e->dwell_us * TICKS_PER_MS / 1000 * tang / per;          /* Ladezeit als Winkel */

    /* sequentiell: alle Winkel ueber 720 Grad, sonst je Umdrehung */
    const int seq = e->seq, pw = e->pw_us, ncyl = e->ncyl;
    const int32_t span = seq ? 2 * REV_ANG : REV_ANG;
    const int32_t half = 4 * REV_ANG - ang, full = half - e->rev * REV_ANG;       /* minus Kurbellage, immer positiv */
    const int32_t zuend = (seq ? full : half) - e->adv, ein = half + g->inj_angle, ein_seq = full + g->inj_seq_angle;
    const uint16_t *tdc = g->cyl_tdc;
    chan_t *k = e->ign, *j = e->inj;
    unsigned offen = 0;
    const int mzn = g->mz_n && e->rpm < g->mz_rpm ? g->mz_n : 0;

    for (int c = 0; c < ncyl; c++, k++, j++) {
        int32_t lage = tdc[c];
        retire(k, now);
        if (k->state == CH_IDLE) {
            if (e->mz[c]) {                          /* Mehrfachzuendung: naechster Funke direkt hinterher */
                e->mz[c]--;
                uint32_t on = k->t_off + 750;        /* 0,3 ms Brenndauer */
                if ((int32_t)(now - on) > 0) on = now;
                k->target++;
                k->t_on = on; k->t_off = on + e->dwell_us * TICKS_PER_MS / 2000;
                if (k->t_off - on < dmin) k->t_off = on + dmin;
                k->state = CH_ARMED;
                offen >>= 1; offen |= 0x20;
                goto duese;
            }
            int32_t d = (lage + zuend + e->retard[c] - e->zw[c]) % span;          /* bis zum Funken */
            uint32_t tgt = angle + d;
            int due = d < dang + step && tgt - k->target > 1800;
            if (due && e->scut && !e->fcut) {         /* Zuendschnitt: vor Ladebeginn entscheiden */
                e->lfsr = (e->lfsr >> 1) ^ (-(e->lfsr & 1) & 0xB400);
                if ((e->lfsr & 255) < e->scut) { k->target = tgt; e->cuts++; due = 0; }
            }
            if (due) {
                int32_t ds = d - dang;               /* bis Ladebeginn */
                k->target = tgt;
                uint32_t lead = ds > 0 ? ds * per / tang : 0;
                /* Grobes Rad (> 10 Grad je Zahn) beim Anlassen: die Kurbel beschleunigt vor OT,
                 * die Vorhersage kaeme zu spaet und die Ladung waere zu kurz. Frueher beginnen. */
                if (tang > 100 && per > e->slow_per) lead = lead * 2 / 3;
                uint32_t on = now + lead, off = now + d * per / tang;
                if (off - on < dmin) off = on + dmin;
                e->mz[c] = mzn;
                k->t_on = on; k->t_off = off;
                k->state = ds > 0 ? CH_ARMED : CH_ON;
            }
        } else {                                     /* Zeitpunkte mit neuem Zahn nachfuehren */
            int32_t rest = (int32_t)(k->target - angle);
            if (rest >= 0 && rest < 1800) {
                uint32_t off = now + rest * per / tang, on = k->t_on;
                if (k->state == CH_ARMED) k->t_on = on = (rest > dang) ? now + (rest - dang) * per / tang : now;
                if (off - on < dmin || (int32_t)(off - on) < 0) off = on + dmin;
                if (off - on > dmax) off = on + dmax;
                k->t_off = off;
            }
        }

        /* Duese: ohne Phase je Umdrehung die halbe Menge, mit Phase einmal die ganze.
         * Jede Duese wechselt die Betriebsart erst direkt nach ihrem eigenen Puls, sonst fiele
         * beim Umschalten ein Arbeitsgang ohne Kraftstoff an */
        offen >>= 1;                                 /* von oben einschieben, am Ende zurechtruecken */
        if (k->state != CH_IDLE) offen |= 0x20;
    duese:
        retire(j, now);
        if (j->state != CH_IDLE) offen |= 0x800;
        if (!pw || (e->zaus >> c & 1)) continue;
        int is = e->iseq[c];
        int32_t di = is ? (lage + ein_seq) % (2 * REV_ANG) : (lage + ein) % REV_ANG;
        if (di >= step) continue;
        uint32_t tgt = angle + di;
        if (tgt - j->target > 1800) {
            if (is && e->fcut && e->scut) {          /* Momenteneingriff: diese Einspritzung auslassen */
                e->fsum += e->scut;
                if (e->fsum >= 256) { e->fsum -= 256; e->cuts++; j->target = tgt; continue; }
            }
            int32_t open_us = (int32_t)pw - e->dead_us;                 /* nur die Menge korrigieren */
            if (is && open_us > 0) open_us *= 2;
            uint32_t us = (is && open_us > 0 ? e->dead_us + open_us : pw)
                        + (open_us > 0 ? open_us * e->trim[c] / 1000 : 0);
            uint32_t at = now + di * per / tang, len = us * TICKS_PER_MS / 1000;
            j->target = tgt;
            /* nach einem Wechsel darf der naechste Puls schon 60 Grad spaeter kommen */
            if (is != seq) { e->iseq[c] = seq; j->target = tgt - 1200; }
            if (j->state != CH_IDLE) {
                /* Duese noch offen (Tastgrad nahe oder ueber 100 %): Oeffnungszeit anhaengen,
                 * ein neuer Puls wuerde den laufenden ueberschreiben. Totzeit faellt nur
                 * einmal an; hoechstens eine Umdrehung im Voraus. */
                j->t_off += len - e->dead_us * TICKS_PER_MS / 1000;
                uint32_t max = per * (e->present + e->missing) * (is ? 2 : 1);
                if (j->t_off - now > max) j->t_off = now + max;
            } else {
                j->t_on = at; j->t_off = at + len;
                j->state = CH_ARMED;
                offen |= 0x800;
            }
        }
    }
    int rest = MAXCYL - ncyl;
    e->offen = (offen & 0x3F) >> rest | (offen >> MAXCYL >> rest) << MAXCYL;
}

void ec_tooth(engine_t *e, uint32_t now)
{
    if (!e->tang) return;
    uint32_t dt = now - e->t_last;
    if (e->edges == 0) { e->t_last = now; e->edges = 1; return; }
    if (e->edges == 1) { e->t_last = now; e->per = dt; e->edges = 2; return; }
    /* Stoerimpulse: innerhalb von 10 Grad kann ein laufender Motor nicht 25 % schneller werden,
     * beim Anlassen (unter ca. 600/min) sind 50 % zugelassen. t_last bleibt stehen, der echte
     * Zahn zaehlt also trotzdem. */
    uint32_t min = e->per > e->slow_per ? e->per / 2 : e->per * 3 / 4;
    if (dt < min) {
        e->noise++;
        if (e->early) {
            /* Der zuletzt angenommene Zahn kam auffaellig frueh und direkt danach folgt noch eine
             * Flanke: der erste war die Stoerung, diese hier ist der echte Zahn. Nur die Zeit
             * nachziehen, Zahnnummer und Winkel bleiben. */
            e->per = now - e->t_prev; e->t_last = now; e->early = 0;
            if (e->sync == SYNC_FULL) schedule(e, now, e->last_ang, e->idx == e->present - 1 ? (int)(e->missing + 1) * e->tang : e->tang);
            return;
        }
        /* Viele Verwuerfe in einer Umdrehung heisst: die gelernte Zahnzeit ist falsch
         * (z. B. doppelt so lang). Dann neu lernen, sonst bleibt jeder zweite Zahn verworfen. */
        if (++e->rej > 3) { unsync(e, now); e->per = dt; e->t_last = now; e->rej = 0; }
        return;
    }
    e->t_prev = e->t_last; e->t_last = now;
    e->early = dt * 8 < e->per * 7;              /* mehr als 1/8 frueher als erwartet */
    /* Luecke: missing+1 Teilungen. Ab der halben Luecke gilt sie als erkannt. */
    unsigned m = e->missing;
    int bad = dt >= e->per * (m + 2);
    int gap = !bad && dt * 2 > e->per * (m + 2);
    int n = gap ? (int)m + 1 : 1;
    if (!bad && !gap && dt * 2 > e->per * 3) {
        /* nur bei Raedern mit 2 oder 3 fehlenden Zaehnen moeglich: einzelne Flanke verloren */
        unsync(e, now);
        if (++e->rej > 3) { e->per = dt; e->rej = 0; }
        return;
    }
    e->angle += n * e->tang;
    e->per = dt / n;
    if (bad) { unsync(e, now); e->per = dt; return; }
    /* Zwei "Luecken" hintereinander gibt es nicht: die Zahnzeit ist zu kurz gelernt */
    if (gap && e->wasgap) { unsync(e, now); e->per = dt; e->wasgap = 0; return; }
    e->wasgap = gap;

    if (e->sync == SYNC_NONE) {
        if (++e->idx >= e->present) { e->idx = 0; e->rej = 0; }   /* je Umdrehung neu zaehlen */
        if (gap) { e->sync = SYNC_HALF; e->idx = 0; }
        return;
    }
    e->idx++;
    if (gap) {
        if (e->idx != e->present) { unsync(e, now); e->sync = SYNC_HALF; e->idx = 0; return; }
        e->idx = 0; e->rej = 0; e->sync = SYNC_FULL;
        if (e->t_gap) e->rev_ticks = now - e->t_gap;
        e->t_gap = now;
    } else if (e->idx >= e->present) { unsync(e, now); return; }
    if (e->sync != SYNC_FULL) return;

    int32_t ang = (e->idx * e->tang - e->cfg->tooth0_btdc + REV_ANG) % REV_ANG;  /* 0 = OT Zyl 1 */
    if (ang < e->last_ang) {                    /* neue Umdrehung */
        e->rev ^= 1;
        if (e->cam_age < 255 && ++e->cam_age > 4) e->cam_ok = 0;   /* Nockensignal fehlt */
    }
    e->last_ang = ang;
    if (e->segmask[e->idx >> 5] >> (e->idx & 31) & 1) {
        e->seg_dt = now - e->seg_t; e->seg_t = now; e->seg_ang = e->rev * REV_ANG + ang; e->seg_n++;
    }
    e->seq = e->cfg->cam_on && e->seq_ok && e->cam_ok >= 2;
    schedule(e, now, ang, e->idx == e->present - 1 ? (int)(e->missing + 1) * e->tang : e->tang);
}

int32_t ec_angle(const engine_t *e, uint32_t t)
{
    if (e->sync != SYNC_FULL || !e->per) return -1;
    int32_t delta = (int32_t)(t - e->t_last) * (int32_t)e->tang / (int32_t)e->per;
    return (e->rev * REV_ANG + e->last_ang + delta + 4 * REV_ANG) % (2 * REV_ANG);
}

IN_FLASH void ec_cam(engine_t *e, uint32_t t)
{
    const cfg_t *g = e->cfg;
    int32_t full = ec_angle(e, t);
    if (full < 0) return;
    int32_t diff = (full - g->cam_angle + 5 * REV_ANG) % (2 * REV_ANG) - REV_ANG;    /* -3600..3599 */
    int32_t lo = -(int32_t)e->win_early, hi = e->win_late;
    int32_t opp = diff >= 0 ? diff - REV_ANG : diff + REV_ANG;                       /* um 360 Grad versetzt */
    e->cam_edge = full % REV_ANG;
    e->cam_count++;
    if (diff >= lo && diff <= hi) {
        if (e->cam_ok < 2) e->cam_ok++;
    } else if (opp >= lo && opp <= hi) {
        e->rev ^= 1; e->cam_ok = 1; e->seq = 0;            /* Phase war falsch: neu bestaetigen */
    } else return;                                          /* andere Flanke des Geberrads */
    e->cam_age = 0;
}

/* Haltepunkt: die eigene Firmware holt hier Zahnflanken ab. Nur an Stellen aufrufen, an denen
 * die Werte fuer ec_tooth zusammenpassen (alter oder neuer Stand, nicht halb). */
__attribute__((weak)) void ec_pause(engine_t *e) { (void)e; }

/* Menge aus einer Lastquelle, 100 % Fuellung = f */
static uint32_t menge(const engine_t *e, const sensors_t *s, uint32_t f, int mode, const map_t *ve, uint16_t load)
{
    const cfg_t *g = e->cfg;
    if (mode == LM_HFM) {                      /* Masse gemessen: weder Druck noch Ansauglufttemperatur */
        f = f * s->maf_mg / g->air_ref_mg;
        return f * map_get(&g->hfm_corr, e->rpm, load) / 100;
    }
    f = f * map_get(ve, e->rpm, load) / 100;
    if (mode == LM_MAP) f = f * s->map_kpa / 100;
    f = f * 293 / (273 + s->iat_c);
    if (g->baro_on && mode == LM_ALPHAN && e->baro) f = f * e->baro / 101;
    return f;
}

/* Anteil der zweiten Lastquelle: Kennlinie ueber der Drehzahl, bei defekter erster Quelle ganz */
IN_FLASH static int anteil2(const cfg_t *g, const sensors_t *s, uint16_t rpm)
{
    if (g->last2 == L2_MAP && s->map_fail) return 0;
    if ((g->load_mode == LM_HFM && s->hfm_fail) || (g->load_mode == LM_MAP && s->map_fail)) return 100;
    int m = k4_get(&g->last2_mix, rpm);
    return m < 0 ? 0 : m > 100 ? 100 : m;
}

#if defined(FEAT_KSP) && FEAT_KSP && defined(__powerpc__)
__attribute__((section(".ftext")))               /* ohne Seriensoftware: 2,6 KB RAM frei fuer Kalibrierung und Flashtreiber */
#endif
KLEIN void ec_1ms(engine_t *e, const sensors_t *s, uint32_t now)
{
    const cfg_t *g = e->cfg;
    if (e->edges && now - e->t_last > 500 * TICKS_PER_MS) {     /* Stillstand */
        unsync(e, now); e->edges = 0; e->run_ms = 0;
    }
    /* Drehzahl fuer Kennfelder und Begrenzer: ueber eine Umdrehung, beim Anlaufen je Zahn */
    e->rpm = e->edges != 2 ? 0 : e->rev_ticks ? (60u * TICKS_PER_MS * 1000u) / e->rev_ticks
                                             : (60u * TICKS_PER_MS * 1000u / (e->present + e->missing)) / e->per;
    for (int c = 0; c < e->ncyl; c++) { retire(&e->ign[c], now); retire(&e->inj[c], now); }

    uint8_t gas = g->etc_on ? s->pedal_pct : s->tps_pct;      /* Fahrerwunsch */
    e->map2 = (s->sw & SWB_MAP) != 0;
    gear(e, s);
    flex(e, s);
    ec_pause(e);
    limiters(e, s, gas);
    int tc = traction(e, s);
    antilag(e, s, gas);
    ec_pause(e);
    e->boost_pct = boost_pct(e);
    if (g->boost_cut_kpa && s->map_kpa >= g->boost_cut_kpa) e->ocut = 1;
    else if (!g->boost_cut_kpa || s->map_kpa + 10 < g->boost_cut_kpa) e->ocut = 0;
    int cranking = e->rpm < g->crank_rpm;
    e->run_ms = cranking ? 0 : e->run_ms + 1;
    e->fuel_pump = e->rpm > 0;

    e->dwell_us = curve_get(&g->dwell_vbat, s->vbat_mv / 100) * 10;
    uint16_t load = ec_load(g, s);
    ec_pause(e);

    int32_t adv = cranking ? g->crank_adv
                           : zw_basis(e, e->rpm, load) + curve_get(&g->adv_clt, s->clt_c)
                             + (e->eth_bonus ? curve_get(&g->ff_adv, load) * e->eth_bonus / 100 : 0);
    if (g->fix_on && !cranking) adv = g->fix_adv;
    else if (!cranking) { int r = curve_get(&g->iat_adv, s->iat_c); if (r < 0) adv += r; }
    /* Launch und Flatshift: Zuendung zuruecknehmen */
    if (!cranking && (e->lim & LIM_LC || (e->lc_on && e->rpm + g->lc_window + 300 >= g->lc_rpm && gas >= g->lc_tps_min)) && adv > g->lc_adv) adv = g->lc_adv;
    if (!cranking && e->fs_on && adv > g->fs_adv) adv = g->fs_adv;
    if (!cranking && e->als_on && adv > g->als_adv) adv = g->als_adv;
    if (!cranking) adv -= tc;
    ec_pause(e);
    /* Moment: ohne Anforderung genuegt jeder zweite Takt (Anzeige, CAN) */
    tqm_t tm = { 0, 0, 0 };
    int moment = g->tq_on && (cranking || (e->run_ms & 1) || (s->tq_ok && s->tq_val >= 0) || (s->tq_up_ok && s->tq_up_val > 0));
    int tq_base = moment ? tq_vor(e, s, load, adv, cranking, &tm) : 0;
    ec_pause(e);
    e->blip = g->tq_up_on ? tq_up(e, s, cranking) : cranking ? 0 : e->rm_dk;
    e->tq_ret = g->tq_req && !(g->tq_up_on && e->blip) ? torque_req(e, s, tq_base, cranking, load, adv) : 0;
    if (e->tq_ret) { adv -= e->tq_ret; if (adv < -150) adv = -150; }
    if (!cranking && e->gp_adv && !e->limit && !e->ocut && !e->prot) { adv += e->gp_adv; if (adv < -150) adv = -150; }
    if (!cranking && !g->fix_on && (e->sf_adv || e->gst)) { adv += e->sf_adv - e->gst; if (adv < -200) adv = -200; }
    e->adv = adv;
    ec_pause(e);

    /* Beschleunigungsanreicherung aus der Drosselklappengeschwindigkeit (Prozent je 20 ms) */
    if (++e->tps_ms >= 20) {
        int d = s->tps_pct - e->tps_old;
        e->tps_old = s->tps_pct; e->tps_ms = 0;
        if (d > g->tpsdot_thr) { e->ae_us = d * g->ae_us_per_pct; e->ae_ms = 300; }
    }
    if (e->ae_ms) e->ae_ms--; else e->ae_us = 0;

    int schub = !cranking && !e->als_on && !e->blip && e->rpm > g->dfco_rpm && gas <= g->dfco_tps && s->clt_c >= g->schub_clt;
    if (!schub) e->schub_ms = 0;
    else if (e->schub_ms < g->schub_ms10 * 10) { e->schub_ms++; schub = 0; }
    e->dfco = schub;

    uint32_t dead = curve_get(&g->dead_vbat, s->vbat_mv / 100), pw = 0;
    if (g->sys_fix || !(e->run_ms & 15)) e->req_us = req_fuel(g, s);    /* sonst nur von Einstellungen abhaengig: selten rechnen */
    uint32_t req = e->req_us;
    unsigned t50 = s->clt_c > -50 ? s->clt_c + 50 : 0;           /* Temperaturachse der Kennfelder */
    if (cranking) {
        if (gas < 80 && !e->sperre) pw = flex_fuel(e, kf_get(&g->crank_kf, e->rpm, t50) * 250u, &g->ff_crank, s->clt_c);   /* sonst Flutbefreiung */
    } else if (!e->dfco && !e->limit && !e->ocut) {
        int m2 = g->last2 ? anteil2(g, s, e->rpm) : 0;      /* Anteil der zweiten Lastquelle */
        uint32_t f = m2 < 100 ? menge(e, s, req, g->load_mode, &g->ve, load) : 0;
        if (m2) {
            ec_pause(e);
            int alpha = g->last2 == L2_ALPHAN;
            f = (f * (100 - m2) + menge(e, s, req, alpha ? LM_ALPHAN : LM_MAP, &g->ve2, alpha ? s->tps_pct : s->map_kpa) * m2) / 100;
        }
        ec_pause(e);
        if (g->lam_fuel) {                     /* Wunsch-Lambda in der Menge */
            int l = lam_get(g, e->rpm, load);
            if (l > 500) f = f * 1000u / l;
        }
        f = f * (kf_get(&g->wue_kf, load, t50) + 50) / 100;
        if (e->run_ms < g->ase_ms)
            f = f * (100 + curve_get(&g->ase_clt, s->clt_c) * (g->ase_ms - e->run_ms) / g->ase_ms) / 100;
        if (e->lc_on && gas >= g->lc_tps_min) f = f * (100 + g->lc_enrich) / 100;
        if (e->als_on) f = f * (100 + g->als_enrich) / 100;
        if (e->gp_fuel) f = f * (unsigned)(100 + e->gp_fuel) / 100;
        if (e->sf_fuel != 1000) f = f * e->sf_fuel / 1000;
        f = flex_fuel(e, f, &g->ff_wue, s->clt_c);
        uint32_t ae = e->ae_ms && !g->wf_on ? e->ae_us * e->ae_ms / 300 : 0;
        if (g->ff_src != FF_OFF) ae = ae * curve_get(&g->ff_fac, e->eth) / 100;
        if (g->wf_on) { ec_pause(e); f = wallfilm(e, s, f); }
        pw = f / 2 + ae;
    }
    else if (g->wf_on && e->wf_valid) wallfilm(e, s, 0);         /* Schnitt, Schub: Film trocknet ab */
    if (!g->wf_on || cranking) { e->wf_valid = 0; e->wf_pct = 0; }
    ec_pause(e);
    e->dead_us = dead;
    e->pw_us = pw ? pw + dead : 0;
    if (!pw) close_injectors(e, now);
    uint32_t duty = e->rpm ? e->pw_us * (uint32_t)e->rpm / 600000u : 0;   /* 60e6 us je min */
    e->duty = duty > 255 ? 255 : duty;

    ec_pause(e);
    if (moment || !g->tq_on) tq_nach(e, s, load, cranking, tq_base, &tm);
}

#ifdef __powerpc__
/* Der Compiler setzt bei Groessenoptimierung Schleifen zum Nullen durch memset ersetzt ein */
IN_FLASH void *memset(void *d, int v, __SIZE_TYPE__ n) { volatile uint8_t *p = d; while (n--) *p++ = v; return d; }
#endif
