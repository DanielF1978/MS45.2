#include "fw.h"       /* bindet can.h ein */

#define CODE_RX_EMPTY 0x40
#define CODE_TX_OFF   0x80
#define CODE_TX_GO    0xC0

static const uint32_t base[2] = { TOUCAN_A, TOUCAN_B };
static const uint8_t presdiv[4] = { 3, 7, 15, 31 };      /* 1000, 500, 250, 125 kbit/s */

static void id_words(const canf_t *f, uint16_t *hi, uint16_t *lo)
{
    if (f->flags & 1) {                                    /* 29 Bit */
        uint32_t id = ((uint32_t)f->id_ext << 16 | f->id) & 0x1FFFFFFF;
        *hi = (id >> 18 << 5) | 0x18 | (id >> 15 & 7);
        *lo = (id & 0x7FFF) << 1;
    } else { *hi = (f->id & 0x7FF) << 5; *lo = 0; }
}

uint32_t can_neu;

/* Signale stehen in beliebiger Reihenfolge; je Botschaft nur den Bereich merken, in dem ihre liegen */
static void ranges(can_t *c, const cfg_t *g)
{
    for (int i = 0; i < CAN_NFRAME; i++) c->first[i] = c->last[i] = 0;
    for (int k = 0; k < CAN_NSIG; k++) {
        const cans_t *s = &g->cans[k];
        if (s->chan == CH_NONE || s->frame >= CAN_NFRAME) continue;
        if (!c->last[s->frame]) c->first[s->frame] = k;
        c->last[s->frame] = k + 1;
    }
}

static void setup(can_t *c, const cfg_t *g, int i)
{
    const canf_t *f = &g->canf[i];
    uint16_t hi, lo;
    for (int b = 0; b < 2; b++)                             /* alten Speicher auf beiden Bussen stilllegen */
        if (c->up & (1 << b)) WR(base[b] + CANMB(i), 0);
    c->rest[i] = 0; c->rx_ok &= ~(1 << i); c->hoert[0] &= ~(1 << i); c->hoert[1] &= ~(1 << i);
    if (!f->dir || f->bus > 1 || !(c->up & (1 << f->bus))) return;
    uint32_t mb = base[f->bus] + CANMB(i);
    if (f->dir == CAN_TX) {                                 /* versetzt starten: nie alle Botschaften im selben Takt */
        WR(mb, CODE_TX_OFF); c->rest[i] = f->ms > 1 ? f->ms - i % f->ms : f->ms; return;
    }
    c->hoert[f->bus] |= 1 << i;
    id_words(f, &hi, &lo);
    WR(mb + 2, hi); WR(mb + 4, lo);
    WR(base[f->bus] + IFLAG, ~(1u << i));
    WR(mb, CODE_RX_EMPTY);
}

void can_init(can_t *c, const cfg_t *g)
{
    uint8_t *p = (uint8_t *)c;
    for (unsigned i = 0; i < sizeof *c; i++) p[i] = 0;
    for (int b = 0; b < 2; b++) {
        if (!g->can_on[b] || g->can_rate[b] > 3) continue;
        uint32_t q = base[b];
        WR(q + CANMCR, 0x0200);                              /* SOFTRST */
        for (int n = 0; n < 100 && (RD(q + CANMCR) & 0x0200); n++) ;
        WR(q + CANMCR, 0x5080);                              /* FRZ, HALT, SUPV */
        WR(q + CANCTRL, 0x0002);                             /* PROPSEG 3 Tq, Bus-off erholt sich selbst */
        WR(q + CANPRES, presdiv[g->can_rate[b]] << 8 | 0x92);/* SJW 3, PSEG1 3, PSEG2 3 Tq */
        WR(q + IMASK, 0);
        for (int m = 0; m < 3; m++) { WR(q + RXGMASK + 4 * m, 0xFFFF); WR(q + RXGMASK + 4 * m + 2, 0xFFFE); }
        for (int n = 0; n < 16; n++) WR(q + CANMB(n), 0);
        WR(q + IFLAG, 0);
        WR(q + CANMCR, 0x4080);                              /* HALT aus */
        c->up |= 1 << b;
    }
    for (int i = 0; i < CAN_NFRAME; i++) setup(c, g, i);
    ranges(c, g);
    can_neu = 0;
}

