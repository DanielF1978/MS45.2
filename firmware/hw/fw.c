#include "fw.h"

IN_FLASH int16_t ntc_get(const ntc_t *c, uint16_t x)
{
    if (x <= c->x[0]) return c->y[0];
    for (int i = 1; i < NNTC; i++)
        if (x <= c->x[i])
            return c->y[i-1] + (c->y[i] - c->y[i-1]) * (x - c->x[i-1]) / (c->x[i] - c->x[i-1]);
    return c->y[NNTC-1];
}

static uint32_t time32(fw_t *f)
{   /* 16-Bit-TCR1 auf 32 Bit erweitern; Aufruf mindestens alle 26 ms */
    uint16_t t = tpu_tcr1(TPU_A);
    f->now += (uint16_t)(t - f->last16);
    f->last16 = t;
    return f->now;
}

static uint32_t module(const out_t *o) { return o->ign ? TPU_B : TPU_A; }

static int inverted(const fw_t *f, const out_t *o)
{ return o->ign ? f->e.cfg->ign_invert : f->e.cfg->inj_invert; }

static void command(fw_t *f, const out_t *o, uint16_t control, uint32_t t)
{ tpu_oc(module(o), o->ch, control, (uint16_t)(t + (o->ign ? f->off_b : 0))); }

IN_FLASH static void force_off(fw_t *f, const out_t *o)
{ command(f, o, inverted(f, o) ? OC_FORCE_HIGH : OC_FORCE_LOW, f->now); }

/* Ende fuer die Hardware: nie weiter als HORIZON voraus. Haengt die Software, ist jeder
 * Ausgang deshalb nach spaetestens 9,8 ms von selbst aus (Zuendung: nach dwell_max). */
static uint32_t limit(uint32_t now, uint32_t end)
{ return (int32_t)(end - now) > HORIZON ? now + HORIZON : end; }

static uint32_t cap_dwell(const fw_t *f, const out_t *o, uint32_t end)
{
    uint32_t max = o->t_on + f->e.cfg->dwell_max_us * TICKS_PER_MS / 1000;
    return o->ign && (int32_t)(end - max) > 0 ? max : end;
}

/* Ein Ausgang folgt dem geplanten Puls k des Kerns.
 * Ein Puls beginnt erst, wenn seine Zeit da ist, und immer zusammen mit seinem Ende.
 * Nachfuehren heisst nur noch: das Ende verschieben, ohne den Pegel anzufassen
 * (ein schon beendeter Puls kann dadurch nicht neu beginnen). */
static void output(fw_t *f, out_t *o, const chan_t *k)
{
    uint32_t now = f->now;
    int inv = inverted(f, o);
    int same = k->t_on == o->k_on || k->target == o->target;

    if (o->st == O_ON) {
        if ((int32_t)(now - o->prog) >= 0) {           /* die Hardware hat den Puls beendet */
            o->st = O_LOW; o->done_off = o->prog - o->shift;
        } else {
            if (!same) return;                         /* neuer Puls: erst diesen zu Ende bringen */
            o->k_on = k->t_on; o->target = k->target;
            uint32_t end = limit(now, cap_dwell(f, o, k->t_off + o->shift));
            if (end == o->prog || (int32_t)(o->prog - now) <= NEAR) return;
            if ((int32_t)(k->t_off + o->shift - now) > HORIZON && (int32_t)(o->prog - now) > HORIZON / 2)
                return;                                /* lange Einspritzung: noch nicht noetig */
            o->prog = end;
            command(f, o, inv ? OC_HIGH_AT_MATCH : OC_LOW_AT_MATCH, end);
            return;
        }
    }
    /* O_LOW */
    if (k->state == CH_IDLE) return;
    uint32_t shift;
    if (same) {
        /* schon erledigt; Ausnahme: die Einspritzung wurde nach dem Ende noch verlaengert */
        if (o->ign || (int32_t)(k->t_off - o->done_off) <= 0) return;
        shift = now - o->done_off;
    } else {
        if ((int32_t)(now - k->t_on) < 0) return;      /* noch nicht dran */
        if ((int32_t)(k->t_off - now) <= 0) {          /* komplett verpasst: nicht nachholen */
            f->late++; o->k_on = k->t_on; o->target = k->target; o->done_off = k->t_off; return;
        }
        shift = o->ign ? 0 : now - k->t_on;            /* Funke zur Planzeit, Menge in voller Laenge */
    }
    o->k_on = k->t_on; o->target = k->target; o->shift = shift; o->t_on = now; o->st = O_ON;
    o->prog = limit(now, cap_dwell(f, o, k->t_off + shift));
    command(f, o, inv ? OC_PULSE_LOW : OC_PULSE_HIGH, o->prog);
}

