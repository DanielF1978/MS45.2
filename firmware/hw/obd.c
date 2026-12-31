/* Abgasrelevante Diagnosedienste nach SAE J1979 ueber die K-Line, ISO 14230 mit Schnellstart, 10400 Baud.
 * Dienste 01, 02, 03, 04, 07, dazu 05 und 06 (FEAT_BMW_DIAG, je ein Pruefwert); 09 fehlt weiterhin, weil
 * die Fahrgestellnummer nicht bekannt ist. Kein 5-Baud-Start. Liegt im Flash (3. Teil).
 * Nicht mit einem echten Tester geprueft. Author: DanielF1978 */
#include "kline.h"

#define ADR 0x11

static const uint16_t codes[NDTC] = {
    0x0115, 0x0110, 0x0120, 0x0105, 0x0560, 0x0100, 0x2101, 0x0130, 0x0150, 0x0325, 0x0010, 0x0013, 0x0171, 0x0524, 0x0298, 0x0234, 0x0520, 0x0602, 0x0136, 0x0156,
    0x0301, 0x0302, 0x0303, 0x0304, 0x0305, 0x0306, 0x0300, 0x0420, 0x0430, 0x0410, 0x0441, 0x0128, 0x0116, 0x0571, 0x0704, 0x0500, 0x0600, 0x0170, 0x0173,
    0x0505, 0x061A, 0x2119, 0x0340, 0x0335, 0x0101, 0x0513, 0x0562, 0x2669, 0x0040 };

unsigned obd_code(int dt) { return dt >= 0 && dt < NDTC ? codes[dt] : 0; }

static int in(int x) { return x < 0 ? 0 : x > 255 ? 255 : x; }

#if FEAT_BMW_DIAG
/* Dienste 05 (alte Form, nur Sonde 1 vorn) und 06 (neue Form, ein TID "Katalysator"), aus
 * vorhandenen Werten, kein eigener Mitschnitt noetig. Nicht unterstuetzte TID/MID: leere
 * Liste (laut J1979 zulaessig). */
static int obd_05(const fw_t *f, unsigned tid, uint8_t *d)
{
    const cfg_t *g = f->e.cfg;
    if (tid != 1 || !g->lam_on) return 0;                      /* nur TID 1: Lambdasonde vorn, Bank 1 */
    d[0] = g->lam_ri_target >> 8; d[1] = g->lam_ri_target; d[2] = 0; d[3] = 0xFF;
    d[4] = g->lam_ri_ready >> 8; d[5] = g->lam_ri_ready; d[6] = 0; d[7] = 0xFF;
    return 8;
}
static int obd_06(const fw_t *f, unsigned mid, uint8_t *d)
{
    const cfg_t *g = f->e.cfg;
    if (mid != 1 || !g->kat_on) return 0;                      /* nur MID 1: Katalysator Bank 1 */
    d[0] = 1; d[1] = in((int)f->sf.kat_mv[0] * 255 / 1000); d[2] = 0; d[3] = in(g->kat_stim * 255 / 50); d[4] = 1; d[5] = 0xFF;
    return 6;
}
#endif

/* Daten der Antwort stehen ab buf[3] */
static void senden(kline_t *k, unsigned len, uint32_t now)
{
    uint8_t *b = k->buf, s = 0;
    b[0] = 0x80 | len; b[1] = 0xF1; b[2] = ADR;
    for (unsigned i = 0; i < len + 3; i++) s += b[i];
    b[len + 3] = s;
    k->len = len + 4; k->pos = 0; k->tx = 1; k->t_send = now + 30 * TICKS_PER_MS;
}

/* bestaetigt (03): Zustand ab 2; anstehend (07): Zustand 1 oder in dieser Fahrt gesehen */
static int zaehlt(const fw_t *f, int i, int dienst)
{
    int st = f->sf.obd.st[i];
    if (dienst == 3) return st >= 2 && st <= 4;
    return st == 1 || (f->prot.gesehen[i >> 5] >> (i & 31) & 1);
}