static int wide(int fmt) { return (fmt >= CF_U16BE && fmt <= CF_S16LE) || fmt == CF_U12 || fmt == CF_U12H || fmt == CF_R12 || fmt == CF_R12H; }

/* Felder werden verodert, damit sich Halbbytes ein Byte teilen koennen */
static void put(uint8_t *d, const cans_t *s, int32_t x)
{
    static const int32_t lo[6] = { 0, -128, 0, 0, -32768, -32768 }, hi[6] = { 255, 127, 65535, 65535, 32767, 32767 };
    unsigned p = s->pos;
    if (s->fmt == CF_BIT) {
        if (p < 64 && x) d[p >> 3] |= 1 << (p & 7);
        return;
    }
    if (p + wide(s->fmt) > 7) return;
    if (s->fmt == CF_U12 || s->fmt == CF_U12H || s->fmt == CF_R12 || s->fmt == CF_R12H) {   /* 12 Bit, auch Zweierkomplement */
        x = x < -2048 ? -2048 : x > 4095 ? 4095 : x;
        x &= 0xFFF;
        if (s->fmt == CF_U12 || s->fmt == CF_R12) { d[p] |= x; d[p + 1] |= x >> 8; }
        else { d[p] |= x << 4; d[p + 1] |= x >> 4; }
        return;
    }
    if (s->fmt > CF_S16LE) { d[p] |= x & (s->fmt == CF_LO4 ? 15 : s->fmt == CF_LO3 ? 7 : 127); return; }
    x = x < lo[s->fmt] ? lo[s->fmt] : x > hi[s->fmt] ? hi[s->fmt] : x;
    if (s->fmt <= CF_S8) d[p] |= x;
    else if (s->fmt == CF_U16BE || s->fmt == CF_S16BE) { d[p] |= x >> 8; d[p + 1] |= x; }
    else { d[p] |= x; d[p + 1] |= x >> 8; }
}

static int32_t take(const uint8_t *d, const cans_t *s)
{
    if (s->fmt == CF_BIT) return s->pos < 64 ? d[s->pos >> 3] >> (s->pos & 7) & 1 : 0;
    unsigned p = s->pos & 7, q = (p + 1) & 7;
    switch (s->fmt) {
    case CF_U8:    return d[p];
    case CF_S8:    return (int8_t)d[p];
    case CF_U16BE: return d[p] << 8 | d[q];
    case CF_U16LE: return d[q] << 8 | d[p];
    case CF_S16BE: return (int16_t)(d[p] << 8 | d[q]);
    case CF_S16LE: return (int16_t)(d[q] << 8 | d[p]);
    case CF_U12:   return ((d[p] | (d[q] & 15) << 8) ^ 0x800) - 0x800;
    case CF_U12H:  return ((d[p] >> 4 | d[q] << 4) ^ 0x800) - 0x800;
    case CF_R12:   return d[p] | (d[q] & 15) << 8;               /* 12 Bit ohne Vorzeichen */
    case CF_R12H:  return d[p] >> 4 | d[q] << 4;
    case CF_LO4:   return d[p] & 15;
    case CF_LO3:   return d[p] & 7;
    case CF_LO7:   return d[p] & 127;
    }
    return 0;
}