/* Rohwerte in physikalische Groessen. Unplausibel -> Ersatzwert und Bit in fault. */
KLEIN static void sensors(fw_t *f, int first)
{
    const cfg_t *g = f->e.cfg;
    uint16_t raw[AD_N];
    f->fault = 0;
    for (int i = 0; i < AD_N; i++) {
        raw[i] = adc_read(&f->adc, i);
        if (first) f->filt[i] = raw[i] * 8;
        else f->filt[i] += raw[i] - f->filt[i] / 8;
        if (i < AD_KL15 && (raw[i] < 10 || raw[i] > 1020)) f->fault |= 1 << i;   /* Kurzschluss oder Kabelbruch */
    }
    /* Temperaturen aendern sich langsam: alle 8 ms rechnen, der Ersatzwert gilt sofort */
    unsigned takt = f->takt & 7;
    if (f->fault & (1 << AD_CLT)) f->s.clt_c = 40;
    else if (first || takt == 0) f->s.clt_c = ntc_get(&g->clt_ntc, f->filt[AD_CLT] / 8);
    if (f->fault & (1 << AD_IAT)) f->s.iat_c = 20;
    else if (first || takt == 4) f->s.iat_c = ntc_get(&g->iat_ntc, f->filt[AD_IAT] / 8);
    if (!first) fw_service(f);
    int kpa = 100;
    if (!(f->fault & (1 << AD_MAP))) {
        int32_t p = g->map_kpa0 + (g->map_kpa1023 - g->map_kpa0) * (int32_t)raw[AD_MAP] / 1023;
        kpa = p < 0 ? 0 : p;
    }
    f->s.map_kpa = kpa; f->s.map_fail = (f->fault & (1 << AD_MAP)) != 0;
    f->s.tps_pct = 10;                       /* Ersatz ueber der Schubschwelle: keine Abschaltung */
    if (!(f->fault & (1 << AD_TPS)) && g->tps_adc100 != g->tps_adc0) {
        int32_t p = ((int32_t)raw[AD_TPS] - g->tps_adc0) * 100 / ((int32_t)g->tps_adc100 - g->tps_adc0);
        f->s.tps_pct = p < 0 ? 0 : p > 100 ? 100 : p;
    }
    f->s.vbat_mv = f->fault & (1 << AD_VBAT) ? 12000
                 : (uint32_t)(f->filt[AD_VBAT] / 8) * g->vbat_mv1023 / 1023;
    f->kl15_mv = (uint32_t)(f->filt[AD_KL15] / 8) * g->vbat_mv1023 / 1023;   /* gleicher Teiler wie vbat */
}

/* Luftmassenmesser, Aufruf je ms. Gemittelt wird die Luftmasse (nicht die Spannung) ueber die Dauer
 * eines Ansaugtakts, wie beim BMW-Programm. */
