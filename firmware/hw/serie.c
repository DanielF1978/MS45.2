/* Aggregate der Serie, Leerlaufzusaetze, Start und Nachlauf. Liegt komplett im Flash (3. Teil). Author: DanielF1978 */
#include "fw.h"
#include "save.h"

static int grenze(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }
static int gas(const fw_t *f) { return f->e.cfg->etc_on ? f->s.pedal_pct : f->s.tps_pct; }
static void aus(fw_t *f, int i, unsigned pm) { if (f->io.f.sfo[i]) out_set(&f->io.o, f->io.f.sfo[i], pm, f->now); }
static int schritt(int x, int ziel, int d) { return x < ziel ? (x + d > ziel ? ziel : x + d) : (x - d < ziel ? ziel : x - d); }

void serie_init(fw_t *f)
{
    uint8_t *p = (uint8_t *)&f->sf;
    for (unsigned i = 0; i < sizeof f->sf; i++) p[i] = 0;
    f->sf.pmax = 1000; f->etc.pmax = 1000; f->etc.mf = -1;
    diag_init(f);
}

void serie_vergessen(fw_t *f)
{
    uint8_t *p = (uint8_t *)&f->sf.ad;
    for (unsigned i = 0; i < sizeof(lern_t); i++) p[i] = 0;
    p = (uint8_t *)&f->sf.kl;
    for (unsigned i = 0; i < sizeof(klopf_t); i++) p[i] = 0;
    f->sf.nv_ad = f->sf.nv_kl = 1;
}

void oktan_neu(fw_t *f, int grund)
{
    serie_t *x = &f->sf;
    x->kl.ron = 0; x->ron_z = 0; x->nv_kl = 1;
    x->ron_grund = grund; if (x->ron_weg < 255) x->ron_weg++;
}

/* Tankinhalt vom CAN; 0 und ab 127 heissen beim BMW-Kombi "unbekannt" */
static int tankinhalt(const fw_t *f)
{
    int i = f->e.cfg->aus_tank_ch - CH_EXT;
    int v = i >= 0 && i < CAN_NEXT && (f->can.ext_valid >> i & 1) ? f->can.ext[i] : 0;
    return v < 127 && v > 0 ? v : 0;
}

/* Alle 100 ms: nach dem Tanken gilt der gelernte Oktanfaktor nicht mehr. Verglichen wird nur, was am selben Standplatz gemessen ist,
 * auch ueber Zuendung aus hinweg: schwappender Kraftstoff und Gefaelle zaehlen so nicht als Tanken. Erkennung wie die Serie
 * (Anstieg, dann ruhig), dort aber nur fuer die Tankleckdiagnose. */
static void tanken(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    int sw = (f->s.sw & SWB_RON) != 0;
    if (sw && !x->ron_sw) oktan_neu(f, RG_SCHALTER);
    x->ron_sw = sw;
    if (!g->ron_tank_l || g->ron_on != 2 || !f->io.on) return;
    int v = tankinhalt(f), laeuft = f->e.rpm > 0;
    if (f->s.vss_ok ? f->s.vss >= 3 : laeuft) { x->tank_neu = 1; x->tank_t = 0; return; }
    if (!v || v > x->tank_v + 1 || v < x->tank_v - 1) { x->tank_v = v; x->tank_t = 0; return; }
    if (x->tank_t < g->ron_tank_ds) { x->tank_t++; return; }
    if (x->tank_neu || !x->kl.tank || v < x->kl.tank) { x->kl.tank = v; x->tank_neu = 0; }
    else if (v - x->kl.tank > g->ron_tank_l * (laeuft ? 3 : 1)) { x->kl.tank = v; oktan_neu(f, RG_TANK); }     /* bei laufendem Motor vorsichtiger */
}

