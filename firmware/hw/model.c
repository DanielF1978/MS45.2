/* Verhaltensmodell der beiden TPUs (nur NITC und OC, wie in den Programming Notes gelesen)
 * und ein 36-1-Geberrad. Prueft die Logik der Software, nicht die echte Hardware. */
#include <math.h>
#include <setjmp.h>
#include <stdlib.h>
#include <string.h>
#include "fw.h"
#include "kline.h"

#define NEV 400000
typedef struct { double us, angle; int mod, ch, level; } ev_t;
ev_t ev[NEV]; int nev;

static uint16_t reg[2][0x200];
static fw_t F;
static struct { int an, bit, z[20]; double rise, tief, tx; } bsd;
static uint16_t mios[0x800];                    /* MIOS1 */
uint8_t sim_atic[8][4]; uint32_t sim_atic_n;    /* letzte Telegramme an die Endstufen */
uint32_t sim_es_offen, sim_es_kurz; int sim_es_tot;     /* gestoerte Endstufen, Bausteine stumm */
void atic_xfer(const uint8_t *tx, uint8_t *rx, int n)
{
    static const int ab[4] = { 9, 8, 1, 0 };
    int vor = sim_atic[(sim_atic_n - 1) & 7][1] >> 4;
    if (rx) for (int i = 0; i < n; i++) {
        rx[i] = sim_es_tot ? 0xFF : i >= 2 ? tx[i - 2] : 0xF0;
        if (!sim_es_tot && i < 2 && vor >= 2 && vor <= 5)
            for (int p = 0; p < 4; p++) {
                int k = (i ? 0 : 16) + ab[vor - 2] + 2 * p, z = sim_es_offen >> k & 1 ? 1 : sim_es_kurz >> k & 1 ? 2 : 3;
                rx[i] = (rx[i] & ~(3 << 2 * p)) | z << 2 * p;
            }
    }
    memcpy(sim_atic[sim_atic_n++ & 7], tx, n);
    sim_cost(12);
}
int sim_mpio(void) { return mios[0x100 / 2]; }
int sim_mpio_ddr(void) { return mios[0x102 / 2]; }
int sim_mios(int off) { return mios[off / 2]; }
void sim_mios_set(int off, int v) { mios[off / 2] = v; }
/* Antwortmodell fuer CJ120 und CJ125 (sim_cj_typ 125: Kennung 0x63, zweites INIT-Register) und Klopfbaustein */
uint8_t sim_cj_typ[2] = { 120, 120 }, sim_cj_init2[2];
uint8_t sim_cj_init[2], sim_cj_diag[2] = { 0xFF, 0xFF }, sim_cj_dead[2];
uint8_t sim_knk_tx[5]; uint32_t sim_knk_n;
void cj_xfer(uint16_t cs, uint16_t tx, uint16_t *rx)
{
    int i = cs == 0x0200;
    uint8_t c = tx >> 8, r = 0;
    if (!(mios[0x102 / 2] & cs)) { if (rx) *rx = 0xFFFF; return; }   /* Chip Select nicht getrieben */
    int neu = sim_cj_typ[i] == 125;
    if (!neu && (c == 0x5A || c == 0x7E)) { if (rx) *rx = 0x2900; return; }                 /* unbekannter Befehl: INSTR_F */
    if (c == 0x48) r = neu ? 0x63 : 0x19 + i;
    else if (c == 0x5A) r = sim_cj_init2[i] = tx & 0x7F;
    else if (c == 0x7E) r = sim_cj_init2[i];
    else if (c == 0x78) r = sim_cj_diag[i];
    else if (c == 0x56) r = sim_cj_init[i] = tx & 0xFF;
    else if (c == 0x6C) r = sim_cj_init[i];
    if (rx) *rx = sim_cj_dead[i] ? 0xFFFF : 0x2800 | r;
    sim_cost(6);
}
void knk_xfer(const uint8_t *tx, int n)
{
    memcpy(sim_knk_tx, tx, n < 5 ? n : 5); sim_knk_n++;
    sim_cost(15);
}
static uint16_t areg[2][0x200];                 /* QADC-Register */
uint16_t sim_an[2][64];                         /* anliegende Spannung als Wandlerwert */
static double kill_us; static jmp_buf dead;     /* Absturz der Software zu diesem Zeitpunkt */
static struct { int pin, pending, level_at_match, hsr_busy; uint16_t match; double hsr_due; } c[2][16];
static double t_us, th = 33.0, tick_done;
static const double *P_t, *P_rpm; static int P_n;
static double osc, noise, comp = 2.0;     /* Verdichtungen je Umdrehung */
static const uint16_t off[2] = { 60000, 12345 };    /* verschiedene Zeitbasen, mit Ueberlauf */