static void hfm(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    unsigned raw = adc_read(&f->adc, AD_HFM), i = raw >> 2, rpm = f->e.rpm;
    unsigned n = g->hfm_ncyl ? g->hfm_ncyl : f->e.zyl ? f->e.zyl : 4;
    f->hfm_raw = raw;
    if (raw < g->hfm_raw_min || raw > g->hfm_raw_max) {
        if (f->hfm_bad < 200) f->hfm_bad++;                    /* kurz: letzten Wert halten */
    } else {
        int32_t q = g->hfm_curve[i];
        if (i < HFM_N - 1) q += ((int32_t)g->hfm_curve[i + 1] - q) * (int)(raw & 3) / 4;
        f->hfm_sum += q; f->hfm_n++; f->hfm_bad = 0;
    }
    uint32_t window = rpm ? 120000u / (rpm * n) : 10;          /* ms */
    window = window < 5 ? 5 : window > 100 ? 100 : window;
    if (f->hfm_n >= window) { f->maf_q32 = f->hfm_sum / f->hfm_n; f->hfm_sum = 0; f->hfm_n = 0; }
    /* Motor dreht, aber es stroemt nichts: Versorgung oder Signalleitung weg */
    if (rpm >= g->crank_rpm && f->maf_q32 < 2 * 32) { if (f->hfm_dead < 500) f->hfm_dead++; }
    else f->hfm_dead = 0;
    if (!f->io.on) f->hfm_fail = 0;
    else if (g->load_mode == LM_HFM && (f->hfm_bad >= 200 || f->hfm_dead >= 500)) f->hfm_fail = 1;

    uint32_t mg = rpm ? (uint32_t)f->maf_q32 * 3125u / (3u * rpm * n) : 0;    /* 1e6 * 120 / (3600 * 32) */
    mg = mg > 65535 ? 65535 : mg;
    uint32_t ref = g->air_ref_mg ? g->air_ref_mg : 1, pct = mg * 100u / ref;
    if (f->hfm_fail) {
        pct = g->last2 == L2_MAP && !f->s.map_fail ? f->s.map_kpa : map_get(&g->hfm_fb, rpm, f->s.tps_pct);
        mg = pct * ref / 100u;
    }
    if (g->sm_on) {
        saugrohr(f);
        f->s.map_kpa = (f->sm.p + 80) / 160; f->s.map_fail = 0;             /* Modell statt Saugrohrdruckfuehler */
        if (g->sm_on == SM_FUEHRT && rpm) {
            mg = (uint32_t)f->sm.kgh * 3125u / (3u * rpm * n);
            pct = mg * 100u / ref;
        }
    }
    f->s.maf_mg = mg; f->s.load_pct = pct > 65535 ? 65535 : pct; f->s.hfm_fail = f->hfm_fail;
}

/* nur die beiden Nockeneingaenge: andere Kanaele gehoeren Ausgaengen */
static int cam_channel(const cfg_t *g) { return g->cam_ch == 10 || g->cam_ch == 12 ? g->cam_ch : 0; }

/* Schalter lesen (alle 2 ms): betaetigt = Eingang high bzw. ueber 2,5 V, mit inv umgekehrt. 20 ms entprellt. */
IN_FLASH static int sw_read(const fw_t *f, const sw_t *w)
{
    int x;
    switch (w->src) {
    case SW_CLUTCH:     x = (RD(MPIO_DR) & MPIO_CLUTCH) != 0; break;
    case SW_BRAKE:      x = RD(SW_BLS_REG) >> 15; break;
    case SW_BRAKE_TEST: x = RD(SW_BTS_REG) >> 15; break;
    case SW_AN1:        x = adc_read(&f->adc, AD_SW1) > 512; break;
    case SW_AN2:        x = adc_read(&f->adc, AD_SW2) > 512; break;
    case SW_CAN:        /* ohne gueltigen Empfang nie betaetigt, auch nicht invertiert */
        if (!(f->can.ext_valid & (1 << (CH_SWITCH - CH_EXT)))) return 0;
        x = (f->can.ext[CH_SWITCH - CH_EXT] >> (w->arg & 15)) & 1; break;
    case SW_ON:         x = 1; break;
    case SW_MFL:        x = (w->arg & 3 ? f->bus.tasten : f->bus.mfl_an) >> (w->arg & 3) & 1; break;
    case SW_PIN:        x = f->bus.st >> (w->arg & 1 ? 7 : 6) & 1; break;
    default:            return 0;
    }
    return x ^ (w->inv & 1);
}

