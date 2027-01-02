#include <stddef.h>
#include "kline.h"

#define SR_TDRE 0x0100
#define SR_TC   0x0080
#define SR_RDRF 0x0040
#define SR_ERR  0x000F                 /* Ueberlauf, Stoerung, Rahmen, Paritaet */
#define CR1     0x060C                 /* 9 Bit mit gerader Paritaet, Sender und Empfaenger ein */

/* Im Lauf verstellbar. Alles andere (Geberrad, Zylinder, Pinbelegung, Polaritaet, Frequenzen)
 * gilt ab dem Start und laesst sich nur mit neuem Flashen aendern. */
#define F(a)    { offsetof(cfg_t, a), sizeof ((cfg_t *)0)->a }
#define R(a, b) { offsetof(cfg_t, a), offsetof(cfg_t, b) + sizeof ((cfg_t *)0)->b - offsetof(cfg_t, a) }
static const struct { uint16_t off, len; } writable[] = {
    F(tooth0_btdc), F(load_mode), R(hfm_ncyl, hfm_fb), R(fix_on, adv), R(tps_adc0, iat_ntc), F(fp_prime_ms), F(fp_duty),
    F(boost_tps_min), F(boost_duty_max), R(boost_cut_kpa, boost_base), R(idle_mode, idle_mode),
    R(idle_duty, idle_max), R(fan_on_c, fan_off_c), R(fan_duty, fan_fail), F(shift_rpm),
    R(etc_max_duty, etc_max_tps), R(tps2_adc0, etc_d),
    F(lam_ctl), R(lam_ri_ofs, lam_curve), R(knk_freq, knk_fail), R(cam_angle, inj_seq_angle),
    R(vvt_hold, vvt_map_ex), R(canf, cans), R(rev_cut, pit_window),
    R(sw_map, als_egt_max),
    R(th_gain, th_target), R(sw_aux, wf_tau),
    R(iat_adv, lean_rpm), R(oilp_kpa0, prot_rpm),
    R(inj_flow, lam_fuel), R(tq_on, tq_map), F(nk_ctl), R(nk_pre_s, nk_target_mv), R(tq_up_on, tq_up_tps), R(tq_eta, tq_lam),
    R(gpo, tacho_ppr),
    F(sw_neu), R(tev_max, tev_kf), R(sl_last, kh_clt_max), R(ac_gas, ac_rpm_max), F(eb_ein), R(kk_inv, ll_lern),
    R(gra_on, kat_mv), R(diag, wd_clt), R(mil_maske, zyl_zw), R(last2_mix, ve2), R(lam_v0, lam_v5), F(fq_ppkm), R(vvt_mehr, led_n), R(sm_on, rm_reserve), F(tq_up_nm), R(knk_kf, ron_tank_ds), R(gear_rpm78, rev_gang78), F(tq_adv_on), F(tq_adv_kf), F(tq_up_lim),
};

static int may_write(unsigned off, unsigned n)
{
    for (unsigned i = 0; i < sizeof writable / sizeof *writable; i++)
        if (off >= writable[i].off && off + n <= (unsigned)writable[i].off + writable[i].len) return 1;
    return 0;
}

/* E-Gas-Werte und Poti-Endwerte nur bei stehendem Motor aendern */
static int etc_field(unsigned off)
{
    return (off >= offsetof(cfg_t, etc_on) && off < offsetof(cfg_t, lam_on)) ||
           (off >= offsetof(cfg_t, tps_adc0) && off < offsetof(cfg_t, map_kpa0));
}

/* Grenzen, deren Verletzung Spulen, Motor oder Schutzfunktionen gefaehrdet. Eine Zeile je Feld bzw. Feldgruppe
 * gleicher Groesse: alle n Elemente muessen in lo..hi liegen. */
#define P_SIGN 0x80
typedef struct { uint16_t off; uint8_t art, n; uint16_t lo, hi; } grenze_t;       /* art: Byte je Element, P_SIGN */
#define CF(a)      (((cfg_t *)0)->a)
#define W(a, e, lo, hi) { offsetof(cfg_t, a), sizeof CF(e) | ((__typeof__(CF(e)))-1 < 0 ? P_SIGN : 0), \
                          sizeof CF(a) / sizeof CF(e), (uint16_t)(lo), (uint16_t)(hi) }