static uint16_t tcr(int m, double us) { return (uint16_t)((uint64_t)(us * 2.5) + off[m]); }
static int field(int m, int hi, int ch, int width)
{
    int per = 16 / width, words = 16 / per;
    return (reg[m][(hi + 2 * (words - 1 - ch / per)) / 2] >> ((ch % per) * width)) & ((1 << width) - 1);
}
static double rpm_at(double us)
{
    double ms = us / 1000;
    if (ms <= P_t[0]) return P_rpm[0];
    for (int i = 1; i < P_n; i++)
        if (ms <= P_t[i]) return P_rpm[i-1] + (P_rpm[i] - P_rpm[i-1]) * (ms - P_t[i-1]) / (P_t[i] - P_t[i-1]);
    return P_rpm[P_n-1];
}
static void setpin(int m, int ch, int lv)
{
    if (c[m][ch].pin == lv) return;
    c[m][ch].pin = lv;
    if (nev < NEV) ev[nev++] = (ev_t){ t_us, th, m, ch, lv };
}
static void capture(double us)
{
    if (field(0, CFSR0, CRANK_CH, 4) != FN_NITC || !field(0, CPR0, CRANK_CH, 2)) return;
    reg[0][(0x100 + CRANK_CH * 16 + 0x0A) / 2] = tcr(0, us);
    reg[0][CISR / 2] |= 1 << CRANK_CH;
}
static void service(int m, int ch)
{
    int hsr = field(m, HSRR0, ch, 2);
    uint16_t *p = &reg[m][(0x100 + ch * 16) / 2];
    reg[m][(HSRR0 + (ch < 8 ? 2 : 0)) / 2] &= ~(3 << ((ch % 8) * 2));
    c[m][ch].hsr_busy = 0;
    if (hsr == 2 && field(m, CFSR0, ch, 4) == FN_PWM) { bsd.an = 1; bsd.rise = t_us; bsd.tief = 0; }
    if (hsr != 1 || field(m, CFSR0, ch, 4) != FN_OC) return;
    if (field(m, HSQR0, ch, 2) & 2) {                  /* nur Zeit kopieren */
        reg[m][0x1EC / 2] = tcr(m, t_us);
        reg[m][CISR / 2] |= 1 << ch;
        return;
    }
    uint16_t cc = p[0], ref = reg[m][(0x100 + (p[2] & 0xFF)) / 2];
    int psc = cc & 3, pac = (cc >> 2) & 7;
    if (psc == 1) setpin(m, ch, 1);
    if (psc == 2) setpin(m, ch, 0);
    c[m][ch].match = ref + p[1];
    c[m][ch].level_at_match = pac == 1 ? 1 : pac == 2 ? 0 : c[m][ch].pin;
    c[m][ch].pending = 1;
}
/* Leitungen aus bus.c. Lichtmaschine: kennt nur Adresse 6, verlaengert beim Lesen die Takte. Impulse in us. */
uint8_t sim_gen_soll, sim_gen_last = 12, sim_gen_fehl; int sim_gen_da, sim_gen_n, sim_gen_stoer; double sim_gen_lang = 676, sim_gen_kurz = 364;
int sim_mfl = -1; double sim_vss_hz; double sim_oel_low, sim_oel_high;
static struct { int i; double t; } mfl; static double vss_t, oel_t; static int oel_p;
static int par(unsigned x) { int p = 0; for (; x; x >>= 1) p ^= x & 1; return p; }
static void pta(int ch, double us_)
{
    if (field(1, CFSR0, ch, 4) != FN_PTA || !field(1, CPR0, ch, 2)) return;
    reg[1][(0x100 + ch * 16 + 0x0A) / 2] = (uint16_t)(us_ * 2.5); reg[1][CISR / 2] |= 1 << ch;
}
static void leitungen(double us)
{
    uint16_t *p = &reg[1][(0x100 + BUS_TX * 16) / 2];
    if (bsd.an && bsd.tief && us >= bsd.rise + bsd.tief) {                  /* Impuls zu Ende */
        c[1][BUS_TX].pin = 0;
        pta(BUS_RX, sim_gen_stoer && bsd.bit == 12 ? 900 : bsd.tief);
        int d = bsd.tx > 200; bsd.tief = 0;
        if (bsd.bit || d) {                                               /* mitlesen */
            bsd.z[bsd.bit++] = bsd.tx > 480;
            unsigned a = 0; for (int i = 1; i < 9; i++) a = a << 1 | bsd.z[i];
            if (bsd.bit == 9 && (par(a) || a >> 5 != 6 || !sim_gen_da)) bsd.bit = 0;     /* nicht fuer uns; der Rest liest sich dann als neues Telegramm, faellt durch die Paritaet */
            if (bsd.bit == 9 && !(a & 0x10)) {
                unsigned r = a >> 1 & 7, w = r == 0 ? sim_gen_soll : r == 2 ? (unsigned)(sim_gen_fehl << 5 | sim_gen_last) : 0;
                for (int i = 0; i < 8; i++) bsd.z[9 + i] = w >> (7 - i) & 1;
                bsd.z[17] = par(w); bsd.z[18] = 0; bsd.z[19] = 1;
            } else if (bsd.bit == 9) bsd.z[19] = 0;
            if (bsd.bit == 18 && !bsd.z[19]) {
                unsigned w = 0; for (int i = 9; i < 17; i++) w = w << 1 | bsd.z[i];
                if (par(w) == bsd.z[17]) { sim_gen_soll = w; sim_gen_n++; }
            }
            if (bsd.bit >= 19) bsd.bit = 0;
        }
    }
    if (bsd.an && us >= bsd.rise + p[3] / 2.5) {
        bsd.rise += p[3] / 2.5; bsd.tx = bsd.tief = p[2] / 2.5; c[1][BUS_TX].pin = 1; reg[1][CISR / 2] |= 1 << BUS_TX;
        if (sim_gen_da && ((bsd.bit >= 9 && bsd.z[19]) || bsd.bit == 18)) {
            int b = bsd.bit == 18 ? 0 : bsd.z[bsd.bit]; double w = b ? sim_gen_lang : sim_gen_kurz;
            if (w > bsd.tief) bsd.tief = w;
            bsd.tx = b ? 676 : 364;
        }
    }
    if (sim_mfl >= 0 && us >= mfl.t) {                                      /* 8 Impulse alle 0,5 ms, dann 16 ms Pause */
        pta(MFL_CH, sim_mfl >> (7 - mfl.i) & 1 ? 336 : 168);
        mfl.i = (mfl.i + 1) & 7; mfl.t = us + (mfl.i ? 500 : 16000);
    }
    if (sim_vss_hz > 0 && us >= vss_t) { vss_t = us + 1e6 / sim_vss_hz; if (mios[0x36 / 2] == 0x0400) mios[0x30 / 2]++; if (mios[0x5E / 2] == 0x22) mios[0x58 / 2] = (uint16_t)(us / (0.05 * (mios[0x816 / 2] & 15) * (256 - (mios[0xB6 / 2] & 255)) / 2)); }
    if (sim_oel_low > 0 && us >= oel_t) { oel_p = !oel_p; mios[0x6E / 2] = oel_p ? 0x8000 : 0; oel_t = us + 1000 * (oel_p ? sim_oel_high : sim_oel_low); }
}
int sim_bus(int w) { const bus_t *b = &F.bus; const io_t *o = &F.io;
    return w == 0 ? b->st : w == 1 ? b->ist : w == 2 ? b->last : w == 3 ? b->tasten : w == 4 ? b->mfl_an : w == 5 ? b->ol_ms : w == 6 ? (int)o->es_fehl : w == 7 ? o->es_ok : F.e.baro; }
