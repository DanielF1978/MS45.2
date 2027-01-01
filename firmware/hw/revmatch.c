/* Rev-Match: Zwischengas beim Runterschalten, nur mit E-Gas und Handschaltgetriebe. Liegt im Flash.
 * Oben der Kern rm_step, unveraendert aus dem Rev-Match-Uebergabedokument. Darunter der Anschluss: feine Geschwindigkeit
 * aus den Wegimpulsen, Schalter, Sperren und die Umrechnung des verlangten Moments in eine Mindestklappe.
 * Drehzahlgrenze, Kraftstoffabschaltung und Ueberwachung behalten Vorrang. Nie am Fahrzeug. Author: DanielF1978 */
#include "fw.h"
void *memset(void *d, int v, __SIZE_TYPE__ n);

/* ---- Kern -------------------------------------------------------------------------------------------------- */
static int clampi(int x, int lim) { return x > lim ? lim : x < -lim ? -lim : x; }

static void rm_init(rm_state_t *s, uint16_t n)
{
  memset(s, 0, sizeof *s);
  s->cs_old = 1;                          /* erst eine echte Kupplungsflanke zaehlt */
  s->n_old = n;
}

/* Gang 1..6 aus n/v, 0 = nichts passt */
static uint8_t match_gear(const rm_cal_t *c, int n, int kmh)
{
  if (!kmh) return 0;
  int k = n * 10 / kmh, best = 0x7FFFFFFF; uint8_t gear = 0;
  for (int g = 0; g < GAENGE; g++) {
    int r = c->ratio[g], d = k > r ? k - r : r - k;
    if (r && d * 100 <= r * c->tol && d < best) { best = d; gear = (uint8_t)(g + 1); }
  }
  return gear;
}

/* Zieldrehzahl im naechstkleineren Gang, t Schritte voraus */
static int target_n(const rm_state_t *s, const rm_cal_t *c, int t)
{
  int v = s->v + s->acc * t;
  if (v < 0) v = 0;
  v = (int)((uint32_t)v * c->ratio[s->gear - 2] / 1280u);
  return v > c->n_max ? c->n_max : v;
}