#define E(a, lo, hi)   W(a, a, lo, hi)                   /* Einzelwert */
#define Y(a, lo, hi)   W(a.y, a.y[0], lo, hi)            /* Kennlinie */
#define M8(a, hi)      W(a.v, a.v[0][0], 0, hi)          /* kleines Kennfeld */
#define M(a, hi)       W(a.v, a.v[0][0], 0, hi)          /* Kennfeld */
/* Zuendkennfeld -30..60 Grad in 0,5 Grad, Zellen mit Vorzeichen; zwei Zeilen, weil n nur bis 255 reicht */
#define ZH(a, z)      { offsetof(cfg_t, a.v) + (z) * ZN, 1 | P_SIGN, ZN * ZL / 2, (uint16_t)-60, 120 }
#define ZW(a)         ZH(a, 0), ZH(a, ZL / 2)
#define U 0xFFFF
#define S 32767
static const grenze_t grenzen[] = {
    E(dwell_max_us, 0, 8000), E(rev_limit, 1000, 10000), E(tooth0_btdc, 0, REV_ANG - 1), E(req_fuel_us, 0, 40000),
    E(load_mode, 0, LM_HFM), E(fix_on, 0, 1), E(fix_adv, -100, 400), E(crank_adv, -100, 400), Y(adv_clt, -300, 300), ZW(adv),
    E(idle_mode, 0, 1), E(idle_max, 0, 100), E(boost_duty_max, 0, 100), E(etc_max_duty, 0, 100), E(etc_hold_duty, 0, 60),
    E(etc_idle_pct, 0, 40), E(etc_max_tps, 0, 100), E(etc_limp_rpm, 1000, 4000), W(etc_pedal.y[0], etc_pedal.y[0], 0, 0),
    E(lam_ctl, 0, 1), E(lam_limit_pct, 0, 25), E(lam_pre_s, 5, 120), E(lam_ri_target, 60, 200), E(lam_ri_ready, 0, 400),
    E(knk_max, 0, 150), E(knk_fail, 0, 150), E(knk_step, 1, 50), E(knk_recover, 1, 255), E(knk_freq, 0, 63),
    E(cam_on, 0, 1), E(cam_win, 0, 1500), E(cam_angle, 0, 2 * REV_ANG - 1), E(inj_seq_angle, 0, 2 * REV_ANG - 1),
    E(vvt_kp, 0, 50), E(vvt_ki, 0, 50), E(vvt_max, 0, 95), Y(vvt_hold, 0, 700), M(vvt_map_in, 80), M(vvt_map_ex, 80),
    E(knk_start, 0, S), E(knk_len, 100, 600), E(air_ref_mg, 100, 2500), E(hfm_ncyl, 0, 16), E(hfm_raw_min, 5, U),
    E(hfm_raw_max, 0, 1020), E(hfm_limp_rpm, 1000, 4000),
    E(rev_cut, CUT_FUEL, CUT_FUEL | CUT_SPARK), E(lc_cut, CUT_FUEL, CUT_FUEL | CUT_SPARK),
    E(fs_cut, CUT_FUEL, CUT_FUEL | CUT_SPARK), E(pit_cut, CUT_FUEL, CUT_FUEL | CUT_SPARK),
    E(lc_rpm, 1000, 10000), E(pit_rpm, 1000, 10000), E(lc_enrich, 0, 50), E(lc_adv, -200, 400), E(fs_adv, -200, 400),
    E(rev_window, 0, 2000), E(lc_window, 0, 2000), E(fs_window, 0, 2000), E(pit_window, 0, 2000), E(fs_drop, 0, 3000),
    E(lean_on, 0, 1), E(oilp_src, 0, PS_CAN), E(oilt_src, 0, PS_CAN), E(oilp_act, 0, 2), E(baro_on, 0, 1),
    E(warn_out, 0, OUT_N - 1), E(tacho_out, 0, OUT_X4_17), E(tacho_ppr, 0, 6),
    E(sys_fix, 0, 1), E(lam_fuel, 0, 1), E(tq_on, 0, 2), E(tq_req, 0, TQ_NM), E(tq_cut, 0, 2), E(tq_adv_on, 0, 1), E(nk_ctl, 0, 1),
    E(tq_max_nm, 0, 2000), E(tq_ret_max, 0, 400), E(tq_max_ms, 0, 5000), E(tq_up_on, 0, 2), E(tq_up_pedal, 0, 100),
    E(tq_up_max_ms, 0, 1500), Y(tq_up_tps, 0, 40), Y(tq_up_lim, 0, 250), E(nk_limit, 0, 60), E(nk_heat_mv, 0, 12000), E(nk_target_mv, 0, 900),
    Y(iat_adv, -300, 0), E(gear_tol, 0, 20), E(map2_boost, 0, 150), E(ff_boost, 0, 150), W(boost_gear, boost_gear[0], 0, 150),
    ZW(adv2), W(lam_map.v, lam_map.v[0][0], 100, 255), E(tc_on, 0, 1), E(tc_front, 0, 1), E(tc_ret_max, 0, 250), E(tc_cut_max, 0, 90), E(ff_src, 0, FF_AN2),
    E(ff_sub, 0, 100), Y(ff_fac, 90, 180), Y(ff_adv, 0, 80), Y(ff_crank, 0, 150), Y(ff_wue, 0, 80),
    E(als_tps, 0, 20), E(als_cut, 0, 80), E(als_enrich, 0, 50), E(als_air, 0, 100), E(als_rpm_max, 0, 8000),
    E(als_max_ms, 100, 10000), E(als_pause_ms, 1000, U), E(als_adv, -350, 400), E(als_egt_max, 0, 1100),
    E(tev_max, 0, 100), E(sl_fett, 0, 30), E(kh_zw, 0, 250), E(kh_n10, 0, 60), E(ac_n10, 0, 60), E(ac_luft, 0, 50), E(ac_luefter, 0, 100),
    E(st_on, 0, 2), E(st_kuppl, 0, 3), E(st_max_s, 0, 30), E(st_rpm, 300, 1000), E(wfs_on, 0, 1),
    E(ll_ub_n10, 0, 60), E(ll_fahr_n10, 0, 60), E(ll_zw_max, 0, 150), E(ll_res, 0, 150), E(ll_res_luft, 0, 50), E(ll_dash, 0, 50), E(ll_lern, 0, 1),
    E(gra_on, 0, 1), E(gra_vmin, 20, 255), E(gra_max, 0, 100), E(mf_on, 0, 1), E(mf_kp, 0, 50), E(mf_ki, 0, 100), E(mf_max, 0, 120),
    M8(mf_pedal, 120), M8(mf_dk, 100), E(mon_on, 0, 1), E(mon_tol, 5, 100), E(mon_ds, 1, 25), E(la_on, 0, 1), E(la_max, 0, 25),
    E(kal_on, 0, 2), E(kal_max, 0, 150), E(dk_lern, 0, 1), E(aus_on, 0, 1), E(aus_rate, 0, 200), E(aus_cut, 0, 1), E(kat_on, 0, 1), E(kat_stim, 0, 50),
    E(bt_on, 0, 1), E(ar_max, 0, 100), E(ls_ret, 0, 200), E(schub_fett, 0, 30), E(mz_n, 0, 3), E(mz_rpm, 0, 2000),
    W(zyl_ti, zyl_ti[0], -40, 40), W(zyl_zw, zyl_zw[0], -100, 50), W(last2_mix.y, last2_mix.y[0], 0, 100), E(vvt_mehr, 0, 1), E(lam_src, 0, LQ_N - 1),
    E(th_gain, 0, 50), E(th_max, 0, 100), E(th_fail, 0, 100), E(wf_on, 0, 1), E(bsd_on, 0, 1), E(bsd_lr, 0, 3), E(mfl_on, 0, 1), E(ol_on, 0, 2), E(sm_on, 0, SM_FUEHRT), E(sm_abgl, 0, 50), E(sm_vol, 100, 5000), Y(sm_area, 0, 20000), E(ll_cs_n10, 0, 150), E(ll_cs_s, 0, 60), E(ll_cs_vss, 0, 50), E(lt_on, 0, 1), E(lt_amp, 2, 6), E(lt_ds, 5, 30), E(tev_iat, -40, 60), E(aus_tank_ch, 0, CH_EXT + CAN_NEXT), E(aus_tank_min, 0, 255), E(swe_on, 0, 1), E(swe_n, 1, 100), E(sm_ruhe, 0, 1), W(bsd_ug.y, bsd_ug.y[0], 106, 160), Y(th_target, 60, 120), Y(wf_x, 0, 70), Y(wf_tau, 1, S),
    E(rm_nmax, 1500, 8000), E(rm_on, 0, 3), E(rm_trig, 1, 3), E(rm_gaenge, 0, 127), E(rm_zu, 5, 100), E(rm_tipp, 50, 250),
    E(rm_t_tipp, 5, 100), E(rm_t_kuppl, 20, 250), E(rm_t_max, 20, 200), E(rm_t_bremse, 0, 100), E(rm_t_pruef, 20, 100), E(rm_t_nach, 0, 50),
    E(rm_t_vor, 0, 50), E(rm_n_pruef, 5, 50), E(rm_vmin, 10, 100), E(rm_vmax, 50, 250), E(rm_nmin, 50, 200), E(rm_clt, 0, 90),
    E(rm_band, 50, 255), E(rm_ueber, 50, 255), E(rm_nm, 0, 80), E(rm_halt, 0, 20), E(rm_reserve, 0, 30), E(zyl_paar, 0, 1), E(tq_up_nm, 0, 250),
    E(knk_kf, 0, 1), E(knk_win, 0, 1), W(knk_zyl, knk_zyl[0], -30, 100), Y(knk_win_a, 0, 600), E(knk_dyn_last, 0, 100), E(knk_dyn_tps, 0, 100),
    E(knk_nachf, 0, 32), E(kal_zyl, 0, 100), E(ron_on, 0, 2), E(ron_start, 0, 200), E(ron_last, 0, 200),
    E(knk_gp, 0, 1), E(gst_on, 0, 1), W(gst_zw.v, gst_zw.v[0][0], 0, 220), W(gst_iat98.y, gst_iat98.y[0], 0, 100), W(gst_iat91.y, gst_iat91.y[0], 0, 100),
    W(gst_v.y, gst_v.y[0], 0, 100), W(gst_dly.y, gst_dly.y[0], 0, 50), W(gst_act.y, gst_act.y[0], 0, 100), W(gst_wait.y, gst_wait.y[0], 0, 200),
    W(gst_inc.y, gst_inc.y[0], 0, 1000), Y(knk_dyn_n, 0, 30000), W(knk_dyn_l.y, knk_dyn_l.y[0], 0, 1000), W(knk_dyn_z.y, knk_dyn_z.y[0], 0, 100),
    W(gst_gas.y, gst_gas.y[0], 0, 10000), W(gst_druck.y, gst_druck.y[0], 0, 10000), E(ron_tank_l, 0, 60),
};
#undef E
#undef Y
#undef M
#undef ZW
#undef ZH
#undef M8
#undef U
#undef S
/* Kennfelder, deren Achsen steigen muessen; die beiden letzten nur, wenn die Nockenverstellung einen Ausgang hat */
static const uint16_t felder[] = { offsetof(cfg_t, ve), offsetof(cfg_t, hfm_corr), offsetof(cfg_t, hfm_fb),
                                   offsetof(cfg_t, ve2), offsetof(cfg_t, ve_ruhe), offsetof(cfg_t, vvt_map_in), offsetof(cfg_t, vvt_map_ex) };