static int teeth_n = 36, teeth_m = 1;
static double t0 = 100.0;
/* Geber: an jeder Zahnposition die eingestellte Flanke, eine halbe Teilung spaeter die andere */
static int sensor_rising = 1;
static void edge_in(double us, int rising)
{
    if (reg[0][(0x100 + CRANK_CH * 16) / 2] == (rising ? 0x0007 : 0x000B)) capture(us);
}
/* Nockengeber: Signal high von cam_deg bis cam_deg + cam_len (Kurbelgrad ueber 720, 0 = Zuend-OT Zyl 1) */
static const cfg_t *th_cfg;
/* Zwei Geber (TPU_A 10 und 12), auf Wunsch mit Verstellsystem: Ventil mit 40 ms Verzug, die
 * Verstellgeschwindigkeit ist proportional zu (Tastgrad - Haltetastgrad), Anschlaege bei 0 und range.
 * Angenommenes Modell, nichts davon vermessen. */
static struct cam { int on, pin, vvt, jam; double deg, len, pos, range, dir, hold, speed, lag; int reg; } cm[2];
void sim_cam_add(int ch, double deg, double len)
{
    struct cam *k = &cm[(ch - 10) / 2];
    memset(k, 0, sizeof *k);
    k->on = 1; k->pin = -1; k->deg = deg; k->len = len;
}
void sim_cam(int ch, double deg, double len) { cm[0].on = cm[1].on = 0; if (ch) sim_cam_add(ch, deg, len); }
/* reg = Versatz der MDASM-Register ab 0x306000 (VANOS0 0xF8, VANOS1 0x70); speed = Grad KW/s bei 93 % */
void sim_vvt(int ch, int reg, double range, double dir, double hold, double speed)
{
    struct cam *k = &cm[(ch - 10) / 2];
    k->vvt = 1; k->reg = reg; k->range = range; k->dir = dir; k->hold = hold; k->speed = speed;
}
void sim_vvt_jam(int ch, int jam) { cm[(ch - 10) / 2].jam = jam; }
void sim_vvt_shift(int ch, double deg) { cm[(ch - 10) / 2].deg += deg; }
double sim_vvt_pos(int ch) { return cm[(ch - 10) / 2].pos; }
static void cam_edge_in(double us, int ch, int rising)
{
    if (field(0, CFSR0, ch, 4) != FN_NITC || !field(0, CPR0, ch, 2)) return;
    if (reg[0][(0x100 + ch * 16) / 2] != (rising ? 0x0007 : 0x000B)) return;
    reg[0][(0x100 + ch * 16 + 0x0A) / 2] = tcr(0, us);
    reg[0][CISR / 2] |= 1 << ch;
}
static void cams(double us, double th, double dt)
{
    for (int i = 0; i < 2; i++) {
        struct cam *k = &cm[i];
        if (!k->on) continue;
        if (k->vvt) {
            int b = mios[(k->reg + 2) / 2];
            double d = b == 0xFFFF ? 1.0 : b / 512.0;
            double vb = th_cfg ? sim_an[th_cfg->ch_vbat >> 7][th_cfg->ch_vbat & 63] * th_cfg->vbat_mv1023 / 1023.0 : 13500;
            k->lag += (d * vb / 13500.0 - k->lag) * dt / 0.04;
            if (!k->jam) k->pos += k->speed * (k->lag - k->hold) / (0.93 - k->hold) * dt;
            if (k->pos < 0) k->pos = 0;
            if (k->pos > k->range) k->pos = k->range;
        }
        int lv = fmod(th - k->deg - k->dir * k->pos + 7200.0, 720.0) < k->len;
        if (k->pin >= 0 && lv != k->pin) cam_edge_in(us, 10 + 2 * i, lv);
        k->pin = lv;
    }
}
/* Aussetzer: die genannten Zylinder (Bit je Zylinder) setzen in jedem n-ten Arbeitsspiel aus, Drehzahl sinkt im Arbeitstakt */
static int mis_mask, mis_n = 1; static double mis_tief;
void sim_aussetzer(int mask, int n, double tief) { mis_mask = mask; mis_n = n; mis_tief = tief; }
static double aussetzer(void)
{
    double f = 1;
    if (!mis_mask || !th_cfg) return 1;
    for (int c = 0; c < th_cfg->ncyl << th_cfg->zyl_paar; c++) {
        double p = th - th_cfg->cyl_tdc[c] / 10.0 + 7200;
        if ((mis_mask >> c & 1) && (long)(p / 720) % mis_n == 0 && fmod(p, 720) < 720.0 / (th_cfg->ncyl << th_cfg->zyl_paar)) f -= mis_tief;
    }
    return f;
}
static void tick(double us)
{
    static long last[2] = { -100000, -100000 };
    t_us = us;
    double w = rpm_at(us) * 360 / 60 / 1e6 * (1 + osc * fmin(1.0, pow(220 / fmax(rpm_at(us), 1.0), 1.5))
                                              * cos(comp * th * M_PI / 180)) * aussetzer();
    th += w * 0.4;
    double pitch = 360.0 / teeth_n;
    cams(us, th, 0.4e-6);
    leitungen(us);
    for (int h = 0; h < 2; h++) {
        long k = (long)floor((th + t0 - h * pitch / 2) / pitch);
        if (k != last[h]) {
            if (last[h] != -100000 && ((k % teeth_n) + teeth_n) % teeth_n < teeth_n - teeth_m)
                edge_in(us, h ? !sensor_rising : sensor_rising);
            last[h] = k;
        }
    }
    if (noise > 0 && w > 0 && rand() < noise * w * 0.4 / pitch * RAND_MAX) capture(us);
    for (int m = 0; m < 2; m++)
        for (int ch = 0; ch < 16; ch++) {
            if (c[m][ch].hsr_busy && us >= c[m][ch].hsr_due) service(m, ch);
            if (c[m][ch].pending && (int16_t)(tcr(m, us) - c[m][ch].match) >= 0 && field(m, CPR0, ch, 2)) {
                c[m][ch].pending = 0;
                setpin(m, ch, c[m][ch].level_at_match);
                reg[m][CISR / 2] |= 1 << ch;
            }
        }
}
static double now_us;
/* Drosselklappe: Stellung in %, Feder zur Notlaufstellung, Motor an der H-Bruecke */
static double th_pos = 7, th_vel; static int th_jam, th_wire, th_pot2 = -1;
void sim_th_pot2(int v) { th_pot2 = v; }
double sim_th_pos(void) { return th_pos; }
void sim_th(int jam, int wire_reversed) { th_jam = jam; th_wire = wire_reversed; }
static void throttle(double dt)
{
    if (!th_cfg || !th_cfg->etc_on) return;
    double u = 0;
    if ((mios[0x100 / 2] & 0x1000) && mios[0x010 / 2]) {
        u = 1.0 - (double)mios[0x012 / 2] / mios[0x010 / 2];
        if (((mios[0x01E / 2] & 0x0800) != 0) != th_wire) u = -u;
        u *= sim_an[th_cfg->ch_vbat >> 7][th_cfg->ch_vbat & 63] * th_cfg->vbat_mv1023 / 1023.0 / 13500.0;
    }
    double spring = th_pos > 7 ? 0.12 + 0.001 * (th_pos - 7) : th_pos < 7 ? -0.15 : 0;
    double f = u - spring;
    if (fabs(th_vel) < 0.5 && fabs(f) < 0.03) f = 0; else f -= th_vel > 0 ? 0.03 : -0.03;
    th_vel += (60000 * f - 50 * th_vel) * dt;
    if (th_jam) th_vel = 0;
    th_pos += th_vel * dt;
    if (th_pos < 0) { th_pos = 0; th_vel = 0; }
    if (th_pos > 100) { th_pos = 100; th_vel = 0; }
    int ch[2] = { th_cfg->ch_tps, th_cfg->ch_tps2 };
    double a0[2] = { th_cfg->tps_adc0, th_cfg->tps2_adc0 }, a1[2] = { th_cfg->tps_adc100, th_cfg->tps2_adc100 };
    for (int i = 0; i < 2; i++) sim_an[ch[i] >> 7][ch[i] & 63] = i && th_pot2 >= 0 ? th_pot2 : (uint16_t)(a0[i] + (a1[i] - a0[i]) * th_pos / 100 + 0.5);
}
static double th_done;
static void advance(double us)
{
    now_us += us;
    while (th_done + 100 <= now_us) { th_done += 100; throttle(100e-6); }
    while (tick_done + 0.4 <= now_us) { tick_done += 0.4; tick(tick_done); }
}
static void alive(void) { if (kill_us > 0 && now_us >= kill_us) longjmp(dead, 1); }
void sim_cost(uint32_t us) { alive(); advance(us); }
/* QADC: bei laufender Abtastung liefert Ergebnisregister n den Kanal aus CCW n */
static uint16_t adc_rd(int m, uint32_t o)
{
    if (o >= 0x280 && o < 0x300) {
        if (areg[m][0x00C / 2] != 0x1100) return 0;
        uint16_t ccw = areg[m][(0x200 + (o - 0x280)) / 2];
        return sim_an[m][ccw & 0x3F];
    }
    return areg[m][o / 2];
}
/* SCI1: 11 Bit je Zeichen bei 38400 Baud, ein Zeichen Empfangspuffer. Auf der K-Line kommt
 * alles Gesendete als Echo zurueck. */