/* Anlasser und Wegfahrsperre */
static void start(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    engine_t *e = &f->e;
    int an = f->io.on;
    /* Freigabe gilt bis Zuendung aus. Ein laufender Motor wird nie abgestellt. */
    if (x->boot < 50 && ++x->boot && e->rpm > 600) x->frei = 1;      /* Neustart des Steuergeraets waehrend der Fahrt */
    else if (!an) x->frei = 0;
    else if (f->s.sw & SWB_FREI) x->frei = 1;
    e->sperre = g->wfs_on && !x->frei;

    if (x->t_anl) x->t_anl--;
    int wunsch = (f->s.sw & SWB_START) != 0, darf = 1, pegel = (RD(MPIO_DR) & MPIO_CLUTCH) != 0;
    if (g->st_kuppl == 1) darf = pegel;
    else if (g->st_kuppl == 2) darf = !pegel;
    else if (g->st_kuppl == 3) {                             /* Waehlhebel P oder N ueber CAN */
        int h = f->can.ext[CH_WAHL - CH_EXT] & 15;
        darf = ((f->can.ext_valid >> (CH_WAHL - CH_EXT)) & 1) && (h == 1 || h == 4);
    }
    if (!g->st_on || !an || f->inhibit || e->sperre) { x->anl = wunsch ? 2 : 0; }
    else if (x->anl == 1) {                                  /* dreht */
        int fertig = e->rpm >= g->st_rpm;
        if (fertig || !x->t_anl || !darf || (g->st_on == 1 && !wunsch)) { x->anl = 2; x->t_anl = g->st_pause_s * 100; }
    } else if (x->anl == 2) {                                /* erst loslassen, Motor steht, Pause vorbei */
        if (!wunsch && !x->t_anl) x->anl = 0;
    } else if (wunsch && darf && !e->rpm && f->s.vbat_mv > 7000) { x->anl = 1; x->t_anl = g->st_max_s * 100; }
    f->io.anlasser = x->anl == 1;
}

/* Nachlauf nach Zuendung aus: Luefter, E-Box-Luefter und EEPROM, solange das Hauptrelais gehalten wird */
static void nachlauf(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    if (f->io.on) { x->t_nach = 0; x->war_an = 1; f->io.halten = 0; f->io.f.nachlauf = 0; return; }
    if (!x->war_an) return;
    if (!x->t_nach) {                                        /* gerade ausgeschaltet */
        diag_zyklus(f);
        if (x->tank_neu && tankinhalt(f)) { x->kl.tank = tankinhalt(f); x->tank_neu = 0; }
        if (g->la_on || g->ll_lern || g->kal_on || g->dk_lern) x->nv_ad = 1;
        if (g->kal_on == 2 || g->ron_on == 2) x->nv_kl = 1;
        x->lief = 0; x->sl_ende = 0; x->warm = 0;
    }
    if (x->t_nach < 60000) x->t_nach++;
    int luft = g->nl_s && x->t_nach < g->nl_s * 100 && !(f->fault & (1 << AD_CLT)) && f->s.clt_c >= g->nl_clt - (f->io.f.nachlauf ? 5 : 0);
    f->io.f.nachlauf = luft;
    f->io.halten = luft || ((x->nv_ad || x->nv_obd || x->nv_kl) && x->t_nach < 500);
}

/* Merker beim Start: Wassertemperatur entscheidet ueber Sekundaerluft und Katheizen */
static void startwerte(fw_t *f)
{
    serie_t *x = &f->sf;
    int laeuft = f->e.run_ms > 0;
    if (laeuft && !x->lief && f->e.cfg->knk_gp && f->e.cfg->ron_on == 2 && x->kl.ron && !(f->fault & (1 << AD_CLT))
        && (f->s.clt_c < 70 || f->s.clt_c > 114)) x->kl.ron += (201 - x->kl.ron + 16) / 32;      /* wie Serie: jeder solche Start 3 % naeher an 98 */
    if (laeuft && !x->lief) { x->clt_start = f->s.clt_c; x->sl_t = x->sl_ab = 0; x->sl_ende = (f->fault & (1 << AD_CLT)) != 0; }
    x->lief = laeuft;
}