int obd_weiter(kline_t *k, fw_t *f, uint32_t now)
{
    if (!k->folge) return 0;
    uint8_t *d = k->buf + 3;
    int n = 0, i = k->folge - 1;
    d[0] = 0x40 | k->dienst;
    if (k->dienst == 9) {                                       /* Fahrgestellnummer: fuenf Botschaften zu vier Zeichen, vorn mit Nullen aufgefuellt */
        const char *v = f->e.cfg->vin;
        d[1] = 2; d[2] = i + 1;
        for (int j = 0; j < 4; j++) { int z = 4 * i + j - 3; d[3 + j] = z < 0 ? 0 : v[z] ? v[z] : '0'; }
        k->folge = i < 4 ? i + 2 : 0;
        senden(k, 7, now);
        return 1;
    }
    for (int j = 1; j < 7; j++) d[j] = 0;
    for (; i < NDTC && n < 3; i++) if (zaehlt(f, i, k->dienst)) { d[1 + 2 * n] = codes[i] >> 8; d[2 + 2 * n] = codes[i]; n++; }
    int erste = k->folge == 1;
    k->folge = 0;
    for (int j = i; j < NDTC; j++) if (zaehlt(f, j, k->dienst)) { k->folge = j + 1; break; }
    if (!n && !erste) return 0;
    senden(k, 7, now);
    return 1;
}

/* Wert einer PID nach d; Rueckgabe Laenge, 0 = nicht unterstuetzt */
static int pid(const fw_t *f, unsigned p, uint8_t *d)
{
    const engine_t *e = &f->e;
    const sensors_t *s = &f->s;
    const cfg_t *g = e->cfg;
    unsigned v;
    switch (p) {
    case 0x01: {
        int n = 0;
        for (int i = 0; i < NDTC; i++) n += zaehlt(f, i, 3);
        int mil = 0;
        for (int i = 0; i < NDTC; i++) mil |= zaehlt(f, i, 3) && (g->mil_maske[i >> 5] >> (i & 31) & 1);
        unsigned b = f->sf.obd.bereit;
        d[0] = n | mil << 7;
        d[1] = 0x06 | (g->aus_on != 0) | ((g->aus_on && !(b & 1)) ? 0x10 : 0);
        d[2] = (g->kat_on != 0) | ((g->diag & DG_TEV) != 0) << 2 | ((g->diag & DG_SL) != 0) << 3 | (g->lam_on != 0) << 5;
        d[3] = (g->kat_on && !(b & 2)) | ((g->diag & DG_TEV) && !(b & 16)) << 2 | ((g->diag & DG_SL) && !(b & 8)) << 3 | (g->lam_on && !f->lam.b[0].ready) << 5;
        return 4; }
    case 0x04: d[0] = in((int)ec_load(g, s) * 255 / 100); return 1;
    case 0x05: d[0] = in(s->clt_c + 40); return 1;
    case 0x06: case 0x08: d[0] = in(128 + f->lam.b[p == 8].corr / 1000 * 128 / 1000); return g->lam_on > (p == 8) ? 1 : 0;
    case 0x07: case 0x09: d[0] = in(128 + f->sf.ad.mul[p == 9] * 128 / 10000); return g->lam_on > (p == 9) ? 1 : 0;
    case 0x0B: d[0] = in(s->map_kpa); return s->map_fail ? 0 : 1;
    case 0x0C: v = e->rpm * 4u; d[0] = v >> 8; d[1] = v; return 2;
    case 0x0D: d[0] = s->vss_ok ? in(s->vss) : 0; return 1;
    case 0x0E: d[0] = in(e->adv / 5 + 128); return 1;
    case 0x0F: d[0] = in(s->iat_c + 40); return 1;
    case 0x11: d[0] = s->tps_pct * 255 / 100; return 1;
    case 0x13: d[0] = g->lam_on > 1 ? 0x11 : g->lam_on != 0; return 1;
    case 0x10 : v = (uint32_t)f->maf_q32 * 1000 / 1152; d[0] = v >> 8; d[1] = v; return g->load_mode == LM_HFM ? 2 : 0;   /* 0,01 g/s */
    case 0x1C: d[0] = 5; return 1;                              /* keine Zulassung nach OBD */
    case 0x15: v = f->nk.b[0].mv / 5; d[0] = in(v); d[1] = 0xFF; return g->nk_on ? 2 : 0;
    case 0x1F: v = e->run_ms / 1000; if (v > 65535) v = 65535; d[0] = v >> 8; d[1] = v; return 2;
    case 0x42: d[0] = s->vbat_mv >> 8; d[1] = s->vbat_mv; return 2;
    case 0x46: d[0] = in(s->iat_c + 40); return 1;
    }
    return 0;
}