static void rm_step(rm_state_t *s, const rm_cal_t *c, const rm_in_t *in, rm_out_t *out)
{
  int n = in->n, kmh = in->v / 128, cs = in->clutch != 0;
  if (kmh > 255) kmh = 255;
  memset(out, 0, sizeof *out);

  /* Steigungen glaetten: 3/4 alt + 1/4 neu */
  int a = s->acc * 3 + clampi(in->acc, c->acc_max);
  s->acc = (int16_t)((a + (a < 0 ? -2 : 2)) / 4);
  s->rate = (int16_t)clampi((s->rate * 3 + (n - s->n_old) * 16) / 4, 8000);   /* 1/16 1/min je 10 ms */
  s->n_old = in->n;

  if (cs && !s->cs_old) { s->armed = 1; s->done = 0; s->t_clutch = 0; s->tap = 0; s->v = in->v; }
  if (cs) s->v += clampi(in->v - s->v, c->acc_max);     /* kein Sprung bei blockierendem Rad */
  if (!cs && s->cs_old) { s->gear = 0; s->cand = 0; s->stable = 0; }
  s->cs_old = (uint8_t)cs;

  if (!cs) {                              /* Gang nur eingekuppelt verfolgen */
    uint8_t g = match_gear(c, n, kmh);
    if (g != s->cand) { s->cand = g; s->stable = 0; }
    else if (s->stable < 20) s->stable++;
    if (g && s->stable >= 20) { s->gear = g; s->age = 0; }
    else if (s->age < 50) s->age++;
    else s->gear = 0;
    s->armed = 0; s->tap = 0;
  } else if (s->t_clutch < 60000) s->t_clutch++;

  /* enable beendet auch einen laufenden Gasstoss */
  if (!in->enable) { s->state = RM_IDLE; s->block = RM_B_OFF; return; }
  if (in->inhibit) { s->state = RM_IDLE; s->block = RM_B_INHIBIT; return; }

  if (s->state == RM_TAIL) {
    if (++s->t_act >= c->t_tail) s->state = RM_IDLE; else out->release = 1;
    return;
  }

  int target;
  if (s->state == RM_BLIP) {
    s->t_act++;
    int stop = !cs || in->pedal > c->pedal_tap || kmh < c->v_min || kmh > c->v_max
               || s->t_act >= c->t_max || n > c->n_max + 500;
    if (!stop) {
      target = target_n(s, c, c->t_delay);              /* Ziel folgt dem bremsenden Fahrzeug */
      if (s->t_act == c->t_fail && n - s->n_start < c->n_fail && n + c->band < target) {
        s->block = RM_B_NORISE; stop = 1;               /* Kupplung trennt nicht */
      }
    }
    if (stop) {
      s->t_act = 0; s->state = c->t_tail ? RM_TAIL : RM_IDLE; out->release = c->t_tail != 0;
      return;
    }
  } else {
    uint8_t tapped = 0;
    if (cs && s->armed) {                 /* Pedaltipp: los, antippen, wieder los */
      if (s->tap == 0) { if (in->pedal <= c->pedal_released) s->tap = 1; }
      else if (s->tap == 1) { if (in->pedal > c->pedal_tap) { s->tap = 2; s->t_tap = 0; } }
      else {
        if (s->t_tap < 255) s->t_tap++;
        if (in->pedal <= c->pedal_released) { tapped = s->t_tap <= c->t_tap; s->tap = 1; }
      }
    }
    if (!cs || !s->armed) { s->block = RM_B_CLUTCH; return; }
    if (s->done) { if (s->block != RM_B_NORISE) s->block = RM_B_DONE; return; }
    if (s->t_clutch > c->t_clutch) { s->block = RM_B_TIME; return; }
    if (n < c->n_min || !in->warm || kmh < c->v_min || kmh > c->v_max) { s->block = RM_B_COND; return; }
    if (in->busy) { s->block = RM_B_BUSY; return; }
    int g = s->gear;
    if (g < 2 || !(c->shift_en & (1 << (g - 2)))) { s->block = RM_B_GEAR; return; }
    target = target_n(s, c, c->t_delay);
    out->target = (uint16_t)target;
    if (target < n + c->band) { s->block = RM_B_TARGET; return; }
    int brake = (c->trig & 1) && g > 2 && in->brake && in->pedal <= c->pedal_released
                && s->t_clutch >= c->t_brake_dly;
    int tap = (c->trig & 2) && tapped;
    if (!brake && !tap) { s->block = RM_B_TRIG; return; }
    s->state = RM_BLIP; s->done = 1; s->t_act = 0; s->n_start = in->n;
    s->trig = tap ? 2 : 1; s->count++;
  }

  /* Moment: Motordrehzahl und Ziel zum selben kuenftigen Zeitpunkt vergleichen */
  int soll = target_n(s, c, c->t_delay + c->t_lead);
  int pred = n + s->rate * c->t_lead / 16;
  out->torque_add = pred < soll - c->band ? c->tq_rise : pred < soll + c->over ? c->tq_hold : 0;
  out->target = (uint16_t)target; out->active = 1; out->release = 1;
  s->block = RM_B_OK;
}

/* ---- Anschluss --------------------------------------------------------------------------------------------- */
#ifdef SIMULATE
void rm_pruef_init(rm_state_t *s, uint16_t n) { rm_init(s, n); }            /* Kern fuer sich, fuer test_revmatch.py */
void rm_pruef(rm_state_t *s, const rm_cal_t *c, const rm_in_t *in, rm_out_t *out) { rm_step(s, c, in, out); }
#endif

/* Geschwindigkeit wie in der Serie: Zahl und Zeitstempel der Wegimpulse, neuer Wert ab 4 Impulsen, nach gut 200 ms
 * ohne Impuls 0. Die Anzeige in serie.c rechnet nur alle 100 ms in ganzen km/h, das ist fuer das Ziel zu grob. */
