#include "mu.h"

static void fault(mu_t *m, uint8_t code) { if (!m->fault) m->fault = code; }

/* Entprellung wie im Original: +3 je Fehler, -1 je gutem Durchlauf, Grenze 12 */
static void debounce(mu_t *m, int bad, uint8_t *cnt, uint8_t code)
{
    if (bad) {
        if (*cnt < 12 - 3) *cnt += 3;
        else { *cnt = 12; fault(m, code); }
    } else {
        *cnt = (*cnt > 1) ? *cnt - 1 : 0;
    }
}

void mu_init(mu_t *m, uint8_t err_code, uint8_t rst_ctr)
{
    uint8_t *p = (uint8_t *)m;
    for (unsigned i = 0; i < sizeof *m; i++) p[i] = 0;
    m->state  = (rst_ctr > 7) ? MU_ST_LOCKED : MU_ST_PREDRIVE;
    m->q_calc = -1;
    m->err_code = err_code;
    m->rst_ctr  = rst_ctr;
}

static void eval_predrive(mu_t *m)
{
    if (m->rx[1] == MU_ST_LOCKED) { m->state = MU_ST_LOCKED; return; }
    if (m->rx_bad)                      fault(m, 1);
    else if (m->rx[1] != m->state)      fault(m, 2);
    else if ((m->rx[4] & 0x3F) != 1)    fault(m, 4);
    else if ((m->rx[4] >> 6) != 0)      fault(m, 5);
    else m->state = MU_ST_HANDOVER;
}

static void eval_handover(mu_t *m)
{
    if (m->rx[1] == MU_ST_LOCKED) { m->state = MU_ST_LOCKED; return; }
    if (m->rx_bad)                 { fault(m, 1); return; }
    if (m->rx[1] != m->state)      { fault(m, 2); return; }
    m->filt = m->tog_prev = m->rx[3];
    m->state = MU_ST_RUN;
}

static void eval_run(mu_t *m)
{
    if (m->rx[1] == MU_ST_LOCKED) { m->state = MU_ST_LOCKED; return; }

    debounce(m, m->rx_bad, &m->db_sum, 1);
    if (m->rx_bad) goto out;
    debounce(m, m->rx[1] != MU_ST_RUN, &m->db_head, 2);
    if (m->rx[1] != MU_ST_RUN) goto out;

    /* Steuerbits muessen innerhalb von 8 Schritten wechseln */
    if (m->tog_cnt >= 7) {
        m->tog_cnt = 0;
        debounce(m, ((m->rx[3] ^ m->tog_prev) & 0x3E) != 0x3E, &m->db_tog, 8);
        m->tog_prev = m->rx[3];
    } else {
        m->tog_cnt++;
    }
    m->cnt_mu = m->rx[4];
    m->q      = m->rx[2] >> 2;

    if (m->half) goto out;          /* Rest nur bei jedem zweiten Schritt */

    /* Zaehlt der Fehlerzaehler der MU noch? */
    if (m->alive_cnt == 15) {
        int same = (m->alive_prev == m->cnt_mu);
        if (!same) m->alive_cnt = 0;
        else if (m->cnt_mu == 0) m->force_wrong = 1;
        debounce(m, same, &m->db_alive, 6);
    } else {
        m->alive_cnt++;
    }
    if (m->alive_cnt == 14) {
        if (m->cnt_mu == 0) m->force_wrong = 1;
        m->alive_prev = m->cnt_mu;
    }
    /* Zaehlt die Frage weiter? */
    if (m->cnt_mu == 0 && m->alive_cnt < 14)
        debounce(m, m->q_expect != m->q, &m->db_quest, 7);
    m->q_expect = (m->q == 55) ? 0 : m->q + 5;
out:
    m->half = !m->half;
}

static void build(mu_t *m)
{
    uint8_t s = m->state;
    m->tx[0] = m->tx[1] = s;

    if (s == MU_ST_PREDRIVE || s == MU_ST_LOCKED) {
        m->tx[2] = m->err_code;
        m->tx[3] = m->rst_ctr;
    }
    if (s == MU_ST_PREDRIVE) {
        m->tx[4] = 0x01;            /* SW-Version des Hauptrechners */
        m->tx[5] = 0;
        return;
    }
    if (s == MU_ST_LOCKED) {
        m->tx[4] = 0xFF; m->tx[5] = m->tx[6] = 0;
        return;
    }
    if (s == MU_ST_HANDOVER) {
        m->tx[2] = 0; m->tx[4] = 0xFF; m->tx[5] = m->tx[6] = 0;
        return;
    }

    /* MU_ST_RUN */
    m->mu_disable = m->rx[2] & 1;

    if (m->q != m->q_last || (m->cnt_mu > 0 && m->cnt_mu != m->cnt_last)) {
        /* neue Frage: Antwort folgt erst im naechsten Schritt */
        m->q_calc   = m->q;
        m->q_last   = m->q;
        m->cnt_last = m->cnt_mu;
    } else {
        uint8_t ans = m->q;         /* absichtlich falsch bzw. noch nichts */
        if (m->force_wrong) m->force_wrong = 0;
        else if (m->q_calc >= 0) ans = 57 - 5 * (m->q_calc / 5);   /* 12 Testfaelle */
        m->tx[3] = (uint8_t)((ans << 2) | (m->tx[3] & 3));
    }
    m->tx[3] &= 0xFC;

    uint8_t chg = m->rx[3] ^ m->filt_prev;
    m->tx[2]     = m->filt;
    m->filt      = (uint8_t)((m->filt & ~chg) | (chg & m->rx[3]));
    m->filt_prev = m->rx[3];

    m->tx[4] = 0xFF; m->tx[5] = m->tx[6] = 0;
}

static void exchange(mu_t *m)
{
    uint8_t x = 0, y = 0;
    for (int i = 0; i < 7; i++) x ^= m->tx[i];
    m->tx[7] = x;
    spi_xfer(m->tx, m->rx);
    for (int i = 0; i < 7; i++) y ^= m->rx[i];
    m->rx_bad = (y != m->rx[7]);
}

void mu_poll(mu_t *m)
{
    static const uint8_t req[8] = { 0x7E, 0x7E, 0, 0, 0, 0, 0, 0 };
    uint8_t r[8], y = 0;
    spi_xfer(req, r);
    for (int i = 0; i < 7; i++) y ^= r[i];
    int ok = (y == r[7]) && (r[1] == 0x7E);
    for (int i = 0; i < 4; i++)
        m->adc[i] = ok ? (uint16_t)((r[2 + i] << 2) | ((r[6] >> (2 * i)) & 3)) : 0xFFFF;
}

int mu_begin(mu_t *m)
{
    if (m->tx[1] != 0) {            /* erster Aufruf: noch keine Antwort da */
        if      (m->state == MU_ST_PREDRIVE) eval_predrive(m);
        else if (m->state == MU_ST_HANDOVER) eval_handover(m);
        else if (m->state == MU_ST_RUN)      eval_run(m);
    }
    build(m);
    exchange(m);
    /* wie im Original: gueltiger Kopf der Antwort, sonst der gesendete Zustand */
    uint8_t h = m->rx[1];
    if (m->rx_bad || !(h == MU_ST_PREDRIVE || h == MU_ST_LOCKED || h == MU_ST_RUN ||
                       h == MU_ST_HANDOVER || h == 0x7E))
        h = m->state;
    return h == MU_ST_LOCKED || h == MU_ST_RUN || h == MU_ST_HANDOVER;
}