/* Gang eines ZF 8HP aus Turbinen- und Abtriebsdrehzahl. Die Schwellen liegen zwischen den Uebersetzungen beider
 * Generationen (4,71 3,14 2,11 1,67 1,29 1,00 0,84 0,67 bzw. 5,00 3,20 2,14 1,72 1,31 1,00 0,82 0,64).
 * anzeige: Byte 2 aus 0x3FD; nur D (0x8x) ergibt einen Vorwaertsgang. */
IN_FLASH static int gang_8hp(int turbine, int abtrieb, int anzeige)
{
    static const uint16_t ab[7] = { 3900, 2600, 1900, 1490, 1150, 915, 745 };
    if ((anzeige & 0xE0) != 0x80 || abtrieb < 150 || turbine <= 0) return 0;
    int32_t r = (int32_t)turbine * 1000 / abtrieb;
    if (r > 6000 || r < 500) return 0;
    int g = 1;
    while (g < 8 && r <= ab[g - 1]) g++;
    return g;
}

IN_FLASH static void switches(fw_t *f)
{
    const cfg_t *g = f->e.cfg;
    const sw_t *w[NSW] = { &g->sw_lc, &g->sw_pit, &g->sw_fs, &g->sw_map, &g->sw_tc, &g->sw_als, &g->sw_aux };
    for (int i = 0; i < NSWG; i++) {
        const sw_t *q = i < NSW ? w[i] : i < NSW + NSW2 ? &g->sw_neu[i - NSW] : &g->sw_ron;
        int alt = (f->s.sw >> i) & 1;
        if (!q->src && !alt) { f->sw_t[i] = 0; continue; }          /* unbenutzt */
        int x = sw_read(f, q);
        if (x == alt) f->sw_t[i] = 0;
        else if (++f->sw_t[i] >= 10) { f->s.sw ^= 1 << i; f->sw_t[i] = 0; }
        if ((i & 3) == 3) fw_atem();
    }
    fw_atem();
    int16_t v = f->can.ext[CH_VSS - CH_EXT];
    f->s.vss_ok = (f->can.ext_valid >> (CH_VSS - CH_EXT)) & 1;
    f->s.vss = v < 0 ? 0 : v;
    unsigned hz10 = f->sf.fq_hz10;
    if (f->fq_ch && g->fq_use == FQ_VSS && g->fq_ppkm) { f->s.vss_ok = 1; f->s.vss = (hz10 * 360u + g->fq_ppkm / 2) / g->fq_ppkm; }

    /* Groessen vom CAN; ohne gueltigen Empfang gelten sie nicht */
    const int16_t *x = f->can.ext;
    unsigned ok = f->can.ext_valid;
#define GOT(ch) (ok & (1u << ((ch) - CH_EXT)))
#define VAL(ch) x[(ch) - CH_EXT]
    f->s.gear_can = !GOT(CH_GEAR) ? 0 : VAL(CH_GEAR) == -2 ? GANG_R : VAL(CH_GEAR) > 0 ? VAL(CH_GEAR) : 0;   /* -2 = R */
    f->s.egt_ok = GOT(CH_EGT) != 0; f->s.egt = VAL(CH_EGT);
    f->s.whl_ok = GOT(CH_WFL) && GOT(CH_WFR) && GOT(CH_WRL) && GOT(CH_WRR);
    for (int i = 0; i < 4; i++) f->s.whl[i] = x[CH_WFL - CH_EXT + i] < 0 ? 0 : x[CH_WFL - CH_EXT + i];

    f->s.tq_ok = GOT(CH_TQRED) != 0; f->s.tq_val = VAL(CH_TQRED);
    f->s.tq_up_ok = GOT(CH_TQUP) != 0; f->s.tq_up_val = VAL(CH_TQUP);
#define SPEZ(ch) (f->can.spez_ok >> ((ch) - CH_TQAIR) & 1)
    f->s.tq_air_ok = SPEZ(CH_TQAIR); f->s.tq_air_val = f->can.spez[0];
    /* 8HP: angezeigter Gang aus 0x3FD (nur in D), sonst aus Turbine / Abtrieb */
    if (!f->s.gear_can && SPEZ(CH_NGANZ) && GOT(CH_WAHL) && (VAL(CH_WAHL) & 0xE0) == 0x80) {
        int g8 = f->can.spez[CH_NGANZ - CH_TQAIR];
        if (g8 >= 1 && g8 <= 8) f->s.gear_can = g8;
    }
    if (!f->s.gear_can && SPEZ(CH_NTURB) && SPEZ(CH_NABTR))     /* 8HP: Gang aus Turbine / Abtrieb */
        f->s.gear_can = gang_8hp(f->can.spez[CH_NTURB - CH_TQAIR], f->can.spez[CH_NABTR - CH_TQAIR],
                                 GOT(CH_WAHL) ? VAL(CH_WAHL) : 0x80);
    if (g->tq_up_on == 2) {                            /* VW: Momente indiziert, 6 = erster ohne Freilauf, 7 = R, 8 = sechster, 9 = siebter */
        if (f->s.tq_val > 0) { int nm = f->s.tq_val - (int)f->e.tql_nm; f->s.tq_val = nm < 0 ? 0 : nm; }
        unsigned x = f->s.gear_can;
        f->s.gear_can = x < 6 ? x : x == 6 ? 1 : x == 8 ? 6 : x == 9 ? 7 : 0;
    }

    int32_t eth = -1;                                  /* Ethanolanteil */
    if (f->fq_ch && g->fq_use == FQ_ETH) {             /* 50 Hz = 0 %, 150 Hz = 100 %; darueber meldet der Sensor Fehler */
        if (hz10 >= 450 && hz10 <= 1600) { eth = ((int)hz10 - 500) / 10; eth = eth < 0 ? 0 : eth > 100 ? 100 : eth; }
    } else if (g->ff_src == FF_CAN) { if (GOT(CH_ETH)) eth = VAL(CH_ETH); }
    else if (g->ff_src == FF_AN1 || g->ff_src == FF_AN2) {
        int raw = adc_read(&f->adc, g->ff_src == FF_AN1 ? AD_SW1 : AD_SW2);
        if (raw >= 20 && raw <= 1000 && g->ff_adc100 != g->ff_adc0) {
            eth = (raw - (int)g->ff_adc0) * 100 / ((int)g->ff_adc100 - (int)g->ff_adc0);
            eth = eth < 0 ? 0 : eth > 100 ? 100 : eth;
        }
    }
    f->s.eth_ok = eth >= 0 && eth <= 100; f->s.eth = f->s.eth_ok ? eth : 0;
}

