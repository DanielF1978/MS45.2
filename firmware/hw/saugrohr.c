/* Saugrohrmodell nach dem Aufbau der Serie: ueber die Klappe stroemt Luft nach der Drosselgleichung (reduzierte Flaeche),
 * in die Zylinder nach dem Fuellungskennfeld, der Unterschied fuellt das Saugrohr. Im Beharrungszustand zieht der
 * Luftmassenmesser das Modell auf seinen Wert: unterhalb eines Druckverhaeltnisses von 0,8 ueber die Flaeche, darueber
 * ueber einen gedachten Umgebungsdruck. Faellt er aus, laeuft das Modell mit den zuletzt gelernten Faktoren weiter.
 * Fuellung: ve gilt fuer die Sollstellung der Nockenwellen, ve_ruhe fuer die Ruhelage; dazwischen nach gemessener Lage.
 * Einheiten: Druck 1/16 hPa, Luftmasse 1/32 kg/h, Faktoren 1.0 = 1 << 18. Author: DanielF1978 */
#include "fw.h"
#define EINS (1 << 18)
#define SCHRITT 4                      /* ms */

/* Durchflussfunktion, 1024 = kritisch, ueber p/p0 von 0,5283 bis 1 in 16 Schritten (kappa 1,4) */
static const uint16_t psi[17] = { 1024, 1022, 1016, 1006, 992, 973, 950, 922, 888, 848, 801, 745, 679, 598, 497, 357, 0 };

/* Luftmasse in die Zylinder bei Druck p, 1/32 kg/h */
static uint32_t fuellung(const fw_t *f, uint32_t p, unsigned n, int32_t w)
{
    const cfg_t *g = f->e.cfg;
    unsigned rpm = f->e.rpm, kpa = (p + 80) / 160;
    uint32_t ve = map_get16(&g->ve, rpm, kpa);                        /* 1/16 % bei 1000 hPa und 20 Grad */
    if (w != 256) {
        fw_atem();
        int32_t r = map_get16(&g->ve_ruhe, rpm, kpa);
        r += ((int32_t)ve - r) * w / 256;
        ve = r < 16 ? 16 : r;
    }
    fw_atem();
    uint32_t mg64 = (uint32_t)g->air_ref_mg * ve / 25u * p / (16000u / 16u) / (273 + f->s.iat_c) * 293u / 16u;   /* 1/64 mg */
    return mg64 * (rpm * n / 4u) / 12500u * 3u / 4u;
}

/* Verstellung beider Nockenwellen im Verhaeltnis zum Soll bei Druck p, 256 = am Soll. Nicht gemessen heisst Ruhelage:
 * noch nicht gelernt oder ohne Signal wird auch nicht verstellt. */
IN_FLASH static int32_t lage(const fw_t *f, uint32_t p)
{
    const cfg_t *g = f->e.cfg;
    if (!g->sm_ruhe) return 256;
    int32_t ist = 0;
    for (int i = 0; i < 2; i++) {
        const vvt_t *v = &f->io.f.vvt[i];
        if (v->on && v->known && v->ctl && !(v->fault & (VF_SIGNAL | VF_RANGE)) && v->pos > 0) ist += v->pos;
    }
    if (ist < 5) return 0;
    unsigned rpm = f->e.rpm, last = map_get16(&g->ve, rpm, (p + 80) / 160) * p / 256000u;       /* % */
    fw_atem();
    int32_t soll = (map_get16(&g->vvt_map_in, rpm, last) + map_get16(&g->vvt_map_ex, rpm, last)) * 10 / 16;
    if (soll < 20) soll = 20;
    int32_t w = ist * 256 / soll;
    return w > 333 ? 333 : w;
}