static int rising(const uint16_t *a, int n)
{
    for (int i = 1; i < n; i++) if (a[i] < a[i-1]) return 0;
    return 1;
}

/* Die Pruefung laeuft auch bei drehendem Motor und dauert laenger als ein Zahn. Steht dabei eine Flanke an, wird
 * kurz der alte Stand zurueckgetauscht: Zuendung und Einspritzung sehen nie einen ungeprueften Wert. */
typedef struct { uint8_t *cal, *alt; unsigned n; } tausch_t;
typedef struct __attribute__((packed, may_alias)) { uint32_t w; } wort_t;
IM_RAM static void tauschen(const tausch_t *t)
{
    uint8_t *a = t->cal, *b = t->alt;
    unsigned n = t->n;
    for (; n >= 4; n -= 4, a += 4, b += 4) { uint32_t x = ((wort_t *)a)->w; ((wort_t *)a)->w = ((wort_t *)b)->w; ((wort_t *)b)->w = x; }
    for (; n; n--, a++, b++) { uint8_t x = *a; *a = *b; *b = x; }
}
static void pause(const tausch_t *t)
{
    if (!t || !fw_flanke()) return;
    tauschen(t); fw_atem(); tauschen(t);
}

static int plausible(const cfg_t *g, const tausch_t *t)
{
    const uint8_t *b = (const uint8_t *)g;
    for (const grenze_t *p = grenzen; p < grenzen + sizeof grenzen / sizeof *grenzen; p++) {
        const uint8_t *q = b + p->off;
        pause(t);
        for (int i = 0; i < p->n; i++) {
            int32_t x = p->art == 1 ? q[i] : p->art == (1 | P_SIGN) ? (int8_t)q[i] : ((const uint16_t *)q)[i], lo = p->lo, hi = p->hi;
            if (p->art & P_SIGN) { x = (int16_t)x; lo = (int16_t)lo; hi = (int16_t)hi; }
            if (x < lo || x > hi) return 0;
            if ((i & 7) == 7) pause(t);
        }
    }
    for (unsigned i = 0; i < sizeof felder / sizeof *felder; i++) {
        const map_t *m = (const map_t *)(b + felder[i]);
        pause(t);
        if (m == &g->vvt_map_in ? !g->vvt_out[0] : m == &g->vvt_map_ex && !g->vvt_out[1]) continue;     /* nur mit Ausgang pruefen */
        if (!rising(m->rpm, NT)) return 0;
        pause(t);
        if (!rising(m->load, NT)) return 0;
    }
    for (const zmap_t *m = &g->adv;; m = &g->adv2) {
        pause(t);
        if (!rising(m->rpm, ZN) || !rising(m->load, ZL)) return 0;
        if (m == &g->adv2) break;
    }
    if (g->dwell_min_us > g->dwell_max_us || g->idle_min > g->idle_max || g->vvt_min > g->vvt_max || g->lam_ri_ready < g->lam_ri_target
        || g->knk_start + g->knk_len > 900 || g->hfm_raw_min >= g->hfm_raw_max) return 0;
    if (g->boost_out && (!g->boost_cut_kpa || g->boost_cut_kpa + 5 > g->map_kpa1023)) return 0;
    if (g->map2_rev && (g->map2_rev < 1000 || g->map2_rev > 10000)) return 0;
    if (g->inj_flow && (g->inj_flow < 50 || g->inj_flow > 3000 || g->stoich < 500 || g->stoich > 1800 ||
                        g->fuel_dens < 500 || g->fuel_dens > 1000 || g->disp_ccm < 50 || g->disp_ccm > 8000)) return 0;
    if (g->tq_up_on && (g->tq_up_rpm_min < 900 || g->tq_up_rpm_max > 9000)) return 0;
    pause(t);
    for (const canf_t *f = g->canf; f < g->canf + CAN_NFRAME; f++)
        if (f->bus > 1 || f->dir > CAN_RX || f->dlc > 8 || (f->dir == CAN_TX && f->ms && f->ms < 5)) return 0;
    pause(t);
    for (int i = 0; i < CAN_NSIG; i++) {
        const cans_t *s = &g->cans[i];
        if (s->frame >= CAN_NFRAME || s->fmt > CF_R12H || s->pos > (s->fmt == CF_BIT ? 63 : 7)) return 0;
        if ((i & 7) == 7) pause(t);
    }
    for (int k = 0; k < 9; k++) {
        const kf_t *m = k == 0 ? &g->tev_kf : k == 1 ? &g->mf_pedal : k == 2 ? &g->mf_dk : k == 3 ? &g->bt_kf : k == 4 ? &g->lam_map : k == 5 ? &g->crank_kf : k == 6 ? &g->wue_kf : k == 7 ? &g->knk_thr_kf : &g->gst_zw;
        for (int i = 1; i < 8; i++) if (m->rpm[i] < m->rpm[i-1] || m->load[i] < m->load[i-1]) return 0;
        pause(t);
    }
    /* Klopfen: eine Schwelle unter 110 % des Grundpegels meldet dauernd Klopfen */
    if (g->knk_kf) for (int i = 0; i < 64; i++) if (g->knk_thr_kf.v[i / 8][i % 8] < 55) return 0;
    if (g->knk_win) for (int i = 0; i < 8; i++) if (g->knk_win_l.y[i] < 100 || g->knk_win_l.y[i] > 700) return 0;
    if (g->knk_gp && (!g->knk_gp_n || !g->knk_gp_dyn)) return 0;          /* der Grundpegel wuerde nie folgen */
    if (g->sw_ron.src >= SW_N || g->sw_ron.inv > 1 || g->sw_ron.arg > 15) return 0;
    if (g->sl_last && !g->sl_rpm) return 0;
    if (g->sm_on && g->load_mode != LM_HFM) return 0;
    for (int i = 0; i < NSW2; i++) if (g->sw_neu[i].src >= SW_N || g->sw_neu[i].inv > 1 || g->sw_neu[i].arg > 15) return 0;
    const sw_t *w[NSW] = { &g->sw_lc, &g->sw_pit, &g->sw_fs, &g->sw_map, &g->sw_tc, &g->sw_als, &g->sw_aux };
    for (int i = 0; i < NSW; i++) if (w[i]->src >= SW_N || w[i]->inv > 1 || w[i]->arg > 15) return 0;
    pause(t);
    for (const struct gpo_s *s = g->gpo; s < g->gpo + NGPO; s++) {
        if (s->out >= OUT_N || s->duty > 100 || s->adv < -300 || s->adv > 100 || s->fuel < -30 || s->fuel > 50) return 0;
        for (int k = 0; k < 4; k++) if (s->dy[k] > 100 || (k && s->dx[k] < s->dx[k-1])) return 0;
        pause(t);
    }
    return 1;
}