static void tempo(fw_t *f, unsigned ppkm)
{
    revm_t *r = &f->rm;
    uint16_t z = f->sf.fq_z, n = z - r->fq_z0;
    uint32_t t = f->sf.fq_t, dt = t - r->fq_t0;
    if (z != r->fq_z1) { r->fq_z1 = z; r->fq_leer = 0; }
    else if (r->fq_leer < 21) { if (++r->fq_leer == 21) { r->v = 0; r->acc = 0; r->fq_gut = 0; } return; }
    else return;
    if (!r->fq_gut) { r->fq_gut = 1; r->fq_z0 = z; r->fq_t0 = t; return; }
    if (n < 4 || !dt) return;
    uint32_t k = 1152000000u / ppkm * 1000u, m = dt;                       /* 1/128 km/h * 0,4 us je Impuls */
    while (k > 0xFFFFFFFFu / n) { k >>= 1; m >>= 1; }
    k = k * n / (m ? m : 1);
    if (k > 40000) k = 40000;
    r->acc = r->v ? clampi(((int)k - r->v) * 25000 / (int)(dt < 25000 ? 25000 : dt), 8000) : 0;
    r->v = k; r->fq_z0 = z; r->fq_t0 = t;
}

static int grenze(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }

/* zwei gleiche Pegel im Abstand von 10 ms */
static void entprellt(uint8_t *alt, uint8_t *n, int neu) { if (neu == *alt) *n = 0; else if (++*n >= 2) { *alt = neu; *n = 0; } }

/* Klappe in 0,1 %, bei der der Motor "nm" indiziert abgibt: Momentenmodell rueckwaerts, dann Drosselgleichung des
 * Saugrohrmodells (ueberkritisch, mit den gelernten Faktoren). Im Betrieb sind das kleine Fuellungen. */
static int klappe(const fw_t *f, int plus)
{
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    int n = e->rpm, ref = g->air_ref_mg ? g->air_ref_mg : 1, nm = e->tql_nm + plus, mg = 0, rl = f->s.load_pct;
    int tv = curve_get(&g->tq_loss_t, e->oil_ok ? e->oil_c : f->s.clt_c);
    for (int i = 0; i < 2; i++) {
        int eta = map_get(&g->tq_eta, n, rl), lam = lam_get(g, n, rl);
        fw_atem();
        int spaet = (int)map_get(&g->tq_mbt, n, rl) * 5 / 2 - 160 - zw_basis(e, n, rl);
        int gut = curve_get(&g->tq_lam, lam > 500 ? lam : 1000) * curve_get(&g->tq_eff, spaet > 0 ? spaet : 0) / 100;
        fw_atem();
        if (gut < 30) gut = 30;
        if (eta < 50) eta = 50;
        mg = nm * 2137 / (eta * e->zyl) * 100 / gut;
        if (mg > 1500) mg = 1500;
        rl = mg * 100 / ref;
        int v = (int)map_get(&g->tq_loss, n, rl) / 2 + tv;                 /* Verlust bei der neuen Fuellung */
        nm = (v < 0 ? 0 : v) + plus;
    }
    fw_atem();
    int kgh = mg * e->zyl * n / 1000 * 48 / 100;                          /* 1/16 kg/h: mg je Hub * Zylinder * n * 3e-5 */
    /* Aus dem Schub ist das Saugrohr fast leer. Was ihm zur neuen Fuellung fehlt, soll in 80 ms nachstroemen; das gleicht
     * zugleich Fehler der Flaeche aus. fehlt [mg] = Unterschied je Hub * Zylinder * Volumen / (Hubraum * Liefergrad 0,75);
     * Hubraum aus der Bezugsluftmasse, 1,2 g/l: Volumen * 1,6 / Bezug. Durch 80 ms in 1/16 kg/h: * 0,72 */
    kgh += (mg - (int)f->s.maf_mg) * (g->sm_vol * 16 / ref) * 72 / 100;
    if (kgh < 0) kgh = 0;
    int hpa = (g->baro_on && e->baro ? e->baro * 10 : 1013) * (f->sm.pa >> 8) >> 10, fa = f->sm.fa >> 10, tk = 273 + f->s.iat_c;
    if (hpa < 500) hpa = 500;
    if (fa < 64) fa = 256;
    /* 0,8498 kg/h je 0,01 cm2 bei 1000 hPa und 20 Grad: 74 = 1000 / 0,8498 / 16 */
    int ar = kgh * 74 / hpa * 256 / fa * (2 * tk) / (293 + tk) - g->sm_isa * f->io.f.idle_duty / 1000;
    /* Kennlinie Klappe -> Flaeche umkehren */
    const curve_t *k = &g->sm_area;
    if (ar <= k->y[0]) return 1;
    for (int i = 1; i < NC; i++)
        if (k->x[i] > k->x[i-1] && ar <= k->y[i])
            return k->x[i-1] + (k->x[i] - k->x[i-1]) * (ar - k->y[i-1]) / (k->y[i] > k->y[i-1] ? k->y[i] - k->y[i-1] : 1);
    return 1000;
}