/* Pruefbyte ueber len Bytes, das Pruefbyte selbst zaehlt nicht mit */
static uint8_t check(const canf_t *f, const cans_t *s, const uint8_t *d, int len)
{
    int at = s->pos & 7;
    uint32_t x = 0;
    if (s->mul == 3) {                       /* CRC8, Polynom 0x1D, Start 0: erst Daten-ID (LE), dann Daten */
        for (int n = -2; n < len; n++) {
            if (n == at) continue;
            x ^= n == -2 ? (uint8_t)s->ofs : n == -1 ? (uint8_t)((uint16_t)s->ofs >> 8) : d[n];
            for (int b = 0; b < 8; b++) x = x & 0x80 ? (x << 1 ^ 0x1D) & 0xFF : x << 1;
        }
        return x;
    }
    if (s->mul == 4) {                       /* SMG (0x43D): 255 - min(255, Byte 3 + Zaehler aus Byte 5) */
        x = d[3] + ((d[5] >> 2) & 15);
        return 255 - (x > 255 ? 255 : x);
    }
    if (s->mul == 5) {                       /* 0x130: wie 2, dann beide Halbbytes addiert; Ergebnis oben */
        x = f->id;
        for (int n = 0; n < len; n++) x += n == at ? d[n] & 15 : d[n];
        x = ((x >> 8) + x) & 0xFF;
        return ((x >> 4) + x) << 4 | (d[at] & 15);
    }
    if (s->mul == 6) return ~d[s->ofs & 7];  /* Kehrwert */
    if (s->mul == 2) {                       /* BMW: Kennung + Bytes, Uebertrag einmal dazu */
        x = f->id;
        for (int n = 0; n < len; n++) if (n != at) x += d[n];
        return (x >> 8) + x;
    }
    for (int n = 0; n < len; n++) if (n != at) x ^= d[n];
    return x;
}

__attribute__((noinline)) static void send(fw_t *fw, int i)
{
    can_t *c = &fw->can;
    const cfg_t *g = fw->e.cfg;
    const canf_t *f = &g->canf[i];
    uint32_t mb = base[f->bus] + CANMB(i);
    if ((RD(mb) & 0xF0) == CODE_TX_GO) {                    /* noch nicht abgesetzt (kein Teilnehmer) */
        if (c->tx_fail < 0xFFFF) c->tx_fail++;
        return;
    }
    uint8_t d[8] = { 0 };
    unsigned used = 0;
    const cans_t *sum = 0;
    for (int k = c->first[i]; k < c->last[i]; k++) {
        const cans_t *s = &g->cans[k];
        unsigned ch = s->chan;
        if (s->frame != i || ch == CH_NONE) continue;
        int32_t x;
        used |= s->fmt == CF_BIT ? 1u << ((s->pos >> 3) & 7) : (wide(s->fmt) ? 3u : 1u) << (s->pos & 7);
        if (ch == CH_CHECKSUM) { sum = s; continue; }
        if (ch == CH_CONST) {
            if (s->div > 1 && c->counter[i] / 4 % s->div != s->mul) continue;      /* Multiplex */
            x = s->ofs;
        }
        else if (ch == CH_COUNTER) x = c->counter[i] % ((s->ofs ? s->ofs : 255) + 1) * (s->mul > 0 ? s->mul : 1);
        else {
            if (ch == CH_GATE || ch == CH_GATEUP || (ch >= CH_TXEND && ch != CH_NMAX) || (ch > CH_GATEUP && ch < CH_EXT)) continue;
            fw_wert(fw, ch, &x);
            x = (int16_t)x;
            if (ch >= CH_VKMH && ch < CH_TQO && x < 0) return;              /* keine gueltige Geschwindigkeit: nicht senden */
            x = (x + s->ofs) * s->mul / (s->div ? s->div : 1);
        }
        put(d, s, x);
        if (k & 1) fw_pause(fw);                             /* lange Botschaften: Zahnflanken abholen */
    }
    if (f->flags & 2)
        for (int n = 0; n < 8; n++) if (!(used & (1u << n))) d[n] = 0xFF;
    if (sum) d[sum->pos & 7] = check(f, sum, d, f->dlc > 8 ? 8 : f->dlc);
    uint16_t hi, lo;
    id_words(f, &hi, &lo);
    WR(mb, CODE_TX_OFF);
    WR(mb + 2, hi); WR(mb + 4, lo);
    for (int n = 0; n < 4; n++) WR(mb + 6 + 2 * n, d[2 * n] << 8 | d[2 * n + 1]);
    WR(mb, CODE_TX_GO | (f->dlc > 8 ? 8 : f->dlc));
    c->counter[i] = c->counter[i] >= 3839 ? 0 : c->counter[i] + 1;
}

