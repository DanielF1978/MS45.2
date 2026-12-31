/* Adaptionen und Diagnosen wie in der Serie, mit eigenen, einfacheren Verfahren. Schwellen sind Vorschlaege.
 * Liegt komplett im Flash (3. Teil). Author: DanielF1978 */
#include "fw.h"
#include "../features.h"

#define KATSCHAEDLICH 50                 /* Promille Aussetzer: Leuchte blinkt, Zylinder abschalten */

static int grenze(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }
static int ruhig(const engine_t *e) { return !e->dfco && !e->limit && !e->ocut && !e->scut && !e->als_on && !e->ae_ms && !e->blip; }

/* Klopfadaption und Oktanfaktor, jede Sekunde. Dauernde Ruecknahme senkt zuerst den Oktanfaktor, dann erst die Adaption an
 * diesem Betriebspunkt; zurueck geht es in umgekehrter Reihenfolge. */
static void klopf_lernen(fw_t *f, int last)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    int frisch = f->knk.knocks != x->kn_alt;                                   /* die Ruecknahme klingt langsam ab, das ist kein neues Klopfen */
    x->kn_alt = f->knk.knocks;
    if ((!g->kal_on && g->ron_on != 2) || !g->knk_on || !f->io.on || f->knk.fault || last < g->knk_min_load || e->rpm < g->knk_min_rpm
        || f->s.clt_c < g->knk_min_clt || !ruhig(e) || (g->knk_gp && (f->knk.dyn || e->gst))) return;
    int s = 0, n = e->ncyl ? e->ncyl : 1;
    uint8_t ohne = 0;
    for (int c = 0; c < e->ncyl; c++) s += e->retard[c];
    int stark = s / n >= 15;                                                   /* dauernd ueber 1,5 Grad: lernen */
    if (g->kal_on != 1 && !frisch) stark = 0;
    uint8_t *k = &ohne;
    if (g->kal_on == 1) k = &x->ad.kal[3 * (e->rpm < 2500 ? 0 : e->rpm < 4500 ? 1 : 2) + (last < 60 ? 0 : last < 90 ? 1 : 2)];
    else if (g->kal_on == 2) {
        int r, ar, l, al;
        klopf_ort(f, &r, &ar, &l, &al);
        k = &x->kl.kal[l + (al >= 32)][r + (ar >= 32)];
    }
    if (g->ron_on == 2) {
        /* nur wo sich die beiden Kennfelder unterscheiden, sagt Klopfen etwas ueber den Kraftstoff */
        int gilt = zw_get(&g->adv2, e->rpm, last) - zw_get(&g->adv, e->rpm, last) >= 5, r = x->kl.ron ? x->kl.ron - 1 : g->ron_start;
        fw_atem();
        if (stark && gilt && r) { x->kl.ron = (r > 10 ? r - 10 : 0) + 1; x->ron_z = 0; return; }
        if (s) x->ron_z = 0;
        else if (gilt && last >= g->ron_last && !*k && r < 200 && ++x->ron_z >= g->ron_s) {
            x->ron_z = 0; x->kl.ron = (r > 198 ? 200 : r + 2) + 1;
        }
    }
    if (!g->kal_on) return;
    if (stark) { if (*k + 2 <= g->kal_max) *k += 2; }
    else if (!s && *k) (*k)--;
    if (*k > g->kal_max) *k = g->kal_max;
    if (g->kal_on != 2) return;
    /* einzelne Zylinder, die deutlich mehr zuruecknehmen als der Durchschnitt */
    for (int c = 0; c < e->ncyl; c++) {
        uint8_t *z = &x->kl.zyl[c];
        if (frisch && e->retard[c] - s / n >= 15) { if (*z < g->kal_zyl) (*z)++; }
        else if (!e->retard[c] && *z) (*z)--;
        if (*z > g->kal_zyl) *z = g->kal_zyl;
    }
}