static void leerlauf(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    const engine_t *e = &f->e;
    func_t *u = &f->io.f;
    int n = 0, luft = 0, adv = 0, p = gas(f);
    if (x->kh) n = g->kh_n10;
    if (x->ac) { if (g->ac_n10 > n) n = g->ac_n10; luft += g->ac_luft * 10; }
    if (g->ll_ub_n10) {                                      /* Batterie: 2 s zu tief hebt an, 0,5 V mehr senkt wieder */
        int tief = f->s.vbat_mv < g->ll_ub_v10 * 100 + (x->ub ? 500 : 0) && !(f->fault & (1 << AD_VBAT));
        if (tief == x->ub) x->ub_t = 0;
        else if (++x->ub_t >= 200) { x->ub = tief; x->ub_t = 0; }
        if (x->ub && g->ll_ub_n10 > n) n = g->ll_ub_n10;
    }
    if (g->ll_fahr_n10 > n && f->s.gear_can && f->s.vss_ok && f->s.vss < 3) n = g->ll_fahr_n10;
    if (g->ll_cs_n10) {                                      /* Anfahrhilfe: getretene Kupplung, nicht gleich nach dem Start */
        int v = f->s.vss_ok ? f->s.vss : 0;
        if (v <= g->ll_cs_vss) x->cs_v = 1; else if (v > g->ll_cs_vss + 6) x->cs_v = 0;
        int d = g->ll_cs_n10 - curve_get(&g->idle_target, f->s.clt_c) / 10;
        if (x->cs_v && (RD(MPIO_DR) & MPIO_CLUTCH) && e->run_ms >= g->ll_cs_s * 1000u && d > n) n = d;
    }
    fw_atem();
    if (g->ll_dash) {                                        /* Schubluft: beim Schliessen langsam abbauen */
        if (p > g->idle_tps) x->dash = g->ll_dash * 10;
        else if (x->dash > 0) { x->dash -= g->ll_dash / (g->ll_dash_ds ? g->ll_dash_ds : 1) + 1; if (x->dash < 0) x->dash = 0; }
        luft += x->dash;
    } else x->dash = 0;
    if (g->ll_lern) luft += x->ad.ll[x->ac] / 10;
    if (u->ll_aktiv) {
        luft += g->ll_res_luft * 10;
        adv = grenze(((int)u->ll_soll - e->rpm) * g->ll_zw_p / 100, -g->ll_zw_max, g->ll_zw_max) - g->ll_res;
    }
    x->adv_ll = adv;
    u->n_plus = n * 10; u->luft_plus = luft;
}

/* Tankentlueftung im Wechsel mit der Gemischadaption */
static void tankentlueftung(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    const engine_t *e = &f->e;
    if (!f->io.f.sfo[SO_TEV]) { x->tev = 0; x->tev_zu = 1; return; }
    int darf = x->lief && f->s.clt_c >= g->tev_clt && !e->dfco && !e->limit && !e->ocut && !e->scut && !x->sl && !x->kh
            && !(f->fault & (1 << AD_CLT)) && ((f->fault & (1 << AD_IAT)) || f->s.iat_c >= g->tev_iat);
    if (g->lam_ctl) darf = darf && f->lam.b[0].ready;
    if (x->tev_zu && (x->kat_dir || x->lt_st == LT_LAEUFT)) return;      /* zu lassen, bis Kat- oder Sondentest fertig ist */
    if (++x->tev_t >= (g->tev_auf_s + g->tev_zu_s) * 100) x->tev_t = 0;
    fw_atem();
    int auf = x->tev_t >= g->tev_zu_s * 100;
    int ziel = darf && auf ? grenze(kf_get(&g->tev_kf, e->rpm, ec_load(g, &f->s)), 0, g->tev_max) * 10 : 0;
    int c = f->lam.b[0].corr / 1000;
    if (g->lam_ctl && (c > 100 || c < -100) && ziel > x->tev) ziel = x->tev;      /* Regler am Rand: nicht weiter oeffnen */
    x->tev = darf ? schritt(x->tev, ziel, ziel ? 1 : 10) : 0;
    x->tev_zu = !x->tev;
    aus(f, SO_TEV, x->tev);
}

/* Sekundaerluft und Katheizen nach dem Kaltstart */
static void kaltstart(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    const engine_t *e = &f->e;
    int last = ec_load(g, &f->s), t = e->run_ms / 10 > 60000 ? 60000 : e->run_ms / 10;
    /* Pumpe: einmal je Zuendung, nur im Temperaturfenster und bei gesunder Batterie */
    if (!f->io.f.sfo[SO_SLP] || !x->lief) x->sl = 0;
    else if (!x->sl_ende) {
        int bereich = x->clt_start >= g->sl_clt_min && x->clt_start <= g->sl_clt_max;
        if (!bereich || x->sl_t >= k4_get(&g->sl_zeit, x->clt_start) * 100) { x->sl = 0; x->sl_ende = 1; }
        else {
            x->sl_t++;
            int zuviel = last > g->sl_last || e->rpm > g->sl_rpm;
            if (zuviel) { if (++x->sl_ab >= 500) x->sl_ende = 1; } else x->sl_ab = 0;
            x->sl = !zuviel && !x->sl_ende && t > 100 && f->s.vbat_mv > 10500;
        }
    }
    fw_atem();
    /* das Ventil oeffnet mit der Pumpe und schliesst erst 0,5 s nach ihr */
    if (x->sl) x->sl_v = 50; else if (x->sl_v) x->sl_v--;
    aus(f, SO_SLP, x->sl ? 1000 : 0);
    aus(f, SO_SLV, x->sl_v ? 1000 : 0);

    x->kh = g->kh_s && x->lief && t > 100 && t < g->kh_s * 100 && x->clt_start >= g->kh_clt_min && x->clt_start <= g->kh_clt_max
         && last <= g->kh_last && !(f->fault & (1 << AD_CLT));
    x->adv_kh = schritt(x->adv_kh, x->kh ? -g->kh_zw : 0, 1);
}