/* Botschaft liegt an: abholen und auswerten */
__attribute__((noinline)) static void receive(fw_t *fw, int i)
{
    can_t *c = &fw->can;
    const cfg_t *g = fw->e.cfg;
    const canf_t *f = &g->canf[i];
    uint32_t q = base[f->bus], mb = q + CANMB(i);
    uint16_t cs = RD(mb);
    if (cs & 0x10) return;                                   /* wird gerade beschrieben */
    uint8_t d[8];
    for (int n = 0; n < 4; n++) { uint16_t w = RD(mb + 6 + 2 * n); d[2 * n] = w >> 8; d[2 * n + 1] = w; }
    (void)RD(q + CANTIMER);                                  /* Speicher freigeben */
    WR(q + IFLAG, ~(1u << i));
    unsigned len = cs & 15;
    if (len > 8) len = 8;
    for (int n = len; n < 8; n++) d[n] = 0;
    int gate = 1, gate_up = 1, zaehl = 0, hoch = -1;
    for (int k = c->first[i]; k < c->last[i]; k++) {         /* erst Pruefsumme und Freigabe */
        const cans_t *s = &g->cans[k];
        if (s->frame != i) continue;
        if (s->chan == CH_CHECKSUM && d[s->pos & 7] != check(f, s, d, len)) return;     /* verwerfen */
        if (s->chan == CH_COUNTER) {                         /* steht der Zaehler, ist der Inhalt alt: verwerfen */
            uint8_t z = d[s->pos & 7] & s->mul;
            zaehl = 0x4000 | z;
            if (zaehl == c->counter[i] || (s->ofs && z == s->ofs)) return;
        }
        if (s->chan == CH_GATE) gate &= ((d[s->pos & 7] & s->mul) == s->ofs) ^ (s->fmt == CF_S8);
        if (s->chan == CH_GATEUP) gate_up &= ((d[s->pos & 7] & s->mul) == s->ofs) ^ (s->fmt == CF_S8);
    }
    fw_pause(fw);
    c->counter[i] = zaehl;
    c->rest[i] = f->ms < 0xFFFF ? f->ms ? f->ms + 1 : 0 : 0xFFFF; c->rx_ok |= 1 << i;
    for (int k = c->first[i]; k < c->last[i]; k++) {
        const cans_t *s = &g->cans[k];
        int spez = s->chan >= CH_TQAIR && s->chan < CH_SPEZ_END;
        if (s->frame != i || (!spez && (s->chan < CH_EXT || s->chan >= CH_EXT + CAN_NEXT))) continue;
        unsigned last = s->fmt == CF_BIT ? s->pos >> 3 : s->pos + wide(s->fmt);
        if (last >= len) continue;                           /* Botschaft zu kurz */
        int32_t x = take(d, s);
        if (s->fmt != CF_BIT) x = x * s->mul / (s->div ? s->div : 1) + s->ofs;
        if (s->chan == CH_GEAR && s->fmt == CF_LO3 && f->id == 0x43F && x == 7) x = -2;   /* EGS1: 7 = R */
        if (s->chan == CH_TQRED || s->chan == CH_TQUP || s->chan == CH_TQAIR) {   /* -1 = keine Anforderung */
            int leer = (s->fmt == CF_U12 || s->fmt == CF_U12H) && (take(d, s) == 0x7FF || take(d, s) == -0x800);
            if (s->fmt == CF_R12 || s->fmt == CF_R12H) leer = take(d, s) == 0xFFF;   /* leer, gesperrt */
            x = !(s->chan == CH_TQUP ? gate_up : gate) || leer ? -1 : x < 0 ? 0 : x;
            if (s->chan == CH_TQUP) {                        /* zwei Felder in einer Botschaft: das kleinere gueltige */
                if (x < 0 || (hoch >= 0 && hoch < x)) x = hoch;
                hoch = x;
            }
        }
        x = x < -32768 ? -32768 : x > 32767 ? 32767 : x;
        if (spez) { c->spez[s->chan - CH_TQAIR] = x; c->spez_ok |= 1 << (s->chan - CH_TQAIR); continue; }
        c->ext[s->chan - CH_EXT] = x;
        c->ext_valid |= 1 << (s->chan - CH_EXT);
    }
}