#ifdef SIMULATE
/* Fuer die Build-Absicherung am Host: prueft eine fertige Konfiguration gegen genau die Grenzen des Steuergeraets. */
int kl_plausibel(const cfg_t *g) { return plausible(g, 0); }
#endif

/* HFM-Kennlinie nur bei stehendem Motor: sie wird in mehreren Bloecken geschrieben */
static int hfm_field(unsigned off, unsigned n)
{ return off < offsetof(cfg_t, hfm_corr) && off + n > offsetof(cfg_t, hfm_curve); }

/* 38400 Baud 8E1 wie bisher, fuer OBD 10400 Baud 8N1 */
void kl_baud(int obd)
{
    unsigned b = obd ? 10400u : KL_BAUD;
    WR(SCC1R1, 0);
    WR(SCC1R0, 0x4000 | ((40000000u / 32u + b / 2) / b));       /* Bit 14 wie im Original */
    WR(SCC1R1, obd ? 0x000C : CR1);
}

#if FEAT_BMW_DIAG
/* SID 10: Baudumschaltung auf dieser Leitung (8E1 bleibt), wie beim Original dokumentiert
 * (B8 12 F1 LEN 10 81 <ID> [3 Byte Baud bei ID 6]).
 * Keine Rueckkehr von selbst: wie die Serie bleibt die Rate bis zum naechsten Umschalten oder Neustart. */
static const uint32_t kl_bauds[] = { 9600, 19200, 38400, 57600, 115200 };
static int kl_baud10(kline_t *k, const uint8_t *d, unsigned len)
{
    (void)k;
    if (len < 3 || d[1] != 0x81 || !d[2]) return 0;
    uint32_t b;
    if (d[2] <= 5) b = kl_bauds[d[2] - 1];
    else if (d[2] == 6 && len == 6) b = (uint32_t)d[3] << 16 | d[4] << 8 | d[5];
    else return 0;
    if (b < 1200 || b > 250000) return 0;
    WR(SCC1R1, 0);
    WR(SCC1R0, 0x4000 | ((40000000u / 32u + b / 2) / b));
    WR(SCC1R1, CR1);
    return 1;
}

/* SID 2C F0: frei waehlbare Messwertliste statt live_t, derselbe Dienst wie beim Original, aber mit
 * Adressen als Versatz in der eigenen Kalibrierung oder im eigenen Laufzustand statt als absolute
 * RAM-Adresse: die Adressen des Originals passen ohnehin nicht zu dieser Firmware (anderes Binden),
 * die eigenen Feldversaetze (wie bei SID 23/3D, siehe cal.py) schon. Je Eintrag 6 Byte:
 * <1 = Kalibrierung, 2 = Laufzustand> <Position ab 1> <Groesse> <Versatz 3 Byte>.
 * "2C F0 04" (3 Byte) loescht die Definition; nur eine Definition gleichzeitig. */
static int kl_dyn_def(kline_t *k, const fw_t *f, const uint8_t *d, unsigned len)
{
    if (len == 3 && d[2] == 4) { k->dyn_n = 0; return 1; }
    if (len < 8 || (len - 2) % 6) return 0;
    unsigned n = (len - 2) / 6;
    if (n > KL_DYN_N) return 0;
    unsigned sum = 0;
    for (unsigned i = 0; i < n; i++) {
        const uint8_t *e = d + 2 + 6 * i;
        if ((e[0] != 1 && e[0] != 2) || !e[1] || e[1] > KL_DYN_N) return 0;
        uint32_t off = (uint32_t)e[3] << 16 | e[4] << 8 | e[5], size = e[2];
        unsigned max = e[0] == 1 ? sizeof(cfg_t) : sizeof(fw_t);
        if (!size || off + size > max) return 0;
        sum += size;
    }
    if (sum > KL_MAX - 2) return 0;
    for (unsigned i = 0; i < n; i++) {
        const uint8_t *e = d + 2 + 6 * i;
        uint32_t off = (uint32_t)e[3] << 16 | e[4] << 8 | e[5];
        k->dyn[i].size = e[2];
        k->dyn[i].off = (uintptr_t)(e[0] == 1 ? (const uint8_t *)k->cal + off : (const uint8_t *)f + off);
    }
    k->dyn_n = n;
    return 1;
}

static unsigned kl_dyn_read(const kline_t *k, uint8_t *p)
{
    uint8_t *a = p;
    for (unsigned i = 0; i < k->dyn_n; i++) {
        const uint8_t *q = (const uint8_t *)(uintptr_t)k->dyn[i].off;
        for (unsigned j = 0; j < k->dyn[i].size; j++) *p++ = q[j];
        fw_atem();
    }
    return p - a;
}

/* Kennungen fuer die Diagnosedienste 21 und 22: eigene Platzhalter in der ueblichen Laenge, keine Daten eines Seriengeraets.
 * Ein Tester erkennt das Steuergeraet damit nicht als Seriengeraet. */