static fw_t *laeuft;                    /* welcher Aufbau rechnet gerade (fuer ec_pause und fw_atem) */

IN_FLASH void fw_init(fw_t *f, const cfg_t *cfg)
{
    laeuft = 0;
    uint8_t *p = (uint8_t *)f;
    for (unsigned i = 0; i < sizeof *f; i++) p[i] = 0;
    ec_init(&f->e, cfg);
    tpu_init_module(TPU_A);
    tpu_init_module(TPU_B);
    /* ALLE Zuend- und Einspritzausgaenge zuerst auf "aus", auch die unbenutzten: ein offener
     * Eingang an einer Zuendspule mit eigener Endstufe darf nicht entstehen. */
    for (int m = 0; m < 2; m++)
        for (int ch = 0; ch < MAXCYL; ch++) {
            out_t x = { .ign = m, .ch = ch };
            force_off(f, &x);
            tpu_channel(module(&x), ch, FN_OC, 0, m ? PRIO_HIGH : PRIO_MID);
            force_off(f, &x);
        }
    for (int i = 0; i < NOUT; i++) {
        out_t *o = &f->o[i];
        o->ign = i < MAXCYL; o->cyl = i % MAXCYL;
        o->ch = (o->ign ? cfg->ch_ign[o->cyl] : cfg->ch_inj[o->cyl]) % MAXCYL;
    }
    tpu_nitc_init(TPU_A, CRANK_CH, cfg->crank_rising);
    for (int k = 0; k < 2; k++) {                      /* die beiden Nockeneingaenge 10 und 12 */
        int ch = 10 + 2 * k, rise = -1;
        for (int i = 0; i < 2; i++) if (cfg->vvt_ch[i] == ch) rise = cfg->vvt_rising[i] != 0;
        if (cfg->cam_on && cam_channel(cfg) == ch) rise = cfg->cam_rising != 0;
        if (rise < 0 && cfg->fq_use && cfg->fq_ch == ch) { rise = 1; f->fq_ch = ch; }     /* nur ein sonst freier Eingang */
        if (rise >= 0) { tpu_nitc_init(TPU_A, ch, rise); f->cam_mask |= 1 << ch; }
    }
    adc_init(&f->adc, cfg);
    /* TPU_B hat eine eigene Zeitbasis: Versatz messen */
    uint16_t a1 = tpu_tcr1(TPU_A), b = tpu_tcr1(TPU_B), a2 = tpu_tcr1(TPU_A);
    f->off_b = (uint16_t)(b - (uint16_t)(a1 + (uint16_t)(a2 - a1) / 2));
    f->last16 = a2;
    f->now = 0x10000u | a2;
    for (uint32_t t = f->now; f->now - t < TICKS_PER_MS; ) time32(f);    /* erste Wandlung abwarten */
    sensors(f, 1);
    f->hfm_raw = adc_read(&f->adc, AD_HFM);
    io_init(&f->io, cfg);
    f->io.o.off_b = f->off_b;
    etc_init(&f->etc, cfg);
    lam_init(&f->lam, cfg, &f->io.o);                  /* nach io_init: freie Ausgaenge bekannt */
    knk_init(&f->knk, &f->e);
    can_init(&f->can, cfg);
    nk_init(f);
    gpo_init(f);
    serie_init(f);
    if (cfg->fq_use == FQ_VSS && cfg->fq_ch == FQ_X4_22) f->fq_ch = FQ_X4_22;
    bus_init(f);
    f->next_ms = time32(f) + TICKS_PER_MS;
}