/* Empfangene Groessen dieser Botschaft sind veraltet */
static void expire(can_t *c, const cfg_t *g, int i)
{
    c->rx_ok &= ~(1 << i); c->counter[i] = 0;
    for (int k = c->first[i]; k < c->last[i]; k++) {
        const cans_t *s = &g->cans[k];
        if (s->frame == i && s->chan >= CH_TQAIR && s->chan < CH_SPEZ_END) {
            c->spez[s->chan - CH_TQAIR] = 0;
            c->spez_ok &= ~(1 << (s->chan - CH_TQAIR));
        }
        if (s->frame == i && s->chan >= CH_EXT && s->chan < CH_EXT + CAN_NEXT) {
            c->ext[s->chan - CH_EXT] = 0;
            c->ext_valid &= ~(1 << (s->chan - CH_EXT));
        }
    }
}

void can_1ms(fw_t *fw)
{
    can_t *c = &fw->can;
    const cfg_t *g = fw->e.cfg;
    if (!c->up) return;
    if (can_neu) {                                           /* ueber die K-Line geaendert */
        if (can_neu & CAN_SIGNALE) { ranges(c, g); fw_pause(fw); }
        for (int i = 0; i < CAN_NFRAME; i++) if (can_neu & (1u << i)) { setup(c, g, i); fw_pause(fw); }
        can_neu = 0;
    }
    /* meist steht nur bei ein bis zwei der 16 Botschaften etwas an: Restzeiten zaehlen, Empfang gesammelt abfragen */
    /* meist steht nur bei ein bis zwei der 16 Botschaften etwas an: Restzeiten zaehlen, Empfang gesammelt abfragen */
    unsigned um = 0, da = 0, bit = 1;
    for (uint16_t *t = c->rest; t < c->rest + CAN_NFRAME; t++, bit <<= 1) {
        unsigned x = *t;
        if (!x) continue;
        *t = --x;
        if (!x) um |= bit;
    }
    for (int b = 0; b < 2; b++) if (c->hoert[b]) da |= RD(base[b] + IFLAG) & c->hoert[b];
    for (int i = 0; um | da; i++, um >>= 1, da >>= 1) {
        if (!((um | da) & 1)) continue;
        const canf_t *f = &g->canf[i];
        fw_pause(fw);
        if (f->dir == CAN_TX) { c->rest[i] = f->ms; send(fw, i); }
        else {
            if (da & 1) receive(fw, i);
            if ((um & 1) && !c->rest[i] && (c->rx_ok & (1 << i))) expire(c, g, i);     /* Zeit abgelaufen */
        }
        fw_pause(fw);
    }
}

