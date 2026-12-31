/* Kennfeldspeicher, siehe ksp.h. Gleiche Schnittstelle wie save.c. Author: DanielF1978 */
#include "save.h"
#include "ksp.h"
#include "fw.h"
#if FEAT_KSP

static unsigned platzgr(const save_t *s) { return (KSP_KOPF + s->size + 255u) & ~255u; }
static unsigned plaetze(const save_t *s) { return KSP_LEN / platzgr(s); }
static unsigned rd16(unsigned o) { const uint8_t *p = KSP_ADR(o); return p[0] << 8 | p[1]; }
static unsigned be(const uint8_t *p) { return p[0] << 8 | p[1]; }
/* Hoechstens zwei Halbworte am Stueck (rund 35 us): in dieser Zeit wird keine Zahnflanke abgeholt */
static int schreib(unsigned o, const uint16_t *d, int n)
{
    int r = 0;
    for (; n > 0 && !r; n -= 2, o += 4, d += 2) { fw_atem(); r = fl_schreiben(o, d, n > 1 ? 2 : 1); }
    fw_atem();
    return r;
}
static int wr1(unsigned o, uint16_t v) { return schreib(o, &v, 1); }
static void stop(save_t *s, int status) { s->state = SVS_IDLE; s->status = status; s->neu = 0; s->nach = 0; }

static int leer(unsigned a, unsigned n)
{
    for (unsigned i = 0; i < n; i += 2) { if (rd16(a + i) != 0xFFFF) return 0; if (!(i & 30)) fw_atem(); }
    return 1;
}
/* Kopf schreiben; belegt den Platz s->platz */
static int beginnen(save_t *s, unsigned len)
{
    unsigned a = s->platz * platzgr(s);
    const uint16_t k[4] = { 'M' << 8 | 'K', s->ver, len, s->seq + 1u };
    s->slot = 0; s->pos = 0;
    return schreib(a, k, 4);
}
static int abschluss(save_t *s, unsigned crc)
{
    unsigned a = s->platz * platzgr(s);
    if (wr1(a + 8, crc) || wr1(a + 14, KSP_MARKE)) return -1;
    s->seq++; s->platz++;
    return 0;
}
/* Naechsten ganz leeren Platz suchen; 0 = voll */
static int freier(save_t *s)
{
    for (; s->platz < plaetze(s); s->platz++) if (leer(s->platz * platzgr(s), platzgr(s))) return 1;
    return 0;
}

void sv_load(save_t *s, void *cal, const void *ref, unsigned size, unsigned ver)
{
    s->cal = cal; s->ref = ref; s->size = size; s->ver = ver;
    s->state = SVS_IDLE; s->status = SV_DEFAULT; s->seq = 0; s->platz = 0;
    if (!ref) return;
    int gut = -1;
    /* Andere Version = andere Laenge = andere Platzgroesse: am ersten Platz erkennbar */
    if (rd16(0) == ('M' << 8 | 'K') && rd16(2) != ver) { s->platz = plaetze(s); s->status = SV_STALE; return; }
    for (unsigned i = 0; i < plaetze(s); i++) {
        unsigned a = i * platzgr(s), len = rd16(a + 4);
        if (rd16(a) == 0xFFFF) continue;                       /* unterbrochen Geschriebenes dahinter gibt es nicht */
        s->platz = i + 1;
        if (rd16(a) != ('M' << 8 | 'K') || rd16(a + 2) != ver || rd16(a + 14) != KSP_MARKE || (len && len != size)) continue;
        if (len && sv_crc(KSP_ADR(a + KSP_KOPF), len) != rd16(a + 8)) continue;
        gut = len ? (int)i : -1;                               /* Laenge 0: Werksstand */
        s->seq = rd16(a + 6);
    }
    if (gut < 0) return;
    const uint8_t *p = KSP_ADR(gut * platzgr(s) + KSP_KOPF);
    for (unsigned i = 0; i < size; i++) s->cal[i] = p[i];
    s->status = SV_LOADED;
}