static void klima(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    const engine_t *e = &f->e;
    int run = f->io.on && !f->inhibit;
    int darf = g->ac_out && run && (f->s.sw & SWB_AC) && e->run_ms > 3000 && !e->prot
            && e->rpm >= g->ac_rpm_min + (x->ac_ein ? 0 : 100u) && e->rpm + (x->ac_ein ? 0 : 200u) <= g->ac_rpm_max
            && gas(f) < g->ac_gas && !(f->fault & (1 << AD_CLT)) && f->s.clt_c < g->ac_clt - (x->ac_ein ? 0 : 3);
    if (x->ac_t) x->ac_t--;
    if (!darf) { if (x->ac_ein) x->ac_t = 500; x->ac = x->ac_ein = 0; }        /* danach 5 s Pause */
    else if (!x->ac) { if (!x->ac_t) { x->ac = 1; x->ac_t = 30; } }            /* erst Luft, 0,3 s spaeter die Kupplung */
    else if (!x->ac_t) x->ac_ein = 1;
    aus(f, SO_AC, x->ac_ein ? 1000 : 0);
    f->io.f.fan_min = x->ac_ein ? g->ac_luefter : 0;

    fw_atem();
    /* E-Box-Luefter: Ansaugluft oder, falls eingerichtet, die Temperatur im Steuergeraet */
    int c = f->fault & (1 << AD_IAT) ? 20 : f->s.iat_c;
    unsigned roh = adc_read(&f->adc, AD_ECU);              /* unplausibel: weiter mit der Ansaugluft */
    if (g->ch_ecu != g->ch_clt && roh > 50 && roh < 1023) c = k4_get(&g->ecu_ntc, roh);
    x->eb = c >= g->eb_ein - (x->eb ? 5 : 0);
    aus(f, SO_EB, x->eb && (run || f->io.f.nachlauf) ? 1000 : 0);
    /* Kuehlerluftklappe: offen, wenn warm, mit Klima oder bei defektem Fuehler */
    int k = f->s.clt_c;
    roh = adc_read(&f->adc, AD_KAUS);
    if (g->ch_kaus != g->ch_clt && roh > 10 && roh < 1020) { int a = ntc_get(&g->clt_ntc, roh) + 15; if (a > k) k = a; }   /* Kuehleraustritt ist kaelter */
    x->kk = (f->fault & (1 << AD_CLT)) || x->ac_ein || k >= g->kk_clt - (x->kk ? 5 : 0);
    diag_mil(f);
    aus(f, SO_MIL, serie_mil(f) ? 1000 : 0);
    aus(f, SO_KK, run && x->kk != (g->kk_inv & 1) ? 1000 : 0);
}

/* Antiruckel, Lastschlag, Klopfadaption; danach alle Zuendwinkeleingriffe zusammen */
/* Stuetzstellen der feinen Klopfadaption. Zwischen ihnen wird linear gemittelt, gelernt wird an der naechsten */
static const uint8_t klopf_n[KLN] = { 15, 20, 25, 30, 38, 45, 55, 65 };        /* 100/min */
static const uint8_t klopf_l[KLL] = { 30, 45, 60, 75, 90, 120 };               /* % */
static int ort(const uint8_t *a, int n, int x, int m, int *anteil)
{
    int i = 0;
    while (i < n - 2 && x >= a[i + 1] * m) i++;
    *anteil = grenze((x - a[i] * m) * 64 / ((a[i + 1] - a[i]) * m), 0, 64);
    return i;
}
void klopf_ort(const fw_t *f, int *r, int *ar, int *l, int *al)
{
    *r = ort(klopf_n, KLN, f->e.rpm, 100, ar);
    *l = ort(klopf_l, KLL, ec_load(f->e.cfg, &f->s), 1, al);
}
static int klopf_fein(const fw_t *f)
{
    int r, ar, l, al;
    klopf_ort(f, &r, &ar, &l, &al);
    const uint8_t *u = &f->sf.kl.kal[l][r], *o = u + KLN;
    return ((u[0] * (64 - ar) + u[1] * ar) * (64 - al) + (o[0] * (64 - ar) + o[1] * ar) * al + 2048) / 4096;
}