/* Gemisch-, Leerlauf- und Klopfadaption, alle 10 ms, gerechnet alle 100 ms bzw. 1 s */
void diag_lernen(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    int last = ec_load(g, &f->s);
    int warm = x->lief && f->s.clt_c >= g->la_clt && !(f->fault & (1 << AD_CLT));
    if (g->la_on && g->lam_ctl && x->n40 % 10 == 3 && warm && x->tev_zu && ruhig(e) && !e->lam_halt && !e->lam_soll
        && !(g->lt_on && f->lam.n > 1 && x->lt_st < LT_GUT)) {                 /* erst nach bestandenem Sondentest lernen */
        int leer = last < g->la_last && e->rpm < 1500;                         /* additiv wirkt vor allem bei kleinen Mengen */
        for (int b = 0; b < 2; b++) {
            const lam_bank_t *l = &f->lam.b[f->lam.n > 1 ? b : 0];
            if (!l->ready || l->fault) continue;
            int c = l->corr / 1000;
            if (c > -5 && c < 5) continue;
            if (leer) x->ad.add[b] = grenze(x->ad.add[b] + (c > 0 ? 1 : -1), -400, 400);
            else if (last >= g->la_last) x->ad.mul[b] = grenze(x->ad.mul[b] + c / 5, -g->la_max * 100, g->la_max * 100);
        }
    }
    fw_atem();
    if (x->n40 % 100 != 13) return;                                            /* 1 s */
    func_t *u = &f->io.f;
    if (g->ll_lern && g->idle_mode && warm && u->ll_aktiv && !x->dash && !x->kh && !x->ub) {
        int d = u->idle_integ / 1000;                                          /* Promille: I-Anteil in die Vorsteuerung uebernehmen */
        d = grenze(d, -3, 3);
        x->ad.ll[x->ac] = grenze(x->ad.ll[x->ac] + d * 10, -2000, 2000);
        u->idle_integ -= d * 1000;
    }
    klopf_lernen(f, last);
}

/* ---- Aussetzer: Laufunruhe aus den Segmentzeiten. Gleitendes Mittel ueber ein Arbeitsspiel um das Segment herum,
 * damit gleichmaessiges Beschleunigen nicht zaehlt. */