static const uint8_t kl_id_6[6]  = { 0x00, 0x01, 0x02, 0x03, 0x04, 0x05 };
static const uint8_t kl_id_21[21] = "MS45.2-PLATZHALTER-21";
static const uint8_t kl_id_36[36] = "MS45.2-PLATZHALTER-SOFTWARESTAND--36";
static const uint8_t kl_id_51[51] = "MS45.2-PLATZHALTER-KALIBRIERSTAND----------------51";
/* SID 22 (ReadDataByCommonIdentifier), Kennungen 0x2501..0x2504 und 0x2506 */
static int kl_id22(uint16_t id, const uint8_t **data, unsigned *len)
{
    switch (id) {
    case 0x2501: *data = kl_id_6 + 2;  *len = 4;  return 1;
    case 0x2502: *data = kl_id_21;     *len = 21; return 1;
    case 0x2503: *data = kl_id_36;     *len = 36; return 1;
    case 0x2504: *data = kl_id_51;     *len = 51; return 1;
    case 0x2506: *data = kl_id_6;      *len = 2;  return 1;
    default: return 0;                                             /* nicht unterstuetzt */
    }
}
/* SID 21 01: Liste von 73 Byte, hier leer (0xFF) */
static unsigned kl_id21_01(uint8_t *p)
{
    for (unsigned i = 0; i < 73; i++) p[i] = 0xFF;
    return 73;
}
#endif

IN_FLASH void kl_init(kline_t *k, cfg_t *cal, const cfg_t *ref)
{
    uint8_t *p = (uint8_t *)k;
    for (unsigned i = 0; i < sizeof *k; i++) p[i] = 0;
    k->cal = cal;
    kl_baud(0);
    sv_load(&k->sv, cal, ref, sizeof(cfg_t), KL_VERSION);
    dtc_load(&k->dtc);
    if (k->sv.status == SV_LOADED && !plausible(cal, 0)) {       /* zur Sicherheit: geflashter Stand */
        const uint8_t *q = (const uint8_t *)ref;
        for (unsigned i = 0; i < sizeof *cal; i++) ((uint8_t *)cal)[i] = q[i];
        k->sv.status = SV_STALE;
    }
}

/* Lage des niederwertigen Bytes einer 16-Bit-Zahl: MPC555 big-endian, Rechner beim Test little-endian */
#ifdef __powerpc__
#define KLEINES_BYTE 1
#else
#define KLEINES_BYTE 0
#endif
static uint8_t *put16(uint8_t *p, uint32_t v) { *p++ = v >> 8; *p++ = v; return p; }

/* Live-Block: je Eintrag die Stelle in fw_t und die Groesse; L_X = berechneter Wert aus live_x. Reihenfolge = tune.LIVE */
#define L_X 0xC000u
#define Z(a)    (uint16_t)(offsetof(fw_t, a) | (sizeof ((fw_t *)0)->a == 1 ? 0 : sizeof ((fw_t *)0)->a == 2 ? 0x4000u : 0x8000u))
#define Z2(a)   Z(a[0]), Z(a[1])
#define ZB(a, m) Z(a[0].m), Z(a[1].m)
enum { X_STAT, X_BREMSE, X_CORR1, X_CORR2, X_CAMN, X_VVT1, X_VVT2, X_KGH, X_LAST, X_SCUT, X_GANG, X_MAP2, X_SV, X_PROT,
       X_NK1, X_NK2, X_GPO, X_GADV, X_SWH, X_DT1, X_FKT, X_GRA, X_NPLUS, X_TEG, X_SFADV, X_BUS, X_ES1 };
static const uint16_t live_t[] = {
    Z(e.rpm), Z(s.map_kpa), Z(s.tps_pct), Z(s.clt_c), Z(s.iat_c), Z(s.vbat_mv), Z(e.adv), Z(e.pw_us), Z(e.dwell_us), Z(e.duty), Z(e.sync),
    Z(e.sync_losses), Z(e.noise), Z(fault), L_X | X_STAT, Z(io.f.err), Z(io.f.boost_duty), Z(io.f.boost_target), Z(io.f.idle_duty), Z(io.f.fan_duty),
    Z(late), Z(etc.pedal), Z(etc.target), Z(etc.pos), Z(etc.duty), Z(etc.fault), L_X | X_BREMSE, Z2(etc.raw), Z(etc.raw[2]), Z(etc.raw[3]),
    ZB(lam.b, lambda), ZB(lam.b, ri), ZB(lam.b, state), ZB(lam.b, fault), L_X | X_CORR1, L_X | X_CORR2,
#define K(i) (uint16_t)(offsetof(fw_t, e.retard[i]) + KLEINES_BYTE)          /* passt in ein Byte */
    K(0), K(1), K(2), K(3), K(4), K(5), Z(knk.last_level), Z(knk.knocks), Z(knk.fault), Z(e.seq), Z(e.cam_edge), L_X | X_CAMN,
    Z(io.f.vvt[0].pos), Z(io.f.vvt[0].target), Z(io.f.vvt[0].duty), L_X | X_VVT1, Z(io.f.vvt[1].pos), Z(io.f.vvt[1].target), Z(io.f.vvt[1].duty), L_X | X_VVT2,
    Z(hfm_raw), L_X | X_KGH, Z(s.maf_mg), L_X | X_LAST, Z(hfm_fail), Z(can.rx_ok), Z(can.tx_fail), Z(can.ext_valid),
#define C(i) Z(can.ext[i])
    C(0), C(1), C(2), C(3), C(4), C(5), C(6), C(7), C(8), C(9), C(10), C(11), C(12), C(13), C(14), C(15),
    (uint16_t)(offsetof(fw_t, s.sw) + KLEINES_BYTE), Z(e.lim), L_X | X_SCUT, Z(e.cuts), Z(e.gear), L_X | X_GANG, Z(e.eth), Z(e.eth_bonus), Z(e.boost_pct), Z(e.tc_slip),
    L_X | X_MAP2, Z(io.f.th_duty), Z(io.f.aux_on), Z(e.wf_pct), L_X | X_SV, Z(e.prot), L_X | X_PROT, Z(prot.active[0]), Z(e.baro),
    Z(e.req_us), Z(e.tq_nm), Z(e.tq_pct), Z(e.tq_ret), ZB(nk.b, mv), L_X | X_NK1, L_X | X_NK2, Z2(e.lam_ofs), Z(e.blip), Z(e.tqi_nm), Z(e.tql_nm),
    L_X | X_GPO, L_X | X_GADV, Z(e.gp_fuel),
    /* Serienfunktionen */
    L_X | X_SWH, L_X | X_DT1, Z(prot.active[1]), Z(sf.tev), L_X | X_FKT, L_X | X_GRA, L_X | X_NPLUS, L_X | X_TEG, Z(sf.unruhe), Z(sf.aus_sum), Z(sf.kat_mv[0]),
    Z2(sf.ad.mul), Z2(sf.ad.add), Z(sf.ad.ll[0]), Z(sf.fq_hz10), Z(sf.mf_soll), Z(sf.obd.bereit), Z(e.zaus), L_X | X_SFADV,
    /* mit dem Seriencode geklaerte Leitungen */
    L_X | X_BUS, Z(bus.last), Z(bus.tasten), Z(bus.ol_ms), Z(filt[AD_KAUS]), Z(filt[AD_ECU]), Z(filt[AD_BARO]), L_X | X_ES1, Z(io.es_fehl),
    Z(sf.lt_st), Z2(sf.lt_d),
    Z(rm.st), Z(rm.gang), Z(rm.ziel), Z(rm.dnm) };