/* Oktanfaktor: fest oder gelernt. Ohne arbeitende Klopfregelung gilt beim gelernten Faktor das Kennfeld fuer wenig Oktan.
 * Rasch zurueck, langsam vor; die Zuendung springt so nie. */
static void oktan(fw_t *f, const cfg_t *g)
{
    int s = !g->ron_on ? 0 : g->ron_on == 1 ? g->ron_start : !g->knk_on || f->knk.fault ? 0 : f->sf.kl.ron ? f->sf.kl.ron - 1 : g->ron_start;
    int r = f->e.ron;
    f->e.ron = s < r ? (r - 4 < s ? s : r - 4) : s > r ? r + 1 : r;
}

/* Klopfverfahren wie in der Serie, alle 4 ms. Gezaehlt wird in Zuendungen (je Segment).
 * 1. Schneller Wechsel: Drehzahl aendert sich schnell oder die Last springt von einer Zuendung zur naechsten.
 * 2. Vorbeugende Ruecknahme: ein Gasstoss heizt die Ladung auf, bevor der Sensor etwas hoert. Kurz warten, Zuendung zuruecknehmen,
 *    abbauen, Pause. */
void klopf_4ms(fw_t *f)
{
    serie_t *x = &f->sf;
    engine_t *e = &f->e;
    const cfg_t *g = e->cfg;
    int n = e->rpm, last = ec_load(g, &f->s), dk = f->s.tps_pct, z = 0;
    int32_t p = g->sm_on ? f->sm.p : last * 160;
    if (last > 255) last = 255;
    if (!g->knk_on || (!g->knk_gp && !g->gst_on) || e->sync != SYNC_FULL || !e->zyl || n < 300) {
        for (int i = 0; i < 3; i++) { x->kd_n[i] = n; x->kd_p[i] = dk; }
        x->kd_w = e->angle; x->kd_l = last; x->kd_druck = p;
        x->kd_t = x->kd_i = x->kd_an = 0; x->kd_ds = 0;
        x->gst_st = GST_BEREIT; x->gst = 0; e->gst = 0;
        return;
    }
    unsigned seg = 2 * REV_ANG / e->zyl;
    while (z < 8 && e->angle - x->kd_w >= seg) { x->kd_w += seg; z++; }
    if (e->angle - x->kd_w >= seg) x->kd_w = e->angle;

    int dauer = 0, stoss = 0;
    if (z) {
        int s = g->knk_gp ? k4_get(&g->knk_dyn_l, n) : 0;
        if (s > 0 && last - x->kd_l >= s * z) dauer = k4_get(&g->knk_dyn_z, n) * 30000 / (n * e->zyl);      /* in 4 ms */
        x->kd_l = last;
    }
    if (++x->kd_t >= 3) {                                    /* alle 12 ms; Drehzahl und Klappe ueber 36 ms */
        int i = x->kd_i, dn = n - x->kd_n[i], dp = dk - x->kd_p[i], ds = (p - x->kd_druck) * 25 / 48, s = g->knk_gp ? curve_get(&g->knk_dyn_n, n) : 0;
        x->kd_t = 0; x->kd_n[i] = n; x->kd_p[i] = dk; x->kd_i = i < 2 ? i + 1 : 0; x->kd_druck = p;
        x->kd_an = s > 0 && (dn < 0 ? -dn : dn) * 250 / 9 > s;
        fw_atem();
        if (g->gst_on) {
            s = k4_get(&g->gst_gas, n);
            if (s > 0 && dp * 250 / 9 >= s) stoss = 1;
            s = k4_get(&g->gst_druck, n);
            if (s > 0 && ds >= s && ds > x->kd_ds) stoss = 1;
        }
        x->kd_ds = grenze(ds, -32000, 32000);
    }
    if (x->kd_an && dauer < 3) dauer = 3;
    if (dauer > 255) dauer = 255;
    if (dauer > f->knk.dyn) { if (!f->knk.dyn) f->knk.dyn_z++; f->knk.dyn = dauer; }

    if (!g->gst_on || n <= g->crank_rpm + 500 || f->io.f.ll_aktiv || e->dfco || e->blip || g->fix_on) {
        stoss = 0;
        if (x->gst_st == GST_WARTET) x->gst_st = GST_BEREIT;
        else if (x->gst_st == GST_WIRKT) x->gst_st = GST_ABBAU;
    }
    if (stoss && x->gst_st == GST_BEREIT) { x->gst_st = GST_WARTET; x->gst_z = k4_get(&g->gst_dly, n); x->gst_max = 0; }
    fw_atem();
    if (x->gst_st == GST_WARTET) { unsigned m = kf_get(&g->gst_zw, n, last); if (m > x->gst_max) x->gst_max = m; }
    if (z) switch (x->gst_st) {
    case GST_WARTET:
        if ((x->gst_z -= z) > 0) break;
        {
            int o = g->ron_on ? e->ron : e->map2 ? 200 : 0, v = f->s.vss_ok ? k4_get(&g->gst_v, f->s.vss) : g->gst_v.y[0];
            int t = (k4_get(&g->gst_iat98, f->s.iat_c) * o + k4_get(&g->gst_iat91, f->s.iat_c) * (200 - o)) / 200;
            x->gst = x->gst_max * t * v / 1000;
        }
        x->gst_st = GST_WIRKT; x->gst_z = k4_get(&g->gst_act, n);
        break;
    case GST_WIRKT: if ((x->gst_z -= z) <= 0) x->gst_st = GST_ABBAU; break;
    case GST_ABBAU:
        x->gst -= grenze(k4_get(&g->gst_inc, n), 1, 1000) * z;
        if (x->gst <= 0) { x->gst = 0; x->gst_st = GST_PAUSE; x->gst_z = k4_get(&g->gst_wait, n); }
        break;
    case GST_PAUSE: if ((x->gst_z -= z) <= 0) x->gst_st = GST_BEREIT; break;
    }
    e->gst = grenze((x->gst + 5) / 10, 0, 255);
}