/* Beginn einer Sicherung, einer Annahme (len aus up_len) oder des Werksstands; loescht vorher, wenn noetig */
static int start(save_t *s, int was)
{
    if (!s->ref || s->state != SVS_IDLE) return 0;
    s->neu = 0; s->nach = was;
    if (!freier(s)) {
        if (!s->steht) { stop(s, SV_FULL); return 0; }
        s->state = SVS_ERASE; s->status = SV_BUSY;
        return 1;
    }
    if (was == 2) {                                            /* Kopf ohne Daten */
        if (beginnen(s, 0) || abschluss(s, 0)) { s->platz++; stop(s, SV_ERROR); return 0; }
        stop(s, SV_DEFAULT);
        return 1;
    }
    if (beginnen(s, s->size)) { s->platz++; stop(s, SV_ERROR); return 0; }
    s->crc = 0xFFFF; s->state = was == 3 ? SVS_LOAD : SVS_WRITE; s->status = SV_BUSY;
    return 1;
}
int sv_save(save_t *s)  { s->versuche = 0; return start(s, 1); }
int sv_erase(save_t *s) { return start(s, 2); }
void sv_touch(save_t *s) { if (s->state == SVS_WRITE) s->neu = 1; }

void sv_step(save_t *s, uint32_t now)
{
    unsigned a = s->platz * platzgr(s) + KSP_KOPF;
    (void)now;
    if (s->state == SVS_ERASE) {
        if (!s->steht) return;                                 /* Loeschen ruht, solange der Motor dreht */
        int r = fl_loeschen(), was = s->nach;
        if (!r) return;
        if (r < 0) { stop(s, SV_ERROR); return; }
        /* Zuerst den gueltigen Stand aus dem RAM sichern, dann erst eine neue Konfiguration annehmen */
        s->platz = 0; s->state = SVS_IDLE;
        start(s, was == 3 ? 1 : was);
        if (was == 3 && s->state == SVS_WRITE) s->nach = 3;
        return;
    }
    if (s->state != SVS_WRITE) return;
    if (s->neu) {                                              /* verstellt: Platz aufgeben, von vorn */
        int was = s->nach;
        s->platz++; s->state = SVS_IDLE;
        if (++s->versuche > 5) { stop(s, SV_ERROR); return; }
        if (start(s, 1)) s->nach = was;
        return;
    }
    uint16_t w[2];
    unsigned n = 0;
    for (; n < 2 && s->pos + 2 * n < s->size; n++) {
        const uint8_t *p = s->cal + s->pos + 2 * n;
        w[n] = p[0] << 8 | p[1];                               /* Laenge ist gerade (cfg_t) */
    }
    if (n) {
        if (schreib(a + s->pos, w, n)) { s->platz++; stop(s, SV_ERROR); return; }
        s->pos += 2 * n;
        return;
    }
    s->crc = sv_crc(KSP_ADR(a), s->size);
    for (unsigned i = 0; i < s->size; i++) {
        if (KSP_ADR(a)[i] != s->cal[i]) { s->neu = 1; return; }
        if (!(i & 31)) fw_atem();
    }
    int was = s->nach;
    if (abschluss(s, s->crc)) { s->platz++; stop(s, SV_ERROR); return; }
    stop(s, SV_SAVED);
    if (was == 3) start(s, 3);
}

int sv_up_begin(save_t *s, unsigned len, unsigned crc)
{
    if (s->state == SVS_LOAD) { s->platz++; stop(s, SV_ERROR); }        /* vorige Annahme abgebrochen */
    if (len != s->size || !s->steht) return 0;
    s->up_len = len; s->up_crc = crc;
    return start(s, 3);
}
int sv_up_data(save_t *s, unsigned off, const uint8_t *d, unsigned n)
{
    uint16_t w[4];
    if (s->state != SVS_LOAD || (n & 1) || !n) return 0;
    if (off + n == s->pos) return 1;                           /* Wiederholung nach verlorener Antwort */
    if (off != s->pos || off + n > s->up_len) return 0;
    unsigned a = s->platz * platzgr(s) + KSP_KOPF + off;
    for (unsigned i = 0; i < n; i += 8) {
        unsigned k = 0;
        for (; k < 4 && i + 2 * k < n; k++) w[k] = be(d + i + 2 * k);
        if (schreib(a + i, w, k)) { s->platz++; stop(s, SV_ERROR); return 0; }
        }
    s->pos += n;
    return 1;
}
const void *sv_up_pruefen(save_t *s)
{
    const uint8_t *p = KSP_ADR(s->platz * platzgr(s) + KSP_KOPF);
    if (s->state != SVS_LOAD || s->pos != s->up_len || sv_crc(p, s->up_len) != s->up_crc) return 0;
    return p;
}
int sv_up_end(save_t *s, int ok)
{
    if (s->state != SVS_LOAD) return 0;
    if (!ok || abschluss(s, s->up_crc)) { s->platz++; stop(s, SV_ERROR); return 0; }
    stop(s, SV_SAVED);
    return 1;
}
#endif
