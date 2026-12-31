/* EEPROM (25er-Reihe): 06 WREN, 02 Adresse Daten, 03 Adresse, 05 Status. Geschrieben wird wie
 * in der Serie in Paketen zu 2 Byte auf geraden Adressen. */
#include "save.h"
#include "fw.h"

#define WRITE_TIMEOUT (50 * TICKS_PER_MS)

void ee_rd(unsigned a, uint8_t *p, int n)              /* n <= 4 */
{
    uint8_t tx[8] = { 3, a >> 8, a }, rx[8];
    ee_xfer(tx, rx, 3 + n);
    for (int i = 0; i < n; i++) p[i] = rx[3 + i];
}
int ee_busy(void) { uint8_t tx[2] = { 5, 0 }, rx[2]; ee_xfer(tx, rx, 2); return rx[1] & 1; }
void ee_wr2(unsigned a, const uint8_t *p)
{
    uint8_t en = 6, tx[5] = { 2, a >> 8, a, p[0], p[1] }, rx[5];
    ee_xfer(&en, rx, 1);
    ee_xfer(tx, rx, 5);
}

/* CRC16-CCITT (0x1021, Start 0xFFFF), byteweise. Laeuft beim Start ueber mehrere KB: die
 * bitweise Rechnung dauerte aus dem Flash so lange, dass der Watchdog (100 ms) knapp wurde. */
static uint16_t crc_byte(uint16_t c, uint8_t b)
{
    unsigned x = (c >> 8) ^ b;
    x ^= x >> 4;
    return (uint16_t)((c << 8) ^ (x << 12) ^ (x << 5) ^ x);
}
static uint16_t crc16(const uint8_t *p, unsigned n)
{
    uint16_t c = 0xFFFF;
    while (n--) {
        c = crc_byte(c, *p++);
#ifdef __powerpc__
        if (!(n & 31)) fw_atem();
        if (!(n & 255)) { *(volatile uint16_t *)0x2FC00E = 0x556C; *(volatile uint16_t *)0x2FC00E = 0xAA39; }
#endif
    }
    return c;
}
uint16_t sv_crc(const uint8_t *p, unsigned n) { return crc16(p, n); }

#if !FEAT_KSP
static unsigned u16(const uint8_t *p) { return p[0] << 8 | p[1]; }
static int ours(const uint8_t *h) { return h[0] == 'M' && h[1] == '5'; }

/* Platz lesen und pruefen; 0 = gueltig, SV_STALE (fremde Basis), -1 = leer oder kaputt.
 * apply: Saetze {Offset 16 Bit, Laenge 8 Bit, Daten} dabei in cal eintragen. */
static int slot_read(save_t *s, int slot, unsigned *seq, int apply)
{
    unsigned a = SV_BASE + slot * SV_SLOT, off = 0, rest = 0, kopf = 0;
    uint8_t h[SV_HDR], b[4];
    for (unsigned i = 0; i < SV_HDR; i += 4) ee_rd(a + i, h + i, 4);
    unsigned len = u16(h + 6);
    if (!ours(h) || len > SV_SLOT - SV_HDR) return -1;
    uint16_t c = 0xFFFF;
    for (unsigned i = 0; i < len; i++) {
        if (!(i & 3)) ee_rd(a + SV_HDR + i, b, 4);
        uint8_t x = b[i & 3];
        c = crc_byte(c, x);
        if (!apply) continue;
        if (rest) { s->cal[off++] = x; rest--; continue; }
        if (kopf++ < 2) { off = (off << 8 | x) & 0xFFFF; continue; }
        kopf = 0; rest = x;
        if (off + rest > s->size) return -1;
    }
    if (c != u16(h + 10)) return -1;
    if (h[2] != s->ver || u16(h + 8) != s->ref_crc) return SV_STALE;
    *seq = u16(h + 4);
    return 0;
}

void sv_load(save_t *s, void *cal, const void *ref, unsigned size, unsigned ver)
{
    s->cal = cal; s->ref = ref; s->size = size; s->ver = ver;
    s->state = SVS_IDLE; s->status = SV_DEFAULT; s->slot = 1; s->seq = 0;
    if (!ref) return;
    s->ref_crc = crc16(ref, size);
    int best = -1;
    unsigned q;
    for (int i = 0; i < 2; i++) {
        int r = slot_read(s, i, &q, 0);
        if (r == SV_STALE) s->status = SV_STALE;
        if (!r && (best < 0 || (int16_t)(q - s->seq) > 0)) { best = i; s->seq = q; }
    }
    if (best < 0) return;
    if (slot_read(s, best, &q, 1)) {                   /* beim zweiten Lesen gestoert: Werksstand */
        for (unsigned i = 0; i < size; i++) s->cal[i] = s->ref[i];
        return;
    }
    s->slot = best; s->status = SV_LOADED;
}