_Static_assert(sizeof(fw_t) < 0x4000, "fw_t zu gross fuer live_t");
_Static_assert(CAN_NLIVE == 16, "C(0)..C(15)");

/* -> Wert; Bit 31 gesetzt: ein Byte */
static uint32_t live_x(const fw_t *f, unsigned i, uint8_t sv)
{
    const engine_t *e = &f->e;
    const serie_t *x = &f->sf;
    uint32_t b = 0;
    switch (i) {
    case X_CORR1: case X_CORR2: return f->lam.b[i - X_CORR1].corr / 1000 & 0xFFFF;
    case X_KGH:   return ((uint32_t)f->maf_q32 * 10 / 32) & 0xFFFF;
    case X_LAST:  return ec_load(e->cfg, &f->s);
    case X_SCUT:  return e->scut * 100 / 256;
    case X_GANG:  return f->s.vss_ok && f->s.vss ? (e->rpm * 10u / f->s.vss) & 0xFFFF : 0;
    case X_PROT:  return f->prot.active[0] >> 16;
    case X_DT1:   return f->prot.active[1] >> 16;
    case X_ES1:   return f->io.es_fehl >> 16;
    case X_BUS:   b = f->bus.st | f->io.es_ok << 5; break;
    case X_TEG:   return x->teg / 64 & 0xFFFF;
    case X_STAT:  b = f->io.on | f->io.pump << 1 | e->limit << 2 | e->dfco << 3 | e->ocut << 4 | f->inhibit << 5; break;
    case X_BREMSE: b = f->etc.brake | f->etc.active << 1; break;
    case X_CAMN:  b = e->cam_count; break;
    case X_VVT1: case X_VVT2: { const vvt_t *v = &f->io.f.vvt[i - X_VVT1]; b = v->fault | v->known << 7; break; }
    case X_MAP2:  b = e->map2 | e->als_on << 1; break;
    case X_SV:    b = sv; break;
    case X_NK1: case X_NK2: { const nk_bank_t *n = &f->nk.b[i - X_NK1]; b = n->state | n->ready << 3 | n->fault << 4; break; }
    case X_GPO:   for (int k = 0; k < NGPO; k++) b |= f->gpo[k].active << k;
                  break;
    case X_GADV:  b = e->gp_adv / 5; break;
    case X_SFADV: b = e->sf_adv / 5; break;
    case X_SWH:   b = f->s.sw >> 8; break;
    case X_FKT:   b = x->sl | x->kh << 1 | x->ac_ein << 2 | x->eb << 3 | x->kk << 4 | (x->anl == 1) << 5 | e->sperre << 6 | serie_mil(f) << 7; break;
    case X_GRA:   b = x->gra ? x->gra_soll : 0; break;
    case X_NPLUS: b = f->io.f.n_plus / 10; break;
    }
    return b | 0x80000000u;
}

static unsigned live(const fw_t *f, uint8_t *p, uint8_t sv)
{
    uint8_t *a = p;
    for (unsigned i = 0; i < sizeof live_t / sizeof *live_t; i++) {
        unsigned z = live_t[i], art = z >> 14;
        const uint8_t *q = (const uint8_t *)f + (z & 0x3FFF);
        uint32_t v = art == 0 ? *q | 0x80000000u : art == 1 ? *(const uint16_t *)q : art == 2 ? *(const uint32_t *)q & 0xFFFF : live_x(f, z & 0xFF, sv);
        if (!(v >> 31)) *p++ = v >> 8;
        *p++ = v;
        if (!(i & 7)) fw_atem();
    }
    return p - a;
}
#undef C
#undef K
#undef Z

/* Klopfwerte fuer die Abstimmung (21 F1). Reihenfolge = tune.KLOPF */
IN_FLASH static unsigned klopf(fw_t *f, uint8_t *p)
{
    uint8_t *a = p;
    knock_t *k = &f->knk;
    *p++ = f->e.ron; *p++ = f->sf.kl.ron; *p++ = k->dyn ? 1 : 0; *p++ = k->last_level;
    p = put16(put16(p, k->thr), k->dyn_z);
    p = put16(put16(p, k->wa), k->wl);
    for (int c = 0; c < MAXCYL; c++) {
        int l = k->lage[c];                          /* ohne Nockengeber messen zwei Zylinder in einem Fenster */
        *p++ = k->base[l & 7][l >> 7] / 16; *p++ = k->spitze[f->e.seq || !k->npos ? c : k->cyl[l & 7]]; *p++ = f->sf.kl.zyl[c];
    }
    for (int c = 0; c < MAXCYL; c++) k->spitze[c] = 0;
    fw_atem();
    for (int i = 0; i < KLL * KLN; i++) *p++ = f->sf.kl.kal[i / KLN][i % KLN];
    for (int i = 0; i < 9; i++) *p++ = f->sf.ad.kal[i];
    *p++ = f->sf.kl.tank; *p++ = f->sf.ron_grund; *p++ = f->e.gst; *p++ = f->sf.gst_st;       /* ab Version 28 */
    return p - a;
}