/* K-Line, dazu BSD und Lenkradtasten, falls eingerichtet */
__attribute__((noinline)) static void abholen(fw_t *f)
{
    if (f->poll) f->poll(f->poll_arg);
    if (f->bus.m && (RD(TPU_B + CISR) & f->bus.m)) bus_poll(f);
}
#define POLL() abholen(f)

/* Zahnflanken und Nockensignale abholen; 1 = es gab eines. Laeuft sehr oft und meist ohne Ergebnis:
 * deshalb nur ein Registerzugriff fuer alle drei Eingaenge. */
__attribute__((noinline)) static int events(fw_t *f)
{
    unsigned da = RD(TPU_A + CISR) & (f->cam_mask | 1u << CRANK_CH);
    if (!da) return 0;
    WR(TPU_A + CISR, ~da);                                   /* 0 schreiben loescht, 1 laesst stehen */
    if (da & (1u << CRANK_CH)) {
        uint16_t cap = RD(PRAM(TPU_A, CRANK_CH, 0x0A));      /* LAST_TRANS_TIME */
        uint32_t now = time32(f);
        ec_tooth(&f->e, now - (uint16_t)(f->last16 - cap));
        sim_cost(14);
    }
    for (int ch = 10; ch <= 12; ch += 2) {
        if (!(da & (1u << ch))) continue;
        const cfg_t *g = f->e.cfg;
        uint16_t cap = RD(PRAM(TPU_A, ch, 0x0A));
        uint32_t now = time32(f);
        uint32_t t = now - (uint16_t)(f->last16 - cap);
        if (f->fq_ch == ch) { f->sf.fq_z++; f->sf.fq_t = t; continue; }
        if (g->cam_on && cam_channel(g) == ch) ec_cam(&f->e, t);
        for (int i = 0; i < 2; i++)
            if (g->vvt_ch[i] == ch) func_cam_edge(&f->io.f, g, i, ec_angle(&f->e, t));
    }
    return 1;
}