/* Ganganzeige fuer das CAN11H-Kombiinstrument (43F) aus Waehlhebel, Programm und Gang; was: CH_ANZG.. */
static int anzeige(const fw_t *f, unsigned was)
{
    int gang = f->s.gear_can <= 6 ? f->s.gear_can : 0, w = f->can.ext[CH_WAHL - CH_EXT];
    if (!((f->can.ext_valid >> (CH_WAHL - CH_EXT)) & 1) || (w & 15) != ((w >> 4) ^ 15)) return -1;
    int hebel = w & 15, art = f->can.ext[CH_WPROG - CH_EXT] & 3;        /* 1 Sport, 2 manuell */
    int prog = hebel != 8 ? 0 : art == 1 ? 2 : art == 2 ? 1 : 0;
    if (was == CH_ANZG) return gang;
    if (was == CH_ANZP) return prog * 32;
    if (prog == 1 && gang) return gang > 4 ? gang + 4 : gang;
    return hebel == 1 ? 8 : hebel == 2 ? 7 : hebel == 4 ? 6 : hebel == 8 ? 5 : 0;
}

/* Messwerte in festen Einheiten fuer CAN und freie Ausgaenge. Nur der gefragte Wert wird berechnet.
 * Rueckgabe 0: gerade nicht verwendbar (Fuehlerfehler, nicht empfangen, ungueltig) oder nur fuer den CAN;
 * *x ist trotzdem gesetzt. */