/* Anfrage in buf bearbeiten, Antwort dorthin schreiben. Rueckgabe: Datenlaenge. */
static unsigned handle(kline_t *k, fw_t *f, unsigned len, uint32_t now)
{
    uint8_t *d = k->buf + 4, sid = d[0], code = 0x12;
    uint8_t *cal = (uint8_t *)k->cal;
    if (sid == 0x1A && len == 2 && d[1] == 0x80) {
        static const uint8_t id[8] = { 'M','S','4','5','F','W','0','1' };
        d[0] = 0x5A;
        for (int i = 0; i < 8; i++) d[2 + i] = id[i];
        d[10] = KL_VERSION; put16(d + 11, sizeof(cfg_t));
        return 13;
    }
    if (sid == 0x1A && len == 2 && d[1] == 0x81) {                  /* Ausgabestand; eigene Abfrage, die Kennung oben bleibt gleich lang (ADX) */
        d[0] = 0x5A; put16(d + 2, KL_STAND >> 16); put16(d + 4, KL_STAND & 0xFFFF);
        return 6;
    }
#if FEAT_BMW_DIAG
    if (sid == 0x21 && len == 2 && d[1] == 0xF0 && k->dyn_n) { d[0] = 0x61; return 2 + kl_dyn_read(k, d + 2); }
    if (sid == 0x21 && len == 2 && d[1] == 0x01) { d[0] = 0x61; return 2 + kl_id21_01(d + 2); }     /* wie das Original */
#endif
    if (sid == 0x21 && len == 2 && d[1] == 0xF1) { d[0] = 0x61; return 2 + klopf(f, d + 2); }
    if (sid == 0x21 && len == 2 && d[1] == 0xF0) { d[0] = 0x61; return 2 + live(f, d + 2, k->sv.status); }
#if FEAT_BMW_DIAG
    if (sid == 0x2C && len >= 3) { if (kl_dyn_def(k, f, d, len)) { d[0] = 0x6C; return 2; } code = 0x22; }
    if (sid == 0x10 && len >= 3) { if (kl_baud10(k, d, len)) { d[0] = 0x50; return 1; } code = 0x22; }
    if (sid == 0x3E && len == 1) { d[0] = 0x7E; return 1; }
    if (sid == 0x22 && len == 3) {                              /* ReadDataByCommonIdentifier, wie das Original */
        const uint8_t *data; unsigned n;
        if (kl_id22((unsigned)d[1] << 8 | d[2], &data, &n)) {
            d[0] = 0x62;
            for (unsigned i = 0; i < n; i++) d[3 + i] = data[i];
            return 3 + n;
        }
        code = 0x22;
    }
    if (sid == 0x11 && len == 2) { d[0] = 0x51; return 2; }     /* ECUReset: nur Bestaetigung, kein echter Neustart */
    if (sid == 0x20 && len == 1) { d[0] = 0x60; return 1; }     /* StopDiagnosticSession: nur Bestaetigung */
#endif
    if (sid == 0x18 && len == 1) {                              /* Fehlerspeicher lesen */
        unsigned n = 0, o = 2;
        for (int i = 0; i < NDTC; i++) {
            const uint8_t *x = k->dtc.img + 4 + 2 * i;
            if (!x[0]) continue;
            d[o++] = i; d[o++] = x[0]; d[o++] = x[1]; n++;
        }
        d[0] = 0x58; d[1] = n;
        return o;
    }
    if (sid == 0x14 && len == 1) { dtc_clear(&k->dtc); obd_loeschen(f); d[0] = 0x54; return 1; }
    if (sid == 0x31 && len == 2 && d[1] == 3) { serie_vergessen(f); d[0] = 0x71; d[2] = k->sv.status; return 3; }
    if (sid == 0x31 && len == 2 && d[1] == 4) { oktan_neu(f, RG_TUNER); d[0] = 0x71; d[2] = k->sv.status; return 3; }
    if (sid == 0x19 && len == 1) {                              /* Zustand je Fehler: Nummer, OBD-Zustand, genormter Code */
        unsigned o = 2;
        for (int i = 0; i < NDTC; i++) {
            if (!f->sf.obd.st[i]) continue;
            d[o++] = i; d[o++] = f->sf.obd.st[i]; put16(d + o, obd_code(i)); o += 2;
        }
        d[0] = 0x59; d[1] = (o - 2) / 4;
        return o;
    }
    if (sid == 0x30 && len == 3) {                              /* Stellgliedtest: Ausgang, Prozent; 10 s, nur bei stehendem Motor */
        if (!f->e.rpm && f->io.on && !f->inhibit && d[1] < OUT_N && d[2] <= 100 && (!d[1] || f->io.o.used >> d[1] & 1)) {
            f->io.o.test = d[1]; f->io.o.test_pct = d[2]; k->t_test = now;
            d[0] = 0x70; return 3;
        }
        code = 0x22;
    }
    if (sid == 0x31 && len == 2 && (d[1] == 1 || d[1] == 2)) {     /* speichern / verwerfen */
        if (d[1] == 1) sv_save(&k->sv); else sv_erase(&k->sv);
        d[0] = 0x71; d[2] = k->sv.status; return 3;
    }
#if FEAT_KSP
    /* Ganze Konfiguration laden (nur bei stehendem Motor): 31 05 <Version> <Laenge 16> <CRC 16>, dann 36 <Versatz 16> <Daten>
     * der Reihe nach, 31 06 prueft und macht sie gueltig. Das RAM bleibt bis zum Neustart unberuehrt, damit nie ein
     * Gemisch aus zwei Motoren laeuft. Alles, auch Geberrad, Pinbelegung und HFM-Kennlinie, gilt nach dem Neustart. */
    if (sid == 0x31 && len == 7 && d[1] == 5) {
        if (f->e.rpm) code = 0x22;
        else if (d[2] != KL_VERSION) code = 0x31;
        else if (sv_up_begin(&k->sv, (unsigned)d[3] << 8 | d[4], (unsigned)d[5] << 8 | d[6])) { d[0] = 0x71; d[2] = k->sv.state == SVS_LOAD; return 3; }
        else code = 0x22;
    }
    if (sid == 0x31 && len == 2 && d[1] == 7) {                 /* bereit fuer Daten? */
        d[0] = 0x71; d[2] = k->sv.state == SVS_LOAD; d[3] = k->sv.status; return 4;
    }
    /* 31 09 'L' 'D': Programmiermodus des Originals starten, zum Aufspielen eines anderen Programms ueber die K-Line */
    if (sid == 0x31 && len == 4 && d[1] == 9 && d[2] == 'L' && d[3] == 'D') {
        if (!f->e.rpm && k->sv.state == SVS_IDLE) { k->neustart = 2; k->t_neu = now; f->inhibit = 1; d[0] = 0x71; return 2; }
        code = 0x22;
    }
    if (sid == 0x36 && len >= 5 && len <= KL_UPMAX + 3u) {
        if (!f->e.rpm && sv_up_data(&k->sv, (unsigned)d[1] << 8 | d[2], d + 3, len - 3)) { d[0] = 0x76; return 3; }
        code = 0x22;
    }
    if (sid == 0x31 && len == 2 && d[1] == 6 && k->neustart) { d[0] = 0x71; d[2] = SV_SAVED; return 3; }   /* Antwort ging verloren */
    if (sid == 0x31 && len == 2 && d[1] == 6) {
        const cfg_t *neu = sv_up_pruefen(&k->sv);
        int gut = neu && !f->e.rpm && plausible(neu, 0);
        if (sv_up_end(&k->sv, gut)) {
            serie_vergessen(f); dtc_clear(&k->dtc); obd_loeschen(f);     /* Lernwerte gehoeren zum vorigen Motor */
            k->neustart = 1; k->t_neu = now;
            d[0] = 0x71; d[2] = k->sv.status; return 3;
        }
        code = neu ? 0x31 : 0x22;
    }
#endif
    if ((sid == 0x23 || sid == 0x3D) && len >= 5) {
        unsigned off = (unsigned)d[1] << 16 | d[2] << 8 | d[3], n = d[4];
        code = 0x31;
        if (sid == 0x23 && len == 5 && n && n < KL_MAX && off + n <= sizeof(cfg_t)) {
            d[0] = 0x63;
            for (unsigned i = 0; i < n; i++) { d[1 + i] = cal[off + i]; if (!(i & 31)) fw_atem(); }
            return 1 + n;
        }
        if (sid == 0x3D && n && n <= KL_WMAX && len == 5 + n && may_write(off, n) && (!k->cal->etc_on || !f->e.rpm || !etc_field(off)) && (!f->e.rpm || !hfm_field(off, n))) {
            uint8_t old[KL_WMAX];
            for (unsigned i = 0; i < n; i++) old[i] = d[5 + i];
            const tausch_t t = { cal + off, old, n };
            tauschen(&t);
            __asm__ volatile("" ::: "memory");
            if (plausible(k->cal, &t)) {
                unsigned a = offsetof(cfg_t, canf), b = offsetof(cfg_t, cans);
                if (off + n > a && off < b)                              /* Botschaften neu einrichten */
                    for (unsigned i = 0; i < CAN_NFRAME; i++)
                        if (off + n > a + i * sizeof(canf_t) && off < a + (i + 1) * sizeof(canf_t)) can_neu |= 1u << i;
                if (off + n > b && off < b + sizeof ((cfg_t *)0)->cans) can_neu |= CAN_SIGNALE;
                sv_touch(&k->sv);                                        /* laufendes Speichern beginnt von vorn */
                d[0] = 0x7D; return 4;
            }
            tauschen(&t);
            code = 0x22;
        }
    }
    d[0] = 0x7F; d[1] = sid; d[2] = code;
    return 3;
}