static double byte_us(void);
static struct { uint8_t in[1024], out[4096]; int nin, pin, nout, full, over, busy, next; uint8_t rdr, sh, nxt; double t_in, t_tx; } sci;
int sim_sci_overruns;
static void sci_rx(uint8_t b) { if (sci.full) sci.over = 1; else { sci.rdr = b; sci.full = 1; } }
static void sci_run(double us)
{
    if (sci.busy && us >= sci.t_tx) {
        if (sci.nout < (int)sizeof sci.out) sci.out[sci.nout++] = sci.sh;
        sci_rx(sci.sh);
        if (sci.next) { sci.sh = sci.nxt; sci.next = 0; sci.t_tx += byte_us(); } else sci.busy = 0;
    }
    if (sci.pin < sci.nin && us >= sci.t_in) { sci_rx(sci.in[sci.pin++]); sci.t_in += byte_us(); }
}
static uint16_t scc[2];
static double byte_us(void) { double b = 40e6 / 32 / (scc[0] & 0x1FFF ? scc[0] & 0x1FFF : 33); return (scc[1] & 0x0200 ? 11 : 10) * 1e6 / b; }
static int sci_fe;
void sim_sci_break(void) { sci_rx(0); sci_fe = 1; }             /* Tiefpegel laenger als ein Zeichen: Rahmenfehler */
double sim_sci_baud(void) { return 40e6 / 32 / (scc[0] & 0x1FFF ? scc[0] & 0x1FFF : 33); }
void sim_sci_send(const uint8_t *p, int n)
{
    memcpy(sci.in, p, n); sci.nin = n; sci.pin = 0; sci.t_in = now_us + byte_us();
}
int sim_sci_recv(uint8_t *p) { int n = sci.nout; memcpy(p, sci.out, n); sci.nout = 0; return n; }
static uint16_t sci_rd(uint32_t a)
{
    sci_run(now_us);
    if (a == SC1SR) return (sci.next ? 0 : 0x0100) | (sci.busy ? 0 : 0x0080) | (sci.full ? 0x0040 : 0) | (sci.over ? 0x0008 : 0) | (sci_fe ? 0x0002 : 0);
    if (a == SC1DR) { if (sci.over) sim_sci_overruns++; sci.full = sci.over = 0; sci_fe = 0; return sci.rdr; }
    return 0;
}
static void sci_wr(uint32_t a, uint16_t v)
{
    if (a == SCC1R0) scc[0] = v;
    if (a == SCC1R1) scc[1] = v;
    if (a != SC1DR) return;
    if (!sci.busy) { sci.sh = v; sci.busy = 1; sci.t_tx = now_us + byte_us(); }
    else { sci.nxt = v; sci.next = 1; }
}
/* TouCAN: nur Botschaftsspeicher, Kennungsvergleich, Sendedauer. Kein Fehlerzaehler. */
#define NCAN 4096
typedef struct { double us; uint32_t id; int bus, ext, dlc; uint8_t d[8]; } canmsg_t;
canmsg_t sim_can_tx[NCAN]; int sim_can_ntx;
static uint16_t can[2][0x100]; static double can_due[2][16]; static int can_noack;
void sim_can_noack(int on) { can_noack = on; }
int sim_can_reg(int bus, int off) { return can[bus][off / 2]; }
static double can_bit_us(int b) { return ((can[b][CANPRES / 2] >> 8) + 1) * 10 / 40.0; }
static int can_live(int b) { return can[b][CANMCR / 2] && !(can[b][CANMCR / 2] & 0x1200); }
static void can_run(void)
{
    for (int b = 0; b < 2; b++)
        for (int n = 0; n < 16; n++) {
            uint16_t *m = &can[b][CANMB(n) / 2];
            if (!can_live(b) || (m[0] & 0xF0) != 0xC0 || can_noack || now_us < can_due[b][n]) continue;
            canmsg_t *x = &sim_can_tx[sim_can_ntx < NCAN - 1 ? sim_can_ntx++ : NCAN - 1];
            x->us = now_us; x->bus = b; x->ext = !!(m[1] & 0x08); x->dlc = m[0] & 15;
            x->id = x->ext ? (uint32_t)(m[1] >> 5) << 18 | (uint32_t)(m[1] & 7) << 15 | m[2] >> 1 : m[1] >> 5;
            for (int i = 0; i < 4; i++) { x->d[2 * i] = m[3 + i] >> 8; x->d[2 * i + 1] = m[3 + i]; }
            m[0] = (m[0] & 0x0F) | 0x80; can[b][IFLAG / 2] |= 1 << n;
        }
}
/* Botschaft von aussen; Rueckgabe: Botschaftsspeicher oder -1 */
int sim_can_rx(int b, uint32_t id, int ext, int dlc, const uint8_t *d, double bit_us)
{
    if (!can_live(b) || (bit_us && bit_us != can_bit_us(b))) return -1;
    uint16_t hi = ext ? (id >> 18 << 5) | 0x18 | (id >> 15 & 7) : id << 5, lo = ext ? (id & 0x7FFF) << 1 : 0;
    for (int n = 0; n < 16; n++) {
        uint16_t *m = &can[b][CANMB(n) / 2];
        int code = m[0] >> 4 & 15;
        if (code != 4 && code != 2 && code != 6) continue;
        if ((m[1] & 0xFFE8) != (hi & 0xFFE8) || (ext && (m[1] != hi || m[2] != lo))) continue;
        for (int i = 0; i < 4; i++) m[3 + i] = d[2 * i] << 8 | d[2 * i + 1];
        m[0] = (code == 4 ? 0x20 : 0x60) | dlc; can[b][IFLAG / 2] |= 1 << n;
        return n;
    }
    return -1;
}
static uint16_t can_rd(uint32_t a) { int b = a >= TOUCAN_B; can_run(); return can[b][(a - (b ? TOUCAN_B : TOUCAN_A)) / 2]; }
static void can_wr(uint32_t a, uint16_t v)
{
    int b = a >= TOUCAN_B; uint32_t o = a - (b ? TOUCAN_B : TOUCAN_A);
    can_run();
    if (o == CANMCR) { can[b][0] = v & ~0x0200; return; }
    if (o == IFLAG) { can[b][o / 2] &= v; return; }
    can[b][o / 2] = v;
    if (o >= 0x100 && !(o & 15) && (v & 0xF0) == 0xC0) {
        int n = (o - 0x100) / 16;
        can_due[b][n] = now_us + (47 + 8 * (v & 15)) * can_bit_us(b);
    }
}
uint16_t sim_rd(uint32_t a)
{
    alive(); advance(0.15);
    if (a >= TOUCAN_A && a < TOUCAN_B + 0x200) return can_rd(a);
    if (a >= SCC1R0 && a <= SC1DR) return sci_rd(a);
    if (a >= 0x306000) return mios[(a - 0x306000) / 2];
    if (a >= QADC_A) { int q = a >= QADC_B; return adc_rd(q, a - (q ? QADC_B : QADC_A)); }
    int m = a >= TPU_B; return reg[m][(a - (m ? TPU_B : TPU_A)) / 2];
}
void sim_wr(uint32_t a, uint16_t v)
{
    alive(); advance(0.15);
    if (a >= SCC1R0 && a <= SC1DR) { sci_wr(a, v); return; }
    if (a >= TOUCAN_A && a < TOUCAN_B + 0x200) { can_wr(a, v); return; }
    if (a >= 0x306000) { mios[(a - 0x306000) / 2] = v; return; }
    if (a >= QADC_A) { int q = a >= QADC_B; areg[q][(a - (q ? QADC_B : QADC_A)) / 2] = v; return; }
    int m = a >= TPU_B; uint32_t o = a - (m ? TPU_B : TPU_A);
    if (o == CISR) { reg[m][o / 2] &= v; return; }
    if (o == HSRR0 || o == HSRR0 + 2) {
        reg[m][o / 2] |= v;
        for (int i = 0; i < 8; i++)
            if ((v >> (2 * i)) & 3) {
                int ch = i + (o == HSRR0 ? 8 : 0);
                c[m][ch].hsr_busy = 1;
                c[m][ch].hsr_due = now_us + 1 + 5.0 * rand() / RAND_MAX;
            }
        return;
    }
    reg[m][o / 2] = v;
}