/* Zwischengas auf Anforderung des Getriebes ueber CAN: Klappe in 0,1 % aus denselben Modellen, 0 = keine Anforderung
 * oder kein Modell. Zeit, Pedal und Freigabe prueft tq_up in engine.c. */
static int can_gas(const fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    const engine_t *e = &f->e;
    int req = f->s.tq_up_ok ? f->s.tq_up_val : -1, plus, max = g->tq_up_nm;
    if (req <= 0 || !g->etc_on || g->tq_on != 2 || !g->sm_on || !g->tq_max_nm || f->hfm_fail || e->rpm < 500) return 0;
    if (g->tq_up_on == 2) {                                 /* Zieldrehzahl */
        int nmax = g->rm_nmax, n = e->rpm, vor = n + f->rm.s.rate * grenze(32000 / n, 6, 20) / 16;   /* 80 ms bei 4000/min voraus, darunter mehr: das Saugrohr leert sich je Hub */
        if (g->rev_limit && nmax > g->rev_limit - 300) nmax = g->rev_limit - 300;
        if (e->rev_kap && nmax > e->rev_kap - 300) nmax = e->rev_kap - 300;
        /* wie MED9.1: nur bei offener oder geregelter Kupplung (Getriebe 1, Byte 1, Bit 3-4) */
        if (!(f->can.ext_valid >> (CH_AUX1 - CH_EXT) & 1) || (f->can.ext[CH_AUX1 - CH_EXT] >> 3 & 3) > 1) return 0;
        if (req > nmax) req = nmax;
        plus = (req - vor) / 4;                             /* 1 Nm je 4 1/min, die Verlustmomente rechnet klappe() dazu */
        if (plus < -25) return 0;                           /* ueber dem Ziel: die Schubabschaltung bremst, darunter geht es weiter */
        plus = grenze(plus, 0, max ? max : 50);
    } else plus = max && req > max ? max : req;             /* 0 = ohne Grenze, wie Version 25 */
    return grenze(klappe(f, plus), 1, curve_get(&g->tq_up_tps, 100) * 10);
}