void diag_segment(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    if (e->seg_n == x->seg_n) return;
    int luecke = (uint8_t)(e->seg_n - x->seg_n) != 1;
    x->seg_n = e->seg_n;
    int n = e->ncyl, w = 2 * (n / 2) + 1;
    if (e->segz == 0xFF || luecke || !ruhig(e) || e->sync != SYNC_FULL || e->rpm < g->crank_rpm + 100u || e->run_ms < 2000) { x->seg_voll = 0; return; }
    /* Zylinder, dessen Arbeitstakt gerade zu Ende ging: sein OT liegt ein Segment vor dem jetzigen */
    int span = e->seq ? 2 * REV_ANG : REV_ANG, pos = (e->seg_ang - e->segz * e->tang + 2 * REV_ANG) % span, best = span, cyl = 0;
    for (int c = 0; c < n; c++) {
        int d = (pos - g->cyl_tdc[c] + 2 * REV_ANG) % span;
        if (d >= e->tang && d < best) { best = d; cyl = c; }
    }
    fw_atem();
    uint32_t t = e->seg_dt / 4 * 100 / (best ? best : 1);                      /* je Grad: auch ungleiche Zuendabstaende */
    if (t > 65535) { x->seg_voll = 0; return; }
    unsigned i = x->seg_pos;
    x->seg[i] = t; x->seg_cyl[i] = cyl;
    x->seg_pos = i + 1 >= (unsigned)w ? 0 : i + 1;
    if (x->seg_voll < w) { x->seg_voll++; return; }
    fw_atem();
    uint32_t s = 0;
    for (int k = 0; k < w; k++) s += x->seg[k];
    unsigned m = (x->seg_pos + n / 2) % w;                                     /* mittleres Segment */
    int u = s ? ((int32_t)(x->seg[m] * w) - (int32_t)s) * 1000 / (int32_t)s : 0;
    x->unruhe = u;
    int schwelle = k4_get(&g->aus_thr, e->rpm);
    /* Schlechtweg (wahlweise): Schlaege aus dem Antrieb beschleunigen und bremsen die Kurbelwelle quer ueber alle
     * Zylinder, Aussetzer haengen an einem oder zweien. Viele deutlich zu schnelle Segmente zusammen mit zu langsamen
     * an mindestens drei Zylindern sperren die Erkennung fuer die naechsten 500 Zuendungen. */
    if (g->swe_on && schwelle > 0) {
        if (u < -schwelle && x->swe_s < 255) x->swe_s++;
        if (u > schwelle) x->swe_zyl |= 1u << x->seg_cyl[m];
        if (++x->swe_z >= 100) {
            unsigned z = x->swe_zyl, k = 0;
            for (; z; z &= z - 1) k++;
            if (x->swe_s >= g->swe_n && k >= 3) x->swe_aktiv = 5; else if (x->swe_aktiv) x->swe_aktiv--;
            x->swe_z = x->swe_s = x->swe_zyl = 0;
        }
        if (x->swe_aktiv) {                                                    /* angefangene Auswertung verwerfen */
            for (int c = 0; c < n; c++) x->aus_n[c] = 0;
            x->seg_ges = 0;
            return;
        }
    }
    if (g->aus_tank_ch >= CH_EXT && g->aus_tank_ch < CH_EXT + CAN_NEXT) {     /* leerer Tank: Erkennung aussetzen */
        int ci = g->aus_tank_ch - CH_EXT;
        if ((f->can.ext_valid >> ci & 1) && f->can.ext[ci] < g->aus_tank_min) {
            for (int c = 0; c < n; c++) x->aus_n[c] = 0;
            x->seg_ges = 0; return;
        }
    }
    if (schwelle > 0 && u > schwelle && ec_load(g, &f->s) >= 20) { x->aus_n[x->seg_cyl[m]]++; if (x->aus_sum < 65535) x->aus_sum++; }
    if (++x->seg_ges < 1200u) return;
    /* Auswertung je 1200 Zuendungen (400 Umdrehungen beim Sechszylinder) */
    int summe = 0;
    for (int c = 0; c < n; c++) summe += x->aus_n[c];
    int grenz = g->aus_rate * 1200 / 1000, schwer = summe * 1000 / 1200 >= KATSCHAEDLICH;
    dt_set(f, DT_AUS, summe >= grenz && summe);
    for (int c = 0; c < n; c++) {
        int viel = e->seq && x->aus_n[c] * 2 > summe && summe >= grenz && summe;         /* ueberwiegend ein Zylinder; ohne Nockensignal nicht eindeutig */
        dt_set(f, DT_AUS1 + c, viel);
        if (viel && schwer && g->aus_cut) e->zaus |= 1u << c;                  /* bis Zuendung aus */
        x->aus_n[c] = 0;
    }
    f->sf.obd.bereit |= 1;
    x->warm |= 0x80;
    if (schwer) x->warm |= 0x40; else x->warm &= ~0x40;                        /* Leuchte blinkt */
    x->seg_ges = 0;
}

/* ---- Katalysator: Wunsch-Lambda im Rechteck anregen, die Sonde dahinter darf kaum folgen. Einmal je Fahrt. */
void diag_kat(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    if (!g->kat_on || !g->nk_on || !g->lam_ctl || !g->kat_stim || x->kat_fertig) { x->kat_dir = 0; return; }
    int bereit = x->lief && e->run_ms > 180000 && f->s.clt_c >= 75 && f->nk.b[0].ready && f->lam.b[0].ready && ruhig(e) && (!f->io.f.sfo[SO_TEV] || x->tev_zu)
              && e->rpm > 1500 && e->rpm < 3500 && ec_load(g, &f->s) >= 25 && !e->lam_halt && !x->bt && x->lt_st != LT_LAEUFT;
    if (!bereit) { x->kat_dir = 0; x->kat_n = 0; x->kat_t = 0; return; }
    if (!x->kat_dir) { x->kat_dir = 1; x->kat_sum[0] = x->kat_sum[1] = 0; }
    int nk = g->nk_on > 1 ? 2 : 1;
    if (!x->kat_t) for (int b = 0; b < nk; b++) { x->kat_lo[b] = 65535; x->kat_hi[b] = 0; }
    for (int b = 0; b < nk; b++) {
        unsigned m = f->nk.b[b].mv;
        if (m < x->kat_lo[b]) x->kat_lo[b] = m;
        if (m > x->kat_hi[b]) x->kat_hi[b] = m;
    }
    x->kat_t++;
    if (x->kat_t == 100) x->kat_dir = 2;                                       /* 1 s fett, 1 s mager */
    if (x->kat_t < 200) return;
    x->kat_t = 0; x->kat_dir = 1;
    if (++x->kat_n <= 2) return;                                               /* erste beiden Perioden einschwingen */
    for (int b = 0; b < nk; b++) x->kat_sum[b] += x->kat_hi[b] - x->kat_lo[b];
    if (x->kat_n < 12) return;
    for (int b = 0; b < nk; b++) {
        x->kat_mv[b] = x->kat_sum[b] / 10;
        dt_set(f, DT_KAT1 + b, x->kat_mv[b] > g->kat_mv);
    }
    x->kat_fertig = 1; x->kat_dir = 0; f->sf.obd.bereit |= 2;
}