static uint8_t xsum(const uint8_t *p, unsigned n) { uint8_t x = 0; while (n--) { x ^= *p++; if (!(n & 31)) fw_atem(); } return x; }

IM_RAM void kl_rx(void *p)
{
    kline_t *k = p;
    if (k->tx) return;                                /* Senden und Echo erledigt kl_step */
    uint16_t sr = RD(SC1SR);
    if (!(sr & (SR_RDRF | SR_ERR))) return;
    uint8_t b = RD(SC1DR);
    if ((sr & SR_ERR) || (uint8_t)(k->rx_in - k->rx_out) >= sizeof k->rx) { k->rx_err = 1; return; }
    k->rx[k->rx_in++ & 15] = b;
}

static void rx_byte(kline_t *k, fw_t *f, uint8_t b, uint32_t now)
{
    if (k->obd) { obd_byte(k, f, b, now); return; }
    k->buf[k->n++] = b;
    if ((k->n == 1 && b != 0xB8) || (k->n == 2 && b != 0x12) || (k->n == 3 && b != 0xF1) ||
        (k->n == 4 && !b)) { k->n = 0; return; }
    if (k->n < 5 || k->n < k->buf[3] + 5u) return;
    k->n = 0;
    if (xsum(k->buf, k->buf[3] + 5u)) return;
    unsigned len = handle(k, f, k->buf[3], now);
    k->buf[1] = 0xF1; k->buf[2] = 0x12; k->buf[3] = len;
    k->buf[4 + len] = xsum(k->buf, 4 + len);
    k->len = len + 5; k->pos = 0; k->tx = 1;
}

void kl_step(kline_t *k, fw_t *f, uint32_t now)
{
#if FEAT_KSP
    k->sv.steht = !f->e.rpm;
    if (k->neustart == 2) f->inhibit = 1;            /* Ausgaenge aus */
    if (k->neustart == 2 && !k->tx && now - k->t_neu > 100 * TICKS_PER_MS) kl_lader();
    if (k->neustart == 1 && !k->tx) {                     /* erst wenn die geloeschten Lernwerte im EEPROM stehen */
        if (f->e.rpm) k->t_neu = now;
        else if (now - k->t_neu > 3000 * TICKS_PER_MS || (now - k->t_neu > 300 * TICKS_PER_MS &&
                 !f->sf.nv_ad && !f->sf.nv_obd && !f->sf.nv_kl && !k->dtc.pos && !k->dtc.dirty && !ee_busy())) kl_reset();
    }
#endif
    sv_step(&k->sv, now);
    serie_nv(f, k->sv.state == SVS_IDLE);
    if (f->io.o.test && (f->e.rpm || !f->io.on || now - k->t_test > 10000 * TICKS_PER_MS)) f->io.o.test = 0;
    dtc_step(&k->dtc, f->prot.active, f->e.rpm, k->sv.state == SVS_IDLE);
    uint16_t sr = RD(SC1SR);
    if (k->tx) {                                      /* eigenes Echo verwerfen */
        if (sr & SR_RDRF) (void)RD(SC1DR);
        if (k->tx == 1 && k->obd && (int32_t)(now - k->t_send) < 0) return;
        if (k->tx == 1 && (sr & SR_TDRE)) {
            WR(SC1DR, k->buf[k->pos++]);
            if (k->pos >= k->len) k->tx = 2;
        } else if (k->tx == 2 && (sr & SR_TC)) {      /* letztes Zeichen ist draussen, Echo oben gelesen */
            k->tx = 0; k->n = 0; k->rx_out = k->rx_in; k->rx_err = 0;
            if (k->obd) { k->t_obd = now; obd_weiter(k, f, now); }
        }
        return;
    }
    if (k->obd && now - k->t_obd > 5000 * TICKS_PER_MS) { k->obd = 0; k->folge = 0; kl_baud(0); }
    if (k->n && now - k->t_last > 10 * TICKS_PER_MS) k->n = 0;
    kl_rx(k);
    if (k->rx_err) { k->rx_err = 0; k->rx_out = k->rx_in; k->n = 0;
        /* Schnellstart nach ISO 14230: 25 ms Tiefpegel, fuer den Empfaenger ein Rahmenfehler */
        if (!k->obd && k->cal->obd_on) { k->obd = 1; k->t_obd = now; k->folge = 0; kl_baud(1); }
        return;
    }
    while (k->rx_out != k->rx_in && !k->tx) {
        k->t_last = now;
        rx_byte(k, f, k->rx[k->rx_out++ & 15], now);
    }
}
#ifdef SIMULATE
/* Debug: Offset+Wert der ersten verletzten Grenze, -1 wenn alles passt (nur Skalar/Kennlinien, nicht die Sonderregeln). */
int kl_erste_verletzung(const cfg_t *g, int32_t *wert, int32_t *lo_, int32_t *hi_) {
    const uint8_t *b = (const uint8_t *)g;
    for (const grenze_t *p = grenzen; p < grenzen + sizeof grenzen / sizeof *grenzen; p++) {
        const uint8_t *q = b + p->off;
        for (int i = 0; i < p->n; i++) {
            int32_t x = p->art == 1 ? q[i] : p->art == (1 | P_SIGN) ? (int8_t)q[i] : ((const uint16_t *)q)[i], lo = p->lo, hi = p->hi;
            if (p->art & P_SIGN) { x = (int16_t)x; lo = (int16_t)lo; hi = (int16_t)hi; }
            if (x < lo || x > hi) { *wert=x; *lo_=lo; *hi_=hi; return p->off + ((p->art & ~P_SIGN)==1?i:i*2); }
        }
    }
    return -1;
}
#endif