/* Lauf ueber dur_ms; Sensorwerte fest (sim_an vorher setzen) */
void sim_reset(const double *t, const double *rpm, int n, double osc_, double noise_, int seed)
{
    memset(reg, 0, sizeof reg); memset(areg, 0, sizeof areg); memset(c, 0, sizeof c); memset(mios, 0, sizeof mios); memset(sim_atic, 0, sizeof sim_atic); memset(&sci, 0, sizeof sci); sim_sci_overruns = 0; sim_atic_n = 0;
    memset(can, 0, sizeof can); sim_can_ntx = 0; can_noack = 0;
    memset(&bsd, 0, sizeof bsd); memset(&mfl, 0, sizeof mfl); vss_t = oel_t = 0; oel_p = 0; sim_mfl = -1; sim_vss_hz = sim_oel_low = 0; sim_gen_da = sim_gen_n = sim_gen_stoer = 0; sim_gen_soll = sim_gen_fehl = 0; sim_es_offen = sim_es_kurz = 0; sim_es_tot = 0;
    t_us = now_us = tick_done = 0; th_done = 0; th_cfg = 0; th_pos = 7; th_vel = 0; th_jam = th_wire = 0; th_pot2 = -1; th = 33.0 + seed * 37.0; nev = 0; kill_us = 0;
    P_t = t; P_rpm = rpm; P_n = n; osc = osc_; noise = noise_; srand(seed);
}
void sim_kill(double us) { kill_us = us; }
/* fuer die Emulation des echten PowerPC-Codes: Geberrad einstellen, Zeit weiterlaufen lassen */
void sim_setup(const cfg_t *cfg) { th_cfg = cfg; comp = (cfg->ncyl << cfg->zyl_paar) / 2.0; teeth_n = cfg->teeth; teeth_m = cfg->missing; t0 = cfg->tooth0_btdc / 10.0; sensor_rising = cfg->crank_rising; }
void sim_step(double us) { advance(us); }
double sim_time(void) { return now_us; }
uint32_t sim_late, sim_losses, sim_rpm, sim_fault;
sensors_t sim_sens;
void sim_run(const cfg_t *cfg, double dur_ms)
{
    comp = (cfg->ncyl << cfg->zyl_paar) / 2.0; teeth_n = cfg->teeth; teeth_m = cfg->missing; t0 = cfg->tooth0_btdc / 10.0;
    sensor_rising = cfg->crank_rising;
    if (!setjmp(dead)) {
        fw_init(&F, cfg);
        while (now_us < dur_ms * 1000) { fw_step(&F); advance(0.5); }
    } else
        advance(dur_ms * 1000 - now_us);        /* Software steht, Hardware laeuft weiter */
    sim_late = F.late; sim_losses = F.e.sync_losses; sim_rpm = F.e.rpm; sim_fault = F.fault;
    sim_sens = F.s;
}
int sim_pin(int m, int ch) { return c[m][ch].pin; }
/* schrittweiser Lauf fuer test_io.py: Sensorwerte duerfen sich dazwischen aendern */
static kline_t K;
static cfg_t REF;                               /* "geflashter" Stand fuer das Speichern */
void sim_begin(const cfg_t *cfg) { th_cfg = cfg; sim_setup(cfg); REF = *cfg; kl_init(&K, (cfg_t *)cfg, &REF); fw_init(&F, cfg); }
/* EEPROM 4 KB, Schreibzeit 5 ms */
uint8_t sim_ee[4096]; uint32_t sim_ee_writes; static double ee_done; static int ee_wel, ee_neu = 1;
void sim_ee_reset(int fill) { for (int i = 0; i < 4096; i++) sim_ee[i] = fill; sim_ee_writes = 0; ee_neu = 0; ee_done = 0; }
void ee_xfer(const uint8_t *tx, uint8_t *rx, int n)
{
    if (ee_neu) sim_ee_reset(0xFF);
    for (int i = 0; i < n; i++) rx[i] = 0xFF;
    unsigned a = n > 2 ? ((tx[1] << 8 | tx[2]) & 4095) : 0;
    int w = now_us < ee_done && ee_done - now_us < 6000;
    if (tx[0] == 5) rx[1] = w;
    else if (w) return;
    else if (tx[0] == 6) ee_wel = 1;
    else if (tx[0] == 3) for (int i = 3; i < n; i++) rx[i] = sim_ee[(a + i - 3) & 4095];
    else if (tx[0] == 2 && ee_wel) { for (int i = 3; i < n; i++) sim_ee[(a + i - 3) & 4095] = tx[i];
                                     ee_wel = 0; ee_done = now_us + 5000; sim_ee_writes++; }
}
#if FEAT_KSP
/* Kennfeldspeicher im externen Flash: programmieren kann nur 1 -> 0; sim_ksp_stop = Spannung weg nach so vielen Halbworten */
#include "ksp.h"
uint8_t sim_ksp[KSP_LEN]; int sim_ksp_n = 40, sim_ksp_stop = -1, sim_ksp_loesch, sim_neustarts, sim_ksp_worte; static int ksp_n, kl_neu;
int fl_schreiben(unsigned o, const uint16_t *d, int n)
{
    for (int i = 0; i < n; i++) {
        if (!sim_ksp_stop) return 0;
        if (sim_ksp_stop > 0) sim_ksp_stop--;
        uint8_t *p = sim_ksp + o + 2 * i;
        p[0] &= d[i] >> 8; p[1] &= d[i]; sim_ksp_worte++;
        advance(12);
        if ((p[0] << 8 | p[1]) != d[i]) return -1;
    }
    return 0;
}
int fl_loeschen(void)
{
    advance(5000);
    if (!sim_ksp_stop || ++ksp_n < sim_ksp_n) return 0;
    ksp_n = 0; sim_ksp_loesch++;
    for (unsigned i = 0; i < KSP_LEN; i++) sim_ksp[i] = 0xFF;
    return 1;
}
__attribute__((constructor)) static void ksp_leer(void) { for (unsigned i = 0; i < KSP_LEN; i++) sim_ksp[i] = 0xFF; }     /* wie im frischen Abbild */
void kl_reset(void) { kl_neu = 1; }
int sim_lader; void kl_lader(void) { sim_lader = 1; }
#endif
void sim_go(double ms)
{
#if FEAT_KSP
    if (kl_neu) {                                   /* Neustart: RAM-Kalibrierung wieder aus dem Abbild, dann Gespeichertes */
        kl_neu = 0; sim_neustarts++;
        cfg_t *g = (cfg_t *)th_cfg; *g = REF; kl_init(&K, g, &REF); fw_init(&F, g);
    }
#endif
    double end = now_us + ms * 1000;
    if (!setjmp(dead)) while (now_us < end) { fw_step(&F); kl_step(&K, &F, F.now); sci_run(now_us); advance(0.5); }
    else advance(end - now_us);                     /* Software steht, Hardware laeuft weiter */
}
/* gemessene Lage einer verstellbaren Nockenwelle vorgeben, 0,1 Grad; < 0 = kein Signal */
void sim_nw(int i, int pos) { vvt_t *v = &F.io.f.vvt[i]; v->on = v->known = v->ctl = pos >= 0; v->age = 0; v->pos = pos < 0 ? 0 : pos; }
int sim_sm(int w) { return w == 0 ? F.sm.p : w == 1 ? F.sm.kgh : w == 2 ? F.sm.fa : w == 3 ? F.sm.pa : w == 4 ? F.s.maf_mg : w == 5 ? F.hfm_fail : F.e.pw_us; }
void sim_inhibit(int on) { F.inhibit = on; }
/* Messwerte Breitband/Klopfen fuer test_lk.py */
int sim_lam(int bank, int what) { const lam_bank_t *b = &F.lam.b[bank];
    return what == 0 ? b->state : what == 1 ? b->fault : what == 2 ? b->lambda : what == 3 ? b->ri :
           what == 4 ? b->veff : what == 5 ? b->corr / 1000 : what == 6 ? b->ofs : b->ready; }