int fw_wert(const fw_t *f, unsigned ch, int32_t *x)
{
    const engine_t *e = &f->e;
    const sensors_t *m = &f->s;
    unsigned bad = f->fault;
    int run = e->rpm >= e->cfg->crank_rpm, mod = e->cfg->tq_on == 2 && run;
    int32_t kmh = m->vss_ok ? m->vss : m->whl_ok ? (m->whl[0] + m->whl[1] + m->whl[2] + m->whl[3]) / 4 : -1;
    int32_t v = 0;
    int ok = 1;
    switch (ch) {
    case GV_GEAR:  v = e->gear; ok = v > 0; break;
    case GV_INPUT: v = (m->sw & SWB_AUX) != 0; break;
    case CH_RPM:   v = e->rpm; break;                                        /* 1/min */
    case CH_MAP:   v = m->map_kpa; ok = !(bad & (1 << AD_MAP)); break;
    case CH_TPS:   v = m->tps_pct; ok = !(bad & (1 << AD_TPS)); break;
    case CH_CLT:   v = m->clt_c;   ok = !(bad & (1 << AD_CLT)); break;
    case CH_IAT:   v = m->iat_c;   ok = !(bad & (1 << AD_IAT)); break;
    case CH_VBAT:  v = m->vbat_mv / 100; ok = !(bad & (1 << AD_VBAT)); break; /* 0,1 V */
    case CH_ADV:   v = e->adv; break;                                        /* 0,1 Grad */
    case CH_PW:    v = e->pw_us / 10; break;                                 /* 0,01 ms */
    case CH_DUTY:  v = e->duty; break;
    case CH_LAM1:
    case CH_LAM2:  v = f->lam.b[ch - CH_LAM1].lambda; ok = v > 0; break;     /* 0,001 */
    case CH_KGH:   v = (uint32_t)f->maf_q32 * 10 / 32; ok = !f->hfm_fail; break;   /* 0,1 kg/h */
    case CH_LOAD:  v = ec_load(e->cfg, m);                                   /* % bzw. kPa */
                   ok = e->cfg->load_mode == LM_HFM ? !f->hfm_fail : !(bad & (1 << (e->cfg->load_mode == LM_ALPHAN ? AD_TPS : AD_MAP))); break;
    case CH_BOOST: v = f->io.f.boost_duty; break;                            /* 0,1 % */
    case CH_PEDAL: v = e->cfg->etc_on ? f->etc.pedal : m->tps_pct * 10;      /* 0,1 %; mit Gaszug ist die Klappe das Pedal */
                   ok = e->cfg->etc_on ? !f->etc.fault : !(bad & (1 << AD_TPS)); break;
    case CH_TQ:    v = e->tq_nm; break;
    case CH_NMAX:  v = drehzahlgrenze(e, f->etc.fault, f->hfm_fail); ok = 0; break;   /* 1/min */
    case CH_TQPCT: v = e->tq_pct; break;
    case CH_VKMH:  v = kmh; ok = v >= 0; break;
    /* ab hier nur fuer den CAN */
    case CH_KNOCK: ok = 0; for (int i = 0; i < MAXCYL; i++) if (e->retard[i] > v) v = e->retard[i];
                   break;                                                    /* 0,1 Grad */
    case CH_FLAGS: v = run | f->io.pump << 1 | f->io.f.fan_on << 2 | e->limit << 3 | e->ocut << 4 | e->dfco << 5; ok = 0; break;
    case CH_ERROR: v = bad || f->hfm_fail || f->etc.fault || f->io.f.err; ok = 0; break;
    case CH_RUN:   v = run; ok = 0; break;
    case CH_BRAKE: v = RD(SW_BLS_REG) >> 15; ok = 0; break;                  /* Bremslicht, Pegel ungeprueft */
    case CH_TQK:   v = mod ? (int32_t)e->tqi_nm - e->tql_nm : e->tq_nm; ok = 0; break;   /* Kupplungsmoment, im Schub negativ */
    case CH_TQV:   v = mod ? -(int32_t)e->tql_nm : -20; ok = 0; break;       /* Verlustmoment; ohne Modell fest */
    case CH_TQO:   v = e->tqo_nm; ok = 0; break;                             /* ohne Eingriff des Getriebes */
    case CH_TQI:   v = mod ? e->tqi_nm : e->tq_nm + 20; ok = 0; break;       /* indiziert */
    case CH_TQIO:  v = e->tqo_nm + (mod ? (int32_t)e->tql_nm : 20); ok = 0; break;
    case CH_KLST:  v = e->rpm && !run ? 0x15 : 0x05; ok = 0; break;          /* Klemme R + 15, beim Start + 50 */
    case CH_FAHRT: v = (f->can.ext_valid >> (CH_GEAR - CH_EXT)) & 1 && f->can.ext[CH_GEAR - CH_EXT] == -2 ? 2 : 1; ok = 0; break;
    case CH_WSFL: case CH_WSFR: case CH_WSRL: case CH_WSRR:
                   v = m->whl_ok ? m->whl[ch - CH_WSFL] : kmh; ok = 0; break;
    case CH_LED: { int a = e->oil_ok ? k4_get(&e->cfg->led_kalt, e->oil_c) : 0, b = k4_get(&e->cfg->led_n, e->rpm);
                   v = a > b ? a : b; v = v < 0 ? 0 : v > 7 ? 7 : v; ok = 0; break; }          /* Warmlaufanzeige im Drehzahlmesser */
    case CH_MIL:   v = serie_mil(f); ok = 0; break;
    case CH_AC:    v = f->sf.ac_ein; ok = 0; break;
    case CH_GRA:   v = f->sf.gra ? f->sf.gra_soll : 0; ok = 0; break;        /* Setzgeschwindigkeit, 0 = aus */
    case CH_KL61:  v = run && m->vbat_mv > 12800; ok = 0; break;             /* Generator laedt */
    case CH_TQWUN: v = f->etc.fault ? 0 : (int)kf_get(&e->cfg->mf_pedal, e->rpm, m->pedal_pct) * e->cfg->tq_max_nm / 100; ok = 0; break;
    case CH_ANZG: case CH_ANZ: case CH_ANZP:
                   v = anzeige(f, ch); ok = 0; break;
    default:
        ok = 0;
        if (ch >= CH_EXT && ch < CH_EXT + CAN_NEXT) { v = f->can.ext[ch - CH_EXT]; ok = (f->can.ext_valid >> (ch - CH_EXT)) & 1; }
    }
    *x = v;
    return ok;
}