/* Kurzwege (sparen bei hoher Drehzahl viel Zeit): nichts laeuft und nichts Neues steht an, oder der Puls laeuft
 * und sein Ende steht schon richtig in der Hardware. Solange das Ende noch weiter als "weit" (vier Zaehne) weg
 * ist, genuegt es auf 25 us genau: die letzten Zaehne davor fuehren es ohnehin exakt nach. */
static inline int ruhig(const out_t *o, const chan_t *k, uint32_t now, int32_t weit)
{
    if (o->st == O_LOW) return k->state == CH_IDLE || (o->ign && (k->t_on == o->k_on || k->target == o->target));
    int32_t rest = (int32_t)(o->prog - now), neu = (int32_t)(k->t_off + o->shift - o->prog);
    if (rest <= 0 || (neu && (rest <= weit || neu > 63 || neu < -63))) return 0;
    return o->ign ? k->t_on == o->k_on || k->target == o->target : k->t_on == o->k_on && k->target == o->target;
}

/* Die geplanten Pulse an die TPU geben. o[0..5] = Zuendung, o[6..11] = Einspritzung je Zylinder.
 * Angesehen werden nur Kanaele, auf denen der Kern etwas plant oder die Hardware noch einen Puls hat. */
__attribute__((noinline)) static void outputs(fw_t *f)
{
    out_t *o = f->o;
    if (f->inhibit || !f->io.on || (f->io.f.err & CE_ENGINE)) {
        if (!f->held)
            for (int i = 0; i < NOUT; i++) if (o[i].cyl < f->e.ncyl) { force_off(f, &o[i]); o[i].st = O_LOW; }
        f->held = 1; f->an = 0;
        return;
    }
    f->held = 0;
    uint32_t now = f->now;
    int32_t weit = f->e.per < HORIZON / 4 ? 4 * f->e.per : HORIZON;
    const chan_t *k = f->e.ign;                              /* inj[] liegt direkt dahinter */
    for (unsigned rest = f->e.offen | f->an; rest; rest &= rest - 1) {
        int i = 31 - __builtin_clz(rest & -rest);
        if (ruhig(o + i, k + i, now, weit)) continue;
        output(f, o + i, k + i);
        if (o[i].st == O_ON) f->an |= 1u << i; else f->an &= ~(1u << i);
    }
}
_Static_assert(__builtin_offsetof(engine_t, inj) == __builtin_offsetof(engine_t, ign) + MAXCYL * sizeof(chan_t), "ign und inj muessen hintereinander liegen");

void fw_service(fw_t *f) { if (events(f)) outputs(f); }

/* Zwischen den Teilschritten der 1-ms-Aufgabe: die TPU merkt sich nur die letzte Flanke, eine
 * lange Aufgabe darf sie deshalb nicht verpassen. Nach einer Flanke sofort die Ausgaenge
 * nachfuehren und now neu setzen: der Kern darf nie eine Zeit vor seinem letzten Zahn sehen
 * (er hielte das fuer Stillstand). */
static uint32_t zwischen(fw_t *f) { fw_service(f); return f->now; }
#define ZWISCHEN() now = zwischen(f)

/* dasselbe fuer Module, die selbst zwischendurch pausieren oder warten */
void fw_pause(void *a)
{
    fw_t *f = a;
    POLL();
    fw_service(f);
}

void ec_pause(engine_t *e)              /* Haltepunkte mitten in ec_1ms (engine.c) */
{
    if (laeuft && e == &laeuft->e) fw_pause(laeuft);
}