int sim_knk(int what, int i) { return what == 0 ? F.e.retard[i] : what == 1 ? F.knk.knocks : what == 2 ? F.knk.fault :
    what == 3 ? F.knk.last_level : what == 4 ? F.e.trim[i] : what == 5 ? F.e.pw_us : F.e.sync; }
int sim_seq(int what) { return what == 0 ? F.e.seq : what == 1 ? F.e.cam_edge : what == 2 ? F.e.cam_count : F.e.rev; }
int sim_etc(int what) { return what == 0 ? F.etc.fault : what == 1 ? F.etc.target : what == 2 ? F.etc.pos :
    what == 3 ? F.etc.duty : what == 4 ? F.etc.pedal : what == 5 ? F.e.dfco : what == 6 ? F.e.limit : F.etc.active; }
int sim_io(int what) { if (what == 4) return F.io.f.err;
    if (what == 5) return F.io.f.boost_duty;
    if (what == 6) return F.e.ocut;
    if (what == 7) return F.io.f.idle_duty;
    if (what == 8) return F.io.f.fan_duty;
    return what == 0 ? F.io.on : what == 1 ? F.io.relay : what == 2 ? F.io.pump : F.io.duty; }
int sim_vvt_state(int i, int what) { const vvt_t *v = &F.io.f.vvt[i]; return what == 0 ? v->pos : what == 1 ? v->target :
    what == 2 ? v->duty : what == 3 ? v->fault : what == 4 ? v->known : what == 5 ? v->ref : v->out; }