/* ---- Vertauschte Lambdasonden: Bank 1 kurz fetter und Bank 2 um denselben Betrag magerer, dann umgekehrt, drei Perioden.
 * Jede Sonde muss ihrer eigenen Bank folgen. Der Lambdaregler steht dabei. Aendern sich Drehzahl, Last, Gemisch, Klopfen
 * oder Aussetzer, wird sofort abgebrochen und fruehestens nach 10 s neu begonnen, hoechstens dreimal. Einmal je Fahrt. */
#define LT_RUHE 100                      /* 1 s Vorlauf bei stehendem Regler */
int diag_getauscht(const fw_t *f)
{
    const serie_t *x = &f->sf;
    return f->e.cfg->lt_on && x->lt_st != LT_GUT && (x->lt_st == LT_TAUSCH || x->obd.st[DT_TAUSCH]);
}

void diag_tausch(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    if (!g->lt_on || !x->lief || f->lam.n < 2 || g->lam_src == LQ_SPRUNG) { x->lt_dir = 0; x->lt_st = LT_WARTET; x->lt_t = x->lt_vers = 0; return; }
    if (x->lt_st > LT_LAEUFT) return;                                          /* fertig bis zum naechsten Start */
    int last = ec_load(g, &f->s);
    const lam_bank_t *l = f->lam.b;
    int darf = e->run_ms > 60000 && f->s.clt_c >= 70 && !f->fault && l[0].ready && l[1].ready && ruhig(e) && !e->prot && !f->inhibit
             && e->rpm > 1200 && e->rpm < 3500 && last >= 20 && last <= 70 && x->tev_zu && !x->sl_v && !x->fett_t && !x->kh && !x->bt && !x->kat_dir;
    for (int b = 0; b < 2; b++) if (l[b].lambda < 650 || l[b].lambda > 1600) darf = 0;
    if (x->lt_st == LT_WARTET) {
        if (x->lt_t) { x->lt_t--; return; }
        if (!darf) return;
        x->lt_st = LT_LAEUFT; x->lt_n = x->lt_ok = x->lt_sw = 0; x->lt_dir = 0;
        x->lt_n0 = e->rpm; x->lt_last = last; x->lt_aus = x->aus_sum; x->lt_kn = f->knk.knocks;
        x->lt_ref[0] = l[0].lambda; x->lt_ref[1] = l[1].lambda;
    }
    int dn = (int)e->rpm - x->lt_n0, dl = last - x->lt_last, zu = g->lt_amp * 10 + 100;
    if (dn > 200 || dn < -200 || dl > 8 || dl < -8 || x->aus_sum != x->lt_aus || f->knk.knocks != x->lt_kn) darf = 0;
    for (int b = 0; b < 2; b++) { int d = (int)l[b].lambda - x->lt_ref[b]; if (d > zu || d < -zu) darf = 0; }
    if (!darf) {                                                               /* Abbruch: Eingriff sofort weg */
        x->lt_dir = 0; x->lt_t = 1000; x->lt_st = ++x->lt_vers >= 3 ? LT_UNKLAR : LT_WARTET;
        return;
    }
    fw_atem();
    x->lt_t++;
    if (!x->lt_dir) {                                                          /* Vorlauf: Regler steht, Werte muessen ruhen */
        if (x->lt_t < LT_RUHE) return;
        x->lt_dir = 1; x->lt_t = 0; x->lt_sum[0] = x->lt_sum[1] = 0;
        return;
    }
    unsigned halb = g->lt_ds * 10u, ab = halb - halb / 3;                      /* nur das letzte Drittel zaehlt */
    if (x->lt_t > ab) for (int b = 0; b < 2; b++) x->lt_sum[b] += l[b].lambda;
    if (x->lt_t < halb) return;
    for (int b = 0; b < 2; b++) {
        int m = x->lt_sum[b] / (int)(halb - ab);
        if (x->lt_dir > 0) x->lt_a[b] = m; else x->lt_d[b] = x->lt_a[b] - m;   /* Lambda bei "Bank 1 fett" minus Gegenprobe */
        x->lt_sum[b] = 0;
    }
    x->lt_t = 0;
    if (x->lt_dir < 0) {                                                       /* erwartet ist die doppelte Schwelle */
        int s = g->lt_amp * 10;
        if (x->lt_d[0] < -s && x->lt_d[1] > s) x->lt_ok++;
        if (x->lt_d[0] > s && x->lt_d[1] < -s) x->lt_sw++;
    }
    x->lt_dir = -x->lt_dir;
    if (++x->lt_n < 6) return;
    x->lt_dir = 0;
    if (x->lt_sw == 3) {                                                       /* gelernt wurde ueber Kreuz: verwerfen */
        x->lt_st = LT_TAUSCH; dt_set(f, DT_TAUSCH, 1);
        for (int b = 0; b < 2; b++) x->ad.mul[b] = x->ad.add[b] = 0;
        x->nv_ad = 1;
    } else if (x->lt_ok == 3) { x->lt_st = LT_GUT; dt_set(f, DT_TAUSCH, 0); }
    else { x->lt_t = 1000; x->lt_st = ++x->lt_vers >= 3 ? LT_UNKLAR : LT_WARTET; }
}