IN_FLASH void saugrohr(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    unsigned rpm = f->e.rpm, n = g->hfm_ncyl ? g->hfm_ncyl : f->e.zyl ? f->e.zyl : 4;
    int32_t p0 = g->baro_on && f->e.baro ? f->e.baro * 160 : 1013 * 16, p = f->sm.p;
    if (!rpm || !p) { f->sm.p = p0; f->sm.kgh = 0; f->sm.t = f->now; if (!f->sm.fa) f->sm.fa = f->sm.pa = EINS; return; }
    uint32_t dt = (f->now - f->sm.t) / (TICKS_PER_MS / 4);                             /* 1/4 ms: bei hoher Last fallen Takte aus */
    if (dt < SCHRITT * 4) return;
    f->sm.t = f->now;
    if (dt > 80) dt = 80;
    p0 = (p0 >> 4) * (f->sm.pa >> 8) >> 6;                                             /* gedachter Umgebungsdruck */
    int tps = f->s.tps_pct * 10, sp = (int)g->tps_adc100 - g->tps_adc0;               /* feiner als die ganzen Prozent */
    if (g->etc_on) tps = f->etc.pos;
    else if (!(f->fault & (1 << AD_TPS)) && sp) { tps = ((int)adc_read(&f->adc, AD_TPS) - g->tps_adc0) * 1000 / sp; tps = tps < 0 ? 0 : tps; }
    uint32_t ar = curve_get(&g->sm_area, tps) + (uint32_t)g->sm_isa * f->io.f.idle_duty / 1000u;
    if (ar < 1) ar = 1;
    fw_atem();
    /* 0,8498 kg/h je 0,01 cm2 bei 1000 hPa und 20 Grad, Temperatur ueber die Wurzel (Naeherung) */
    int tk = 273 + f->s.iat_c;
    int32_t m0 = ar * 2719u / 100u * (uint32_t)(p0 >> 4) / 1000u;
    m0 = (m0 >> 4) * (f->sm.fa >> 8) >> 6;
    m0 = m0 / 64 * (293 + tk) / (2 * tk) * 64;
    if (m0 > 200000) m0 = 200000;
    int32_t q = p >= p0 ? 4096 : (p << 12) / p0, mt = m0, st = 0;
    if (q > 2164) {
        int32_t x = (q - 2164) * 16, i = x / 1932;
        if (i > 15) i = 15;
        int32_t d = psi[i] - psi[i + 1];
        mt = m0 / 16 * ((int32_t)psi[i] * 16 - d * (x - i * 1932) * 16 / 1932) / 1024;
        st = m0 / 16 * d / (p0 / 16) * 34;                                             /* -dm/dp * 1024 */
    }
    fw_atem();
    int32_t w = lage(f, p), mz = fuellung(f, p, n, w);
    /* Druck halbimplizit weiterrechnen: auch bei offener Klappe stabil */
    int32_t k = 191375u * dt / (g->sm_vol ? g->sm_vol : 900), nenner = 1024 + (int32_t)((uint32_t)(st + mz * 1024 / p) / 4u * (uint32_t)k / 16384u);
    int32_t dm = mt - mz, dp = dm / 16 * k / 4096 * 1024 / nenner;
    if (!dp) dp = dm > 64 ? 1 : dm < -64 ? -1 : 0;
    p += dp;
    f->sm.p = p < 1600 ? 1600 : p > 1200 * 16 ? 1200 * 16 : p;
    mz = fuellung(f, f->sm.p, n, w);
    f->sm.kgh = mz > 65535 ? 65535 : mz;
    /* Abgleich nur, wenn das Saugrohr im Modell eingeschwungen ist */
    int32_t hfm = f->maf_q32, ab = dm < 0 ? -dm : dm;
    if (f->hfm_fail || f->hfm_bad || hfm < 5 * 32 || ab > mt / 8) return;
    int32_t e = (hfm - mz) * 1024 / hfm;
    e = e > 256 ? 256 : e < -256 ? -256 : e;
    if (q > 3277) f->sm.druck = 1; else if (q < 2868) f->sm.druck = 0;
    int32_t *z = f->sm.druck ? &f->sm.pa : &f->sm.fa, lo = f->sm.druck ? EINS * 7 / 10 : EINS / 2, hi = f->sm.druck ? EINS * 5 / 4 : EINS * 2;
    *z += e * g->sm_abgl / (f->sm.druck ? 4 : 1);
    if (*z < lo) *z = lo;
    if (*z > hi) *z = hi;
}
