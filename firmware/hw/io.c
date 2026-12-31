#include "io.h"
#include "../features.h"

void fw_atem(void);            /* fw.c: zwischendurch Zahnflanken abholen */

/* Telegramme der Endstufenbausteine, durch Analyse ermittelt. Zwei
 * Bausteine in Reihe: erstes Byte fuer Kanal 16..31, zweites fuer Kanal 0..15. */
static const uint8_t atic_start[8][2] = {
    {0xB0,0xB0}, {0xD6,0xDA}, {0xCA,0xCA}, {0xEA,0xEA}, {0xFC,0xF0}, {0x14,0x10}, {0xA0,0xA0}, {0x70,0x70} };

IN_FLASH static void atic_cycle(io_t *io)
{   /* Schritt 0..3: Ausgaenge je 4 Bit, danach die uebrigen Rahmen der Serie */
    uint8_t t[4] = {0xA0,0xA0,0xA0,0xA0};
    uint32_t outs = io->o.spi;
    int s = io->step, n = 2;
    if (s < 4) {
        t[0] = (uint8_t)((0x20 + 16 * s) | ((outs >> (16 + 4 * s)) & 15));
        t[1] = (uint8_t)((0x20 + 16 * s) | ((outs >> (4 * s)) & 15));
    } else if (s == 5) t[0] = t[1] = 0x60;
    else if (s == 6) t[0] = t[1] = 0x90;
    else if (s == 7) { t[0] = t[1] = 0xAA; n = 4; }
    uint8_t r[4];
    atic_xfer(t, r, n);
#if !FEAT_ENDST_DIAG
    (void)r;
#else
    if (s >= 1 && s <= 4) {
        /* Antwort auf den vorigen Rahmen: je Endstufe 2 Bit, 11 = in Ordnung (00 Masseschluss, 01 offen, 10 Ueberlast).
         * Kanaele 9 11 13 15, dann 8 10 12 14, 1 3 5 7, 0 2 4 6; erstes Byte = Baustein mit 16..31 */
        static const uint8_t ab[4] = { 9, 8, 1, 0 };
        uint32_t schlecht = 0;
        for (int c = 0; c < 2; c++)
            for (int p = 0; p < 4; p++) if ((r[c] >> 2 * p & 3) != 3) schlecht |= 1u << ((c ? 0 : 16) + ab[s - 1] + 2 * p);
        io->es_kand &= schlecht | ~(0x00550055u << ab[s - 1]);
    } else if (s == 7) {
        io->es_ok = r[2] == 0xAA && r[3] == 0xAA;            /* das zuerst Gesendete kommt durch beide Bausteine zurueck */
        if (!io->es_ok) io->es_kand = 0;
        if (!(++io->es_n & 31)) { io->es_fehl = io->es_kand; io->es_kand = ~0u; }     /* 0,26 s durchgehend */
    }
#endif
    io->step = (s + 1) & 7;
}

static void mpio(uint16_t set, uint16_t clear) { WR(MPIO_DR, (RD(MPIO_DR) | set) & ~clear); }

IN_FLASH void io_init(io_t *io, const cfg_t *g)
{
    mpio(MPIO_MREL | MPIO_STARTER, 0);                       /* erst Pegel "aus", dann Ausgang */
    WR(MPIO_DDR, RD(MPIO_DDR) | MPIO_MREL | MPIO_STARTER);
    out_init(&io->o, g);
    out_setup(&io->o, OUT_X4_10, g->fp_freq_hz);             /* Pumpenrelais immer definiert aus */
    func_init(&io->f, &io->o, g);
    for (int i = 0; i < 8; i++) atic_xfer(atic_start[i], 0, 2);
    for (int i = 0; i < 8; i++) atic_cycle(io);              /* alle Ausgaenge aus */
}

void io_fast(io_t *io, uint32_t now) { out_fast(&io->o, now); }

IN_FLASH void io_1ms(io_t *io, const cfg_t *g, const engine_t *e, const sensors_t *s, uint16_t kl15_mv,
            uint8_t fault_map, uint8_t fault_clt, int inhibit, uint32_t now)
{
    /* Zuendschloss (Klemme 15) mit Entprellung */
    if (!io->on) {
        io->t_key = kl15_mv > KL15_ON_MV ? io->t_key + 1 : 0;
        if (io->t_key >= 20) { io->on = 1; io->t_key = 0; io->prime = g->fp_prime_ms; }
    } else {
        io->t_key = kl15_mv < KL15_OFF_MV ? io->t_key + 1 : 0;
        if (io->t_key >= 200) { io->on = 0; io->t_key = 0; io->prime = 0; io->t_hold = MREL_HOLD_MS; }
    }
    /* Hauptrelais: ein mit der Zuendung, aus erst mit Nachlauf */
    int rel = io->on;
    if (!io->on && io->relay && (io->t_hold || io->halten)) { if (io->t_hold) io->t_hold--; rel = 1; }
    if (rel != io->relay) { if (rel) mpio(0, MPIO_MREL); else mpio(MPIO_MREL, 0); io->relay = rel; }
    int st = io->anlasser && io->on && !inhibit;
    if (st == ((RD(MPIO_DR) & MPIO_STARTER) != 0)) { if (st) mpio(0, MPIO_STARTER); else mpio(MPIO_STARTER, 0); }
    /* Pumpe: Vorlauf nach Zuendung ein, danach nur bei drehendem Motor */
    int run = io->on && !inhibit;
    int p = run && (io->prime || e->fuel_pump);
    int d = !p ? 0 : !g->fp_pwm || io->prime ? 100 : curve_get(&g->fp_duty, (int16_t)s->map_kpa);
    d = d < 0 ? 0 : d > 100 ? 100 : d;
    out_set(&io->o, io->f.pump, d * 10, now);
    io->pump = p;
    io->duty = io->f.pump ? io->o.duty[io->f.pump] / 10 : 0;
    if (io->prime) io->prime--;
    func_1ms(&io->f, &io->o, g, e, s, fault_map, fault_clt, run, now);
    fw_atem();
    atic_cycle(io);                                          /* ein Rahmen je ms, alle 8 ms komplett */
}