void revmatch(fw_t *f)
{
    revm_t *r = &f->rm;
    const cfg_t *g = f->e.cfg;
    engine_t *e = &f->e;
    if (!r->da) { rm_init(&r->s, e->rpm); r->da = 1; }
    int puls = g->fq_use == FQ_VSS && f->fq_ch && g->fq_ppkm >= 300;
    if (puls) tempo(f, g->fq_ppkm);
    else { r->v = f->s.vss_ok ? (f->s.vss > 300 ? 300 : f->s.vss) * 128 : 0; r->acc = 0; r->fq_gut = 0; }
    /* Kupplung wie beim Anlasser: st_kuppl = 2 heisst Pegel low bei getretenem Pedal. Bremse: beide Kontakte. */
    entprellt(&r->kup, &r->kup_n, ((RD(MPIO_DR) & MPIO_CLUTCH) != 0) != (g->st_kuppl == 2));
    entprellt(&r->bre, &r->bre_n, ((RD(SW_BLS_REG) & 0x8000) != 0) != (g->etc_brake_inv != 0) && (RD(SW_BTS_REG) & 0x8000));

    int log = g->rm_on == 3, grund = 0;
    if (g->rm_on && !log) {                                                 /* Voraussetzungen fuer ein Moment */
        if (!g->etc_on || f->etc.fault) grund = RM_B_EGAS;
        else if (g->tq_up_on || f->s.gear_can || g->st_kuppl == 3) grund = RM_B_AUTOMATIK;
        else if (!puls) grund = RM_B_TEMPO;
        else if (g->tq_on != 2 || !g->sm_on || !g->tq_max_nm) grund = RM_B_MODELL;
        else if (f->inhibit || !f->io.on || e->prot || e->ocut || e->sperre || f->hfm_fail || f->sf.mon_t || f->etc.wache
                 || e->tq_ret || (e->lim & (LIM_TC | LIM_TQ)) || (f->fault & (1 << AD_CLT))) grund = RM_B_INHIBIT;
    }
    unsigned p = g->etc_on ? f->etc.pedal : f->s.tps_pct * 10u, nmax = g->rm_nmax;
    if (g->rev_limit && nmax + 300u > g->rev_limit) nmax = g->rev_limit - 300;      /* Abstand zur Drehzahlgrenze */
    if (e->rev_kap && nmax + 300u > e->rev_kap) nmax = e->rev_kap - 300;
#define P256(x) ((x) * 256u + 500u) / 1000u                                 /* 0,1 % -> 100/256 % */
    p = P256(p);
    rm_in_t in = {
        .n = e->rpm, .v = r->v, .acc = r->acc, .pedal = p > 255 ? 255 : p, .clutch = r->kup, .brake = r->bre,
        .warm = f->s.clt_c >= g->rm_clt && !(f->fault & (1 << AD_CLT)),
        .enable = g->rm_on == 1 || log || (g->rm_on == 2 && (f->s.sw & SWB_GRAH)),
        .inhibit = grund != 0, .busy = e->lc_on || e->fs_on || e->als_on };
    rm_cal_t c = {
        .trig = g->rm_trig, .shift_en = g->rm_gaenge, .pedal_released = P256(g->rm_zu), .pedal_tap = P256(g->rm_tipp),
        .t_tap = g->rm_t_tipp, .t_clutch = g->rm_t_kuppl, .t_max = g->rm_t_max, .t_brake_dly = g->rm_t_bremse,
        .t_fail = log ? 0 : g->rm_t_pruef,                                  /* mitloggen: niemand gibt Gas */
        .t_tail = g->rm_t_nach, .t_lead = g->rm_t_vor, .t_delay = 2,
        .v_min = g->rm_vmin, .v_max = g->rm_vmax, .n_min = g->rm_nmin * 10, .n_max = nmax,
        .band = g->rm_band, .over = g->rm_ueber, .n_fail = g->rm_n_pruef * 10, .tq_rise = g->rm_nm, .tq_hold = g->rm_halt,
        .tol = g->gear_tol, .acc_max = 64 };
    for (int i = 0; i < GAENGE; i++) c.ratio[i] = gang_rpm(g, i);
    fw_atem();
    rm_out_t o;
    in.n = e->rpm;
    rm_step(&r->s, &c, &in, &o);
    fw_atem();
    /* Anforderung: Mindestklappe; hebt zugleich die Schubabschaltung auf und haelt den Leerlaufregler an */
    int dk = 0;
    if (o.active && !log) dk = grenze(klappe(f, o.torque_add), 1, 400);
    if (g->tq_up_on) dk = can_gas(f);
    r->dk = dk;
    e->rm_dk = (dk + 9) / 10;
    r->frei = o.release && !log ? g->rm_nm + g->rm_reserve : 0;
    r->ziel = o.target; r->dnm = o.torque_add;
    unsigned b = grund && in.enable ? grund : r->s.block;
    r->st = r->s.state | b << 2 | r->kup << 6 | r->bre << 7;
    r->gang = r->s.gear | r->s.trig << 4;
}