int sim_sync_losses(void) { return F.e.sync_losses; }

/* Serienfunktionen (test_serie.py, test_fahr.py, test_diag.py) */
int sim_out(int id) { return F.io.o.duty[id]; }
/* Klopfen ab Version 27: 0 Faktor wirksam, 1 gelernt, 2 Lastwechsel, 3 Schwelle, 4 Fensterbeginn, 5 Laenge, 6 Zahl Lastwechsel, 7 Zylinder des Fensters,
 * 8 vorbeugende Ruecknahme, 9 ihr Zustand, 16 gemerkter Tankinhalt, 17 Grund und 18 Zahl der Ruecksetzungen des Oktanfaktors;
 * 10.. je Zylinder gelernt, 20.. Grundpegel * 16 je Lage (Phase + 6), 100.. feine Adaption */
int sim_klopf(int w)
{
    const knock_t *k = &F.knk; const klopf_t *l = &F.sf.kl;
    switch (w) { case 0: return F.e.ron; case 1: return l->ron; case 2: return k->dyn; case 3: return k->thr; case 4: return k->wa; case 5: return k->wl; case 6: return k->dyn_z; case 7: return k->zyl;
    case 8: return F.e.gst; case 9: return F.sf.gst_st; case 16: return l->tank; case 17: return F.sf.ron_grund; case 18: return F.sf.ron_weg; }
    return w >= 100 && w < 148 ? l->kal[(w - 100) / KLN][(w - 100) % KLN] : w >= 20 && w < 32 ? k->base[(w - 20) % 6][(w - 20) / 6] : w >= 10 && w < 16 ? l->zyl[w - 10] : 0;
}
void sim_klopf_set(int w, int v)
{ if (w == 1) F.sf.kl.ron = v; else if (w == 16) F.sf.kl.tank = v; else if (w >= 100) F.sf.kl.kal[(w - 100) / KLN][(w - 100) % KLN] = v; else if (w >= 10) F.sf.kl.zyl[w - 10] = v; }
int sim_sf(int w)
{
    const serie_t *x = &F.sf; const engine_t *e = &F.e; const func_t *u = &F.io.f;
    switch (w) {
    case 0: return x->tev;      case 1: return x->sl;       case 2: return x->kh;      case 3: return x->ac_ein;  case 4: return x->eb;
    case 5: return x->kk;       case 6: return x->anl == 1; case 7: return e->sperre;  case 8: return x->mil;     case 9: return x->gra ? x->gra_soll : 0;
    case 10: return u->n_plus;  case 11: return u->luft_plus; case 12: return x->adv_ll; case 13: return e->sf_adv; case 14: return e->sf_fuel;
    case 15: return x->teg / 64; case 16: return x->unruhe; case 17: return x->aus_sum; case 18: return x->kat_mv[0]; case 19: return x->kat_fertig;
    case 20: return x->ad.mul[0]; case 21: return x->ad.add[0]; case 22: return x->ad.ll[0]; case 23: return x->ad.null[0]; case 24: return e->zaus;
    case 25: return e->rev_kap; case 26: return x->mf_soll; case 27: return F.etc.wunsch; case 28: return F.etc.mf; case 29: return e->tq_pct;
    case 30: return x->fq_hz10; case 31: return e->lam_soll; case 32: return x->obd.bereit; case 33: return F.prot.active[0]; case 34: return F.prot.active[1];
    case 35: return u->ll_soll; case 36: return x->adv_ar;  case 37: return x->adv_ls; case 38: return F.s.eth;       case 39: return F.s.vss;
    case 40: return x->st_pos;  case 41: return F.io.f.nachlauf; case 42: return F.io.f.fan_duty; case 43: return x->ad.kal[4]; case 44: return x->sl_v;
    case 45: return e->rpm;     case 46: return e->adv;     case 47: return x->bt;     case 48: return e->segz;       case 49: return x->nv_ad | x->nv_obd | x->nv_kl;
    case 50: return x->fremd;   case 51: return F.s.load_pct; case 52: return e->mz[0]; case 53: return sizeof(fw_t);  case 54: return x->pmax;
    case 55: return x->lt_st;   case 56: return x->lt_dir;  case 57: return x->lt_d[0]; case 58: return x->lt_d[1]; case 59: return e->lam_halt; case 60: return x->lt_vers;
    }
    return w >= 100 && w < 100 + NOBD ? x->obd.st[w - 100] : w >= 200 && w < 206 ? e->trim[w - 200] : w >= 210 && w < 216 ? e->zw[w - 210] : 0;
}