int fw_flanke(void) { return laeuft && (RD(TPU_A + CISR) & (laeuft->cam_mask | 1u << CRANK_CH)); }

void fw_atem(void) { if (laeuft) fw_pause(laeuft); }

KLEIN void fw_step(fw_t *f)
{
    laeuft = f;
    if (f->bus.m) POLL();
    fw_service(f);
    uint32_t now = time32(f);
    if ((int32_t)(now - f->next_ms) >= 0) {
        f->next_ms += TICKS_PER_MS;
        if ((int32_t)(now - f->next_ms) > (int32_t)(10 * TICKS_PER_MS)) f->next_ms = now;    /* ueberlastet: Rueckstand nicht aufsummieren */
        unsigned takt = f->takt = f->takt >= 39 ? 0 : f->takt + 1;      /* 40 = durch 8 und 10 teilbar */
        sensors(f, 0);
        POLL();                               /* ein Zeichen dauert 0,29 ms */
        ZWISCHEN();
        const uint16_t raw[4] = { adc_read(&f->adc, AD_TPS), adc_read(&f->adc, AD_TPS2),
                                  adc_read(&f->adc, AD_PPS1), adc_read(&f->adc, AD_PPS2) };
        f->etc.blip = !f->e.blip ? 0 : f->rm.dk ? f->rm.dk : f->e.cfg->tq_up_on ? f->e.blip * 10 : 0;
        etc_1ms(&f->etc, f->e.cfg, raw, f->s.vbat_mv, f->io.on, f->io.on && !f->inhibit, f->io.f.idle_duty);
        f->s.pedal_pct = f->etc.wunsch / 10;
        f->s.etc_fault = f->etc.fault;
        ZWISCHEN();
        hfm(f);
        ZWISCHEN();
        if (takt & 1) switches(f);
        POLL();
        ZWISCHEN();
        ec_1ms(&f->e, &f->s, now);
        ZWISCHEN();
        io_1ms(&f->io, f->e.cfg, &f->e, &f->s, f->kl15_mv, (f->fault & (1 << AD_MAP)) | f->hfm_fail, f->fault & (1 << AD_CLT), f->inhibit, now);
        POLL();
        ZWISCHEN();
        if (takt % 5 == 0) {                  /* die Sonden abwechselnd, jede alle 10 ms */
            uint16_t lr[4] = { adc_read(&f->adc, AD_LAM1), adc_read(&f->adc, AD_LAM2),
                                     adc_read(&f->adc, AD_RI1), adc_read(&f->adc, AD_RI2) };
            if (f->e.cfg->lam_src == LQ_CAN)  /* Lambda * 1000 in AUX2 und AUX3, 0 = kein Empfang */
                for (int i = 0; i < 2; i++) lr[i] = f->can.ext_valid >> (CH_AUX2 - CH_EXT + i) & 1 ? f->can.ext[CH_AUX2 - CH_EXT + i] : 0;
            lam_5ms(&f->lam, f->e.cfg, &f->io.o, &f->e, &f->s, lr, f->io.on && !f->inhibit, now);
            ZWISCHEN();
        }
        if (takt % 4 == 1) { klopf_4ms(f); knk_4ms(&f->knk, &f->e, &f->s, now); }
        POLL();
        ZWISCHEN();
        can_1ms(f);
        ZWISCHEN();
        gpo_1ms(f);
        POLL();
        ZWISCHEN();
        if (takt % 10 == 7) { nk_10ms(f); ZWISCHEN(); }
        if (takt % 5 == 2) prot_5ms(f);
        POLL();
        ZWISCHEN();
        serie_1ms(f);
        POLL();
        ZWISCHEN();
        sim_cost(36);
    }
    io_fast(&f->io, now);
    fw_service(f);
    knk_run(&f->knk, &f->e, &f->s, &f->adc, AD_KNK, now);
    events(f);
    outputs(f);
}