/* Bedingung muss n Zehntelsekunden gelten; Fehler bleibt bis Zuendung aus */
static void pruef(fw_t *f, int i, int dt, int schlecht, int n)
{
    uint8_t *t = &f->sf.t[i];
    if (!schlecht) { *t = 0; return; }
    if (*t < n) (*t)++; else dt_set(f, dt, 1);
}

void diag_plausi(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    unsigned d = g->diag, schritt = x->n40 % 10;
    int run = x->lief && e->run_ms > 3000, last = ec_load(g, &f->s);
    dt_set(f, DT_DKWACHE, f->etc.wache);
    if (g->wfs_on && f->e.sperre && e->rpm) dt_set(f, DT_WFS, 1);
    if (!f->io.on) { x->clt_alt = f->s.clt_c; x->warm_t = 0; x->verl = e->sync_losses; e->zaus = 0; x->kat_fertig = 0; x->br_n = x->bt_n = x->ku_n = x->gang_n = 0; return; }
    /* Schalter: Pegelwechsel zaehlen, Ruhelage egal */
    unsigned p = (RD(SW_BLS_REG) >> 15) | (RD(SW_BTS_REG) >> 15) << 1 | ((RD(MPIO_DR) & MPIO_CLUTCH) != 0) << 2;
    unsigned w = (p ^ x->t[13]) & 7;
    x->t[13] = p;
    if (w & 1 && x->br_n < 200) x->br_n++;
    if (w & 2 && x->bt_n < 200) x->bt_n++;
    if (w & 4) x->ku_n = 1;
    if (e->gear && e->gear != x->gang_alt) { x->gang_alt = e->gear; if (x->gang_n < 200) x->gang_n++; }
    fw_atem();
    switch (schritt) {
    case 0:
        if (d & DG_BREMSE) dt_set(f, DT_BREMSE, (x->br_n >= 12 && !x->bt_n) || (x->bt_n >= 12 && !x->br_n));
        if (d & DG_KUPPL) dt_set(f, DT_KUPPL, x->gang_n >= 12 && !x->ku_n);
        break;
    case 1:
        if (d & DG_VSS) pruef(f, 0, DT_VSS, run && (!f->s.vss_ok || (g->fq_use == FQ_VSS && !f->s.vss)) && e->rpm > 2500 && last > 50, 200);
        break;
    case 2:
        if (d & DG_CAN) {
            int fehlt = 0;
            for (int i = 0; i < CAN_NFRAME; i++)
                if (g->canf[i].dir == CAN_RX && g->canf[i].ms && g->can_on[g->canf[i].bus & 1] && !(f->can.rx_ok >> i & 1)) fehlt = 1;
            pruef(f, 1, DT_CAN, fehlt && f->s.vbat_mv > 10000, 50);
        }
        break;
    case 3:
        if (d & DG_GEMISCH)
            for (int b = 0; b < f->lam.n; b++) {
                int c = f->lam.b[b].corr / 1000, m = g->lam_limit_pct * 10 - 2;
                pruef(f, 2 + b, DT_GEM1 + b, run && f->lam.b[b].ready && g->lam_ctl && (c >= m || c <= -m || x->ad.mul[b] >= g->la_max * 100 || x->ad.mul[b] <= -g->la_max * 100), 150);
            }
        break;
    case 4:
        if (d & DG_LL) { int u = (int)f->io.f.ll_soll - e->rpm; pruef(f, 4, DT_LL, run && f->io.f.ll_aktiv && g->idle_mode && (u > 200 || u < -200), 100); }
        break;
    case 5:
        if (d & DG_GEBER) {
            pruef(f, 5, DT_NOCKE, run && g->cam_on && e->sync == SYNC_FULL && !e->cam_ok, 50);
            dt_set(f, DT_KURBEL, e->sync_losses - x->verl >= 5);
        }
        break;
    case 6:
        if (d & DG_LAST && g->load_mode == LM_HFM && !f->hfm_fail) {
            int soll = map_get(&g->hfm_fb, e->rpm, f->s.tps_pct);
            pruef(f, 6, DT_LAST, run && e->rpm > 1500 && f->s.tps_pct > 10 && (last * 2 < soll || last > soll * 2), 100);
        }
        break;
    case 7:
        if (d & DG_GEN) pruef(f, 7, DT_GEN, run && e->rpm > 1500 && ((!(f->fault & (1 << AD_VBAT)) && (f->s.vbat_mv < 12500 || f->s.vbat_mv > 15500))
                                                                     || (g->bsd_on && (!(f->bus.st & BST_GEN) || f->bus.st & BST_FEHL))), 100);
#if FEAT_ENDST_DIAG
        if (d & DG_ENDST) pruef(f, 9, DT_ENDST, (f->io.es_fehl & f->io.o.spi_m) != 0, 10);
#endif
        break;
    case 8:
        if (d & DG_KUEHL) {                                                    /* je 0,1 s */
            int c = f->s.clt_c, s = c - x->clt_alt;
            if (!(f->fault & (1 << AD_CLT)) && (s > 20 || s < -20)) dt_set(f, DT_CLTSPR, 1);
            if (run && e->rpm > 1200 && x->warm_t < 60000) x->warm_t++;
            if (g->wd_s10 && x->warm_t >= g->wd_s10 * 100u) { dt_set(f, DT_THERMO, c < g->wd_clt); x->obd.bereit |= 4; }
        }
        x->clt_alt = f->s.clt_c;
        break;
    case 9:
        /* Sekundaerluft: bei laufender Pumpe muss die Vorkatsonde deutlich mager zeigen */
        if (d & DG_SL && x->sl && f->lam.b[0].ready) { pruef(f, 8, DT_SL, f->lam.b[0].lambda < 1100, 50); x->obd.bereit |= 8; }
        /* Tankentlueftung: oeffnet sie weit, muss sich Gemisch oder Leerlauf ruehren; achtmal nichts = Fehler */
        if (d & DG_TEV) {
            if (!x->tev) { if (x->tev_l) x->tev_l = 0; x->tev_c = f->lam.b[0].corr / 1000; }
            else if (x->tev > 300 && !x->tev_l && f->lam.b[0].ready) {
                int c = f->lam.b[0].corr / 1000 - x->tev_c;
                x->tev_l = 1;
                if (c < 5 && c > -5) { if (++x->tev_n >= 8) dt_set(f, DT_TEV, 1); } else { x->tev_n = 0; dt_set(f, DT_TEV, 0); }
                x->obd.bereit |= 16;
            }
        }
        /* Warmlauf fuer die Alterung: 22 Grad waermer als beim Start und ueber 70 Grad */
        if (x->lief && f->s.clt_c >= 70 && f->s.clt_c >= x->clt_start + 22) x->warm |= 2;
        if (e->run_ms > 30000) x->warm |= 1;
        break;
    }
    fw_atem();
    /* Umgebungswerte beim ersten Fehler festhalten */
    const uint32_t *a = f->prot.active;
    if (!x->obd.fr_nr && !schritt && (a[0] | a[1])) {
        int i = a[0] ? 31 - __builtin_clz(a[0] & -a[0]) : 63 - __builtin_clz(a[1] & -a[1]);
        obd_t *o = &x->obd;
        o->fr_nr = i + 1; o->fr_rpm = e->rpm / 50; o->fr_last = last > 255 ? 255 : last; o->fr_clt = grenze(f->s.clt_c + 40, 0, 255);
        o->fr_kmh = f->s.vss_ok ? grenze(f->s.vss, 0, 255) : 0; o->fr_lam = f->lam.b[0].lambda / 10;
        x->nv_obd = 1;
    }
}