int sim_rm(int w)                                                /* test_revmatch.py */
{
    const revm_t *r = &F.rm; const engine_t *e = &F.e;
    switch (w) {
    case 0: return r->s.state;  case 1: return r->st >> 2 & 15; case 2: return r->s.gear;  case 3: return r->ziel;  case 4: return r->dnm;
    case 5: return r->dk;       case 6: return r->v;            case 7: return r->acc;     case 8: return r->kup;   case 9: return r->bre;
    case 10: return r->frei;    case 11: return e->tqi_nm;      case 12: return e->tql_nm; case 13: return e->blip; case 14: return e->dfco;
    case 15: return F.io.f.ll_aktiv; case 16: return r->s.count; case 17: return F.sf.mon_t; case 18: return r->s.trig; case 19: return F.io.f.idle_integ;
    case 20: return e->limit;   case 21: return F.sm.p;         case 22: return e->tq_pct; case 23: return sizeof(revm_t);
    }
    return 0;
}
void sim_rm_frei(int nm) { F.rm.frei = nm; F.e.rm_dk = 0; }

void sim_laufzeit(uint32_t ms) { F.e.run_ms = ms; }              /* lange Wartezeiten ueberspringen */
/* Strukturgroessen fuer den Abgleich mit den Python-Nachbildungen */
unsigned sim_size_engine(void) { return sizeof(engine_t); }
unsigned sim_size_cfg(void) { return sizeof(cfg_t); }