/* Bitfeld der vorhandenen PIDs aus pid() selbst ableiten, damit beides nie auseinanderlaeuft */
static int liste(const fw_t *f, unsigned p, uint8_t *d)
{
    uint8_t x[4];
    for (int i = 0; i < 4; i++) d[i] = 0;
    for (unsigned i = 1; i <= 32; i++) {
        if (!(i & 7)) fw_atem();
        if (((p + i) & 31) ? pid(f, p + i, x) : p + i <= 0x40) d[(i - 1) >> 3] |= 0x80 >> ((i - 1) & 7);
    }
    return 4;
}

static unsigned dienst(kline_t *k, fw_t *f, uint8_t *d, unsigned len, uint32_t now)
{
    unsigned sid = d[0], p = d[1];
    const obd_t *o = &f->sf.obd;
    int n;
    switch (sid) {
    case 0x81: d[0] = 0xC1; d[1] = 0xEF; d[2] = 0x8F; return 3;
    case 0x82: d[0] = 0xC2; return 1;
    case 0x3E: d[0] = 0x7E; return 1;
    case 0x01:
        if (len < 2) return 0;
        n = p == 0 || p == 0x20 || p == 0x40 ? liste(f, p, d + 2) : pid(f, p, d + 2);
        d[0] = 0x41; return n ? 2 + n : 0;
    case 0x02:                                                  /* Umgebungswerte des ersten Fehlers */
        if (len < 3 || d[2]) return 0;
        n = 0;
        if (p == 0) { d[3] = 0x58; d[4] = 0x18; d[5] = 0; d[6] = 0; n = 4; }
        else if (p == 2) { unsigned c = o->fr_nr ? codes[(o->fr_nr - 1) % NDTC] : 0; d[3] = c >> 8; d[4] = c; n = 2; }
        else if (!o->fr_nr) return 0;
        else if (p == 4) { d[3] = in(o->fr_last * 255 / 100); n = 1; }
        else if (p == 5) { d[3] = o->fr_clt; n = 1; }
        else if (p == 0x0C) { unsigned v = o->fr_rpm * 200u; d[3] = v >> 8; d[4] = v; n = 2; }
        else if (p == 0x0D) { d[3] = o->fr_kmh; n = 1; }
        d[0] = 0x42; return n ? 3 + n : 0;
    case 0x09:                                                  /* Fahrzeuginformation nach J1979 fuer ISO 14230 */
        if (len < 2 || !f->e.cfg->vin[0]) return 0;              /* keine Nummer hinterlegt: Dienst schweigt */
        d[0] = 0x49;
        if (p == 0) { d[2] = 1; d[3] = 0xC0; d[4] = d[5] = d[6] = 0; return 7; }   /* unterstuetzt: 01 und 02 */
        if (p == 1) { d[2] = 5; return 3; }                      /* Zahl der Botschaften */
        if (p == 2) { k->dienst = 9; k->folge = 1; obd_weiter(k, f, now); }
        return 0;
    case 0x03: case 0x07: k->dienst = sid; k->folge = 1; obd_weiter(k, f, now); return 0;
#if FEAT_BMW_DIAG
    case 0x05:
        if (len < 2) return 0;
        n = obd_05(f, p, d + 2); d[0] = 0x45; return n ? 2 + n : 0;
    case 0x06:
        if (len < 2) return 0;
        n = obd_06(f, p, d + 2); d[0] = 0x46; return n ? 2 + n : 0;
#endif
    case 0x04:
        if (f->e.rpm) { d[2] = 0x22; d[1] = sid; d[0] = 0x7F; return 3; }        /* nur bei stehendem Motor */
        dtc_clear(&k->dtc); obd_loeschen(f); d[0] = 0x44; return 1;
    }
    return 0;                                                   /* nicht unterstuetzt: J1979 verlangt Schweigen */
}

void obd_byte(kline_t *k, fw_t *f, uint8_t b, uint32_t now)
{
    uint8_t *q = k->buf;
    q[k->n++] = b;
    if (k->n == 1 && (b & 0xC0) != 0xC0 && (b & 0xC0) != 0x80) { k->n = 0; return; }
    unsigned len = q[0] & 0x3F;
    if (!len || len > 7) { k->n = 0; return; }
    if (k->n < len + 4) return;
    k->n = 0;
    uint8_t s = 0;
    for (unsigned i = 0; i < len + 3; i++) s += q[i];
    if (s != q[len + 3] || q[1] != ((q[0] & 0xC0) == 0xC0 ? 0x33 : ADR) || q[2] != 0xF1) return;
    k->t_obd = now;
    if ((len = dienst(k, f, q + 3, len, now))) senden(k, len, now);
}