static void fahrbarkeit(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    engine_t *e = &f->e;
    int p = gas(f), d = (int)e->rpm - x->n_alt, eingekuppelt = e->rpm > g->crank_rpm + 500u && !f->io.f.ll_aktiv && !e->dfco && p > g->idle_tps;
    x->n_alt = e->rpm;
    x->trend += d - x->trend / 16;                /* mittlere Aenderung * 16 */
    x->adv_ar = eingekuppelt && g->ar_p ? grenze(-(d - x->trend / 16) * g->ar_p / 10, -g->ar_max, g->ar_max) : 0;
    fw_atem();
    /* Pedal schnell geoeffnet: kurz Moment herausnehmen */
    int alt = x->gas16 / 16;
    x->gas16 += p - alt;
    if (g->ls_ret && !x->ls_t && !e->blip && p > alt + 15 && alt < 20 && eingekuppelt) x->ls_t = g->ls_ms10;
    x->adv_ls = x->ls_t ? -(g->ls_ret * x->ls_t / (g->ls_ms10 ? g->ls_ms10 : 1)) : 0;
    if (x->ls_t) x->ls_t--;
    int kal = 0;
    oktan(f, g);
    if (g->kal_on == 2) kal = klopf_fein(f);
    else if (g->kal_on) {
        int r = e->rpm < 2500 ? 0 : e->rpm < 4500 ? 1 : 2, l = ec_load(g, &f->s);
        kal = x->ad.kal[3 * r + (l < 60 ? 0 : l < 90 ? 1 : 2)];
    }
    e->sf_adv = x->adv_kh + x->adv_ll + x->adv_ar + x->adv_ls - kal;
    fw_atem();
    int kap = gang_rev(g, e->gear) * 100, k = k4_get(&g->rev_kalt, e->oil_ok ? e->oil_c : f->s.clt_c);
    if (k >= 1000 && k < 10000 && (!kap || k < kap)) kap = k;
    e->rev_kap = kap;
}