/* Fahrzyklus zu Ende: Fehler bestaetigen, heilen, altern */
void diag_zyklus(fw_t *f)
{
    serie_t *x = &f->sf;
    prot_t *p = &f->prot;
    if (x->warm & 1) {
        int neu = 0;
        for (int i = 0; i < NDTC && i < NOBD; i++) {
            uint8_t *s = &x->obd.st[i], alt = *s;
            if (p->gesehen[i >> 5] >> (i & 31) & 1) *s = *s == 1 || (*s >= 2 && *s <= 4) ? 2 : *s >= 5 ? 2 : 1;
            else if (*s == 1) *s = 0;
            else if (*s >= 2 && *s < 5) (*s)++;                                /* drei gute Zyklen: Leuchte aus */
            else if (*s >= 5 && (x->warm & 2)) { if (++*s > 45) *s = 0; }
            neu |= *s != alt;
        }
        if (neu) x->nv_obd = 1;
    }
    p->gesehen[0] = p->gesehen[1] = 0;
    /* nur die hier gesetzten Fehler: die uebrigen fuehrt protect.c */
    p->active[0] &= (1u << DT_AUS1) - 1; p->active[1] = 0;
    x->warm = 0; x->tev_n = 0;
    for (int i = 0; i < 13; i++) x->t[i] = 0;
}

