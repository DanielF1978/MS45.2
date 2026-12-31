/* E-Gas: Regler und Ueberwachung. Endstufe der MS45.1: PWM MPWMSM2, Richtung
 * MPWMSM3 (Portausgang), Freigabe MPIO-Bit 0x1000 (high = frei, aus dem Code abgeleitet).
 * Nicht an Hardware. Ersetzt NICHT das Sicherheitskonzept von BMW. */
#ifndef ETC_H
#define ETC_H
#include "../engine.h"
#include "tpu.h"

#define ETC_PWM    0x306010u
#define ETC_DIRSCR 0x30601Eu
#define BLS_SCR    0x30607Eu          /* Bremslichtschalter: Pinpegel Bit 0x8000 (MPWMSM15) */
#define ETC_ENABLE 0x1000u
#define ETC_HZ     600u

#define ETC_F_PEDAL 0x01              /* Pedalgeber: Gas = 0, Leerlauf bleibt */
#define ETC_F_TPS   0x02              /* Klappenpotis: Endstufe aus */
#define ETC_F_TRACK 0x04              /* Klappe folgt nicht: Endstufe aus */
#define ETC_F_CFG   0x08              /* Einstellungen unbrauchbar: Endstufe aus */
#define ETC_F_WACHE 0x10              /* mehr Moment als vom Fahrer verlangt (fahr.c): Endstufe aus */
#define ETC_F_OFF   (ETC_F_TPS | ETC_F_TRACK | ETC_F_CFG | ETC_F_WACHE)

typedef struct {
    uint8_t  fault, active, brake, div;
    uint16_t pedal, pos, target;      /* 0,1 % */
    int16_t  duty, e_old;             /* 0,1 %, positiv = oeffnen */
    int32_t  integ;                   /* 0,1 % Tastgrad */
    uint16_t raw[4];                  /* TPS1, TPS2, Pedal1, Pedal2 */
    uint16_t t_pps, t_tps, t_track, t_open, t_sat, t_stop, t_bad;
    uint16_t per;
    uint16_t blip;                    /* Zwischengas: Mindestklappe 0,1 % */
    /* von fahr.c */
    uint8_t  wache, lern;             /* Ueberwachung hat angeschlagen; 1 = Klappe zudruecken, 2 = stromlos */
    uint16_t gra, pmax, wunsch;       /* 0,1 %: Pedalwert des Tempomaten, Obergrenze; wirksamer Fahrerwunsch */
    int16_t  mf;                      /* 0,1 % Klappe aus der Momentenfuehrung, -1 = Pedalkennlinie */
    int16_t  null[2];                 /* gelernte Abweichung der Klappenpotis */
} etc_t;

void etc_init(etc_t *c, const cfg_t *g);
/* jede Millisekunde; run = Zuendung ein und MU gibt frei; idle = Leerlaufregler 0..1000 */
void etc_1ms(etc_t *c, const cfg_t *g, const uint16_t raw[4], uint16_t vbat_mv, int key, int run, unsigned idle);
#endif