/* Abgastemperaturmodell, Schub-Anfettung und Trimm je Zylinder; danach alle Mengeneingriffe zusammen */
static void gemisch(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    engine_t *e = &f->e;
    int fett = 0, menge = 1000;
    if (g->bt_on) {
        int ziel = !e->rpm ? 20 : e->dfco || e->limit ? 300 : (int)kf_get(&g->bt_kf, e->rpm, ec_load(g, &f->s)) * 4;
        if (f->s.egt_ok) x->teg = f->s.egt * 64;             /* echter Fuehler vor Modell */
        else x->teg += (ziel * 64 - x->teg) / ((g->bt_tau_s ? g->bt_tau_s : 1) * 100);
        int t = x->teg / 64;
        if (t > g->bt_max) fett = (t - g->bt_max) * g->bt_fett / 10;
        if (fett > 200) fett = 200;
        x->bt = schritt(x->bt, fett, 1);
    } else x->bt = 0;
    fw_atem();
    menge = menge * 1000 / (1000 - x->bt);
    if (x->sl) menge += g->sl_fett * 10;
    if (x->war_schub && !e->dfco && g->schub_fett) x->fett_t = g->schub_fett_ds * 10 > 250 ? 250 : g->schub_fett_ds * 10;
    x->war_schub = e->dfco;
    if (x->fett_t) { x->fett_t--; menge += g->schub_fett * 10; }
    e->sf_fuel = grenze(menge, 700, 1600);
    int gt = diag_getauscht(f);
    if (gt) f->lam.b[0].corr = f->lam.b[1].corr = 0;
    e->lam_halt = x->sl_v || x->fett_t || x->lt_st == LT_LAEUFT || gt;
    e->lam_soll = -x->bt + (x->kat_dir == 1 ? g->kat_stim : x->kat_dir == 2 ? -g->kat_stim : 0);
    /* Trimm: Regler + Adaption + fester Wert je Zylinder */
    int offen = (int)e->pw_us - e->dead_us;
    for (int c = 0; c < e->ncyl; c++) {
        if (!(c & 1)) fw_atem();
        int k = f->lam.n > 1 && (g->lam_bank2 >> c & 1);
        int t = f->lam.b[k].corr / 1000 + g->zyl_ti[c] * 5;
        t += (k ? -1 : 1) * x->lt_dir * g->lt_amp * 10;
        if (g->la_on && !gt) t += grenze(x->ad.mul[k] / 10 + (offen > 300 ? x->ad.add[k] * 1000 / offen : 0), -g->la_max * 10, g->la_max * 10);
        e->trim[c] = grenze(t, -400, 400);
        e->zw[c] = grenze(g->zyl_zw[c] - (g->kal_on == 2 && !g->fix_on ? x->kl.zyl[c] : 0), -128, 127);
    }
}

/* Schrittmotor am Leerlauf: vier Schaltausgaenge, Vollschritt, 125 Schritte/s. Nach Zuendung ein erst auf Anschlag zu. */
static void schrittmotor(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    static const uint8_t bild[4] = { 3, 6, 12, 9 };
    if (!f->io.f.sfo[SO_ST]) return;
    int n = g->ll_step_n * 2, an = f->io.on && !f->inhibit;
    if (!an) { x->st_null = 0; for (int i = 0; i < 4; i++) aus(f, SO_ST + i, 0); return; }
    if (!x->st_null) { x->st_pos = n + 10; x->st_null = 1; }
    int ziel = x->st_null == 1 ? 0 : (int)f->io.f.idle_duty * n / 1000;
    x->st_pos = schritt(x->st_pos, ziel, 1);
    if (!x->st_pos) x->st_null = 2;
    for (int i = 0; i < 4; i++) aus(f, SO_ST + i, bild[x->st_pos & 3] >> i & 1 ? 1000 : 0);
}

/* Frequenzeingang: Ethanolsensor (50..150 Hz) oder Wegimpulse */
static void frequenz(fw_t *f, const cfg_t *g)
{
    serie_t *x = &f->sf;
    if (!g->fq_use || x->n40 % 10) return;                   /* alle 100 ms */
    uint16_t z = x->fq_z;
    uint32_t t = x->fq_t;
    if (z != x->fq_alt) {
        uint32_t dt = t - x->fq_t0;
        if (x->fq_n > 0 && dt) x->fq_hz10 = (uint16_t)(z - x->fq_alt) * (TICKS_PER_MS * 10000u / 100u) / (dt / 100 ? dt / 100 : 1);
        x->fq_n = 6; x->fq_t0 = t; x->fq_alt = z;
    } else if (x->fq_n > 0 && !--x->fq_n) x->fq_hz10 = 0;
}

