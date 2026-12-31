/* Einstellungen: QACR0 = 0x00B7 (QCLK 2 MHz), CCW = Kanalnummer,
 * Ende der Liste = Kanal 63. Abweichend: fortlaufende Abtastung per Software (MQ1 = 10001)
 * und lange Abtastzeit (IST = 11). */
#include "adc.h"

IN_FLASH void adc_init(adc_t *a, const cfg_t *g)
{
    const uint8_t ch[AD_N] = { g->ch_clt, g->ch_iat, g->ch_tps, g->ch_map, g->ch_vbat, g->ch_kl15,
                               g->ch_tps2, g->ch_pps1, g->ch_pps2,
                               g->ch_lam[0], g->ch_lam[1], g->ch_ri[0], g->ch_ri[1], g->ch_knk, g->ch_hfm, g->ch_sw[0], g->ch_sw[1], g->ch_oilt, g->ch_oilp,
                               g->ch_nk[0], g->ch_nk[1], g->ch_kaus, g->ch_ecu, g->ch_baro };
    static const uint32_t base[2] = { QADC_A, QADC_B };
    for (int m = 0; m < 2; m++) {
        uint32_t q = base[m];
        int n = 0;
        WR(q + QACR1, 0);                        /* Abtastung anhalten */
        WR(q + QADCMCR, 0);
        WR(q + QACR0, 0x00B7);
        WR(q + QACR2, 0x007F);                   /* Queue 2 aus */
        for (int i = 0; i < AD_N; i++) {
            if ((ch[i] >> 7) != m) continue;
            WR(q + CCW + 2 * n, 0x00C0 | (ch[i] & 0x3F));
            a->reg[i] = q + RJURR + 2 * n;
            n++;
        }
        WR(q + CCW + 2 * n, 0x003F);             /* Ende */
        if (n) WR(q + QACR1, 0x1100);
    }
}

uint16_t adc_read(const adc_t *a, int i) { return RD(a->reg[i]) & 0x3FF; }