/* alle 10 ms */
void diag_mil(fw_t *f)
{
    serie_t *x = &f->sf;
    const cfg_t *g = f->e.cfg;
    unsigned i = x->n40;                                                       /* je Aufruf ein Fehler, nach 1 s herum */
    if (i < NDTC) { if ((g->mil_maske[i >> 5] >> (i & 31) & 1) && x->obd.st[i] >= 2 && x->obd.st[i] <= 4) x->mil_n = 1; }
    else if (i == NDTC) { x->mil_st = x->mil_n; x->mil_n = 0; }
    x->mil = !f->io.on ? 0 : !f->e.rpm ? 1                                     /* Lampentest */
           : (x->warm & 0x40) && (g->mil_maske[0] >> DT_AUS & 1) ? x->n40 < 50 : x->mil_st;
}

void obd_loeschen(fw_t *f)
{
    uint8_t *p = (uint8_t *)&f->sf.obd;
    for (unsigned i = 0; i < sizeof(obd_t); i++) p[i] = 0;
    f->sf.nv_obd = 1; f->e.zaus = 0; f->sf.kat_fertig = 0; f->sf.warm &= ~0x40;
    f->prot.active[0] &= (1u << DT_AUS1) - 1; f->prot.active[1] = 0;
    f->prot.gesehen[0] = f->prot.gesehen[1] = 0;
}