static uint8_t summe(const uint8_t *p, int n) { uint8_t s = 0xA5; while (n--) s = s * 3 + *p++; return s; }

/* Speicherbilder im EEPROM: Lernwerte, OBD-Zustand, Klopfen */
static uint8_t *bild(serie_t *x, int o, unsigned *adr, int *n, uint8_t **z)
{
    *adr = o == 2 ? KL_BASE : o ? OBD_BASE : AD_BASE;
    *n = o == 2 ? sizeof(klopf_t) : o ? sizeof(obd_t) : sizeof(lern_t);
    *z = o == 2 ? &x->nv_kl : o ? &x->nv_obd : &x->nv_ad;
    return o == 2 ? (uint8_t *)&x->kl : o ? (uint8_t *)&x->obd : (uint8_t *)&x->ad;
}

/* Ein Speicherbild je Aufruf um 2 Byte weiterschreiben; Kennung und Pruefsumme werden beim Beginn gesetzt */
void serie_nv(fw_t *f, int frei)
{
    serie_t *x = &f->sf;
    if (x->fremd & 1) x->nv_ad = 0;
    if (x->fremd & 2) x->nv_obd = 0;
    if (x->fremd & 4) x->nv_kl = 0;
    if ((!x->nv_ad && !x->nv_obd && !x->nv_kl) || !frei || ee_busy()) return;
    int o = x->nv_ad ? 0 : x->nv_obd ? 1 : 2, n;
    unsigned adr;
    uint8_t *z, *p = bild(x, o, &adr, &n, &z);
    int i = *z - 1;
    if (!i) { p[0] = 'A'; p[1] = 'D' + o; p[3] = 1 + o; p[2] = summe(p + 4, n - 4); }
    ee_wr2(adr + i, p + i);
    *z = i + 2 >= n ? 0 : i + 3;
}

void diag_init(fw_t *f)
{
    serie_t *x = &f->sf;
    for (int o = 0; o < 3; o++) {
        int n;
        unsigned adr;
        uint8_t *z, *p = bild(x, o, &adr, &n, &z);
        for (int i = 0; i < n; i += 4) ee_rd(adr + i, p + i, 4);
        if (p[0] != 'A' || p[1] != 'D' + o || p[3] != 1 + o || p[2] != summe(p + 4, n - 4)) {
            int ff = 1, nul = 1, unser = p[0] == 'A' && p[1] == 'D' + o;
            uint8_t h[4];
            ee_rd(SV_BASE + SV_SLOT, h, 4);                    /* der OBD-Platz gehoerte frueher zum 2. Speicherplatz */
            unser |= o == 1 && h[0] == 'M' && h[1] == '5';
            for (int i = 0; i < n; i++) { ff &= p[i] == 0xFF; nul &= !p[i]; p[i] = 0; }
            if (!ff && !nul && !unser) x->fremd |= 1 << o;
        }
    }
}

void serie_1ms(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    unsigned t = f->takt;
    if (g->aus_on) diag_segment(f);
    bus_1ms(f);
    if ((t & 7) == 3) schrittmotor(f, g);
    fw_atem();
    /* Rev-Match nach der Uhr statt nach dem Takt: bei hoher Drehzahl fallen 1-ms-Takte aus, sein Kern rechnet mit genau 10 ms */
    if ((int32_t)(f->now - f->rm.t_10) >= 0) {
        f->rm.t_10 += 10 * TICKS_PER_MS;
        if ((int32_t)(f->now - f->rm.t_10) >= 0) f->rm.t_10 = f->now + 10 * TICKS_PER_MS;
        revmatch(f); fw_atem();
    }
    switch (t % 10) {
    case 0: if (++f->sf.n40 >= 100) f->sf.n40 = 0;
            startwerte(f); start(f, g); break;
    case 1: leerlauf(f, g); break;
    case 2: nachlauf(f, g); frequenz(f, g); if (f->sf.n40 % 10 == 7) tanken(f, g); break;
    case 3: kaltstart(f, g); break;
    case 4: tankentlueftung(f, g); fw_atem(); klima(f, g); break;
    case 5: fahr_gra(f); break;
    case 6: fahr_moment(f); fw_atem(); fahr_wache(f); break;
    case 7: fahr_klappe(f); diag_lernen(f); break;
    case 8: fahrbarkeit(f, g); fw_atem(); gemisch(f, g); break;
    case 9: diag_tausch(f); diag_kat(f); fw_atem(); diag_plausi(f); break;
    }
}