/* naechstes Byte der Unterschiede cal gegen ref, -1 = Ende */
static int next(save_t *s)
{
    const uint8_t *c = s->cal, *r = s->ref;
    unsigned i = s->i, size = s->size;
    if (s->n && s->k == s->n + 3) { i += s->n; s->n = 0; }              /* Satz fertig */
    if (!s->n) {
        while (i < size && c[i] == r[i]) if (!(++i & 15)) fw_atem();
        s->i = i;
        if (i >= size) return -1;
        unsigned end = i + 1;
        for (unsigned k = end; k < size && k < i + 255 && k < end + 4; k++)   /* kurze Luecken mitnehmen */
            { if (c[k] != r[k]) end = k + 1; if (!(k & 15)) fw_atem(); }
        s->n = end - i; s->k = 0;
    }
    unsigned k = s->k++;
    return k == 0 ? i >> 8 : k == 1 ? i & 255 : k == 2 ? s->n : c[i + k - 3];
}
static void rewind(save_t *s) { s->i = 0; s->n = 0; s->pos = 0; }

/* Byte an Stelle pos des Speicherbilds; ab SV_HDR nur der Reihe nach abrufen */
static uint8_t image(save_t *s, unsigned pos)
{
    unsigned len = s->len, v;
    if (pos >= SV_HDR) { int x = next(s); return x < 0 ? 0xFF : x; }
    switch (pos >> 1) {
    case 0:  v = 'M' << 8 | '5'; break;
    case 1:  v = s->ver << 8; break;
    case 2:  v = s->seq + 1; break;
    case 3:  v = len; break;
    case 4:  v = s->ref_crc; break;
    default: v = s->crc;
    }
    return pos & 1 ? v : v >> 8;
}

int sv_save(save_t *s)
{
    if (!s->ref || (s->state != SVS_IDLE && !s->neu)) return 0;
    unsigned len = 0;
    uint16_t c = 0xFFFF;
    rewind(s); s->neu = 0; s->state = SVS_IDLE;
    for (int x; (x = next(s)) >= 0; ) {                /* Laenge und Pruefsumme vorab */
        c = crc_byte(c, x);
        if (++len > SV_LEN - SV_HDR) { s->status = SV_TOO_BIG; return 0; }
        if (!(len & 7)) fw_atem();
    }
    s->crc = c; s->len = len;
    s->total = (SV_HDR + len + 1) & ~1u;
    rewind(s); s->state = SVS_CHECK; s->status = SV_BUSY;
    return 1;
}

void sv_touch(save_t *s) { if (s->state != SVS_IDLE && s->state != SVS_ERASE) s->neu = 1; }

int sv_erase(save_t *s)
{
    if (!s->ref || s->state != SVS_IDLE) return 0;
    s->pos = 0; s->state = SVS_ERASE; s->status = SV_BUSY;
    return 1;
}

static void stop(save_t *s, int status) { s->state = SVS_IDLE; s->status = status; }

void sv_step(save_t *s, uint32_t now)
{
    if (s->state == SVS_IDLE) return;
    if (s->neu && !sv_save(s)) return;
    if (s->state != SVS_WRITE && s->state != SVS_ERASE && ee_busy()) return;   /* Fehlerspeicher schreibt evtl. */
    unsigned target = s->slot ^ 1, base = SV_BASE + target * SV_SLOT;
    uint8_t t[4];
    if (s->state == SVS_CHECK) {                       /* nur leeren oder eigenen Platz benutzen */
        ee_rd(base + s->pos, t, 4);
        if (!s->pos && ours(t)) { s->state = SVS_WRITE; s->t_write = now; return; }
        for (int i = 0; i < 4; i++) if (t[i] != 0xFF && !(!s->pos && !t[0] && !t[1])) { stop(s, SV_FOREIGN); return; }
        if (!s->pos && !t[0] && !t[1]) { s->state = SVS_WRITE; s->t_write = now; return; }   /* von uns geloescht */
        if ((s->pos += 4) >= SV_LEN) { s->pos = 0; s->state = SVS_WRITE; s->t_write = now; }
        return;
    }
    if (s->state == SVS_VERIFY) {
        ee_rd(base + s->pos, t, 2);
        for (int i = 0; i < 2; i++) if (t[i] != image(s, s->pos + i)) { stop(s, SV_ERROR); return; }
        if ((s->pos += 2) >= s->total) { s->slot = target; s->seq++; stop(s, SV_SAVED); }
        return;
    }
    if (ee_busy()) { if (now - s->t_write > WRITE_TIMEOUT) stop(s, SV_ERROR); return; }
    static const uint8_t null[2] = { 0, 0 };
    if (s->state == SVS_ERASE) {
        if (s->pos >= 2) { s->slot = 1; s->seq = 0; stop(s, SV_DEFAULT); return; }
        unsigned a = SV_BASE + s->pos++ * SV_SLOT;
        ee_rd(a, t, 2);
        if (ours(t)) { ee_wr2(a, null); s->t_write = now; }
        return;
    }
    /* SVS_WRITE: Kennung zuerst ungueltig machen und als letztes setzen */
    unsigned off = s->pos;
    if (off >= s->total) {
        if (off > s->total) { rewind(s); s->state = SVS_VERIFY; return; }
        off = 0;
    }
    if (s->pos) for (int i = 0; i < 2; i++) t[i] = image(s, off + i);
    ee_wr2(base + off, s->pos ? t : null);
    s->t_write = now;
    s->pos += 2;
}
#endif
