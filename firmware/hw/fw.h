/* Verbindet den Motorsteuer-Kern mit der TPU. Abfrageschleife ohne Interrupts. */
#ifndef FW_H
#define FW_H
#include "../engine.h"
#include "tpu.h"
#include "adc.h"
#include "io.h"
#include "etc.h"
#include "lambda.h"
#include "knock.h"
#include "can.h"
#include "protect.h"
#include "nk.h"
#include "gpo.h"
#include "serie.h"
#include "bus.h"
#include "revmatch.h"

/* Pinbelegung wie im BMW-Treiber: Kurbel TPU_A Kanal 13, Einspritzung TPU_A 0..5,
 * Zuendung TPU_B 0..5 (logisch 0x10..0x15). Welcher Zylinder auf welchem Kanal liegt, steht in cfg_t. */
#define CRANK_CH     13
#define NOUT         (2 * MAXCYL)      /* 0..5 Zuendung, 6..11 Einspritzung je Zylinder */

#define HORIZON 0x6000      /* so weit (9,8 ms) wird hoechstens im Voraus programmiert */
#define NEAR    40          /* 16 us: kurz vor dem Ende wird ein Puls nicht mehr angefasst */

enum { O_LOW, O_ON };       /* aus / Puls laeuft */
typedef struct {
    uint8_t  ign, cyl, ch, st;
    uint32_t t_on, prog;               /* Beginn und in der Hardware programmiertes Ende */
    uint32_t k_on, target;             /* zu welchem Puls des Kerns das gehoert */
    uint32_t shift, done_off;          /* Verspaetung gegen den Plan; bis wohin erledigt (Planzeit) */
} out_t;

typedef struct fw_s {
    engine_t  e;
    sensors_t s;
    out_t     o[NOUT];
    adc_t     adc;
    io_t      io;
    etc_t     etc;
    lambda_t  lam;
    knock_t   knk;
    uint16_t  kl15_mv;
    can_t     can;
    uint8_t   sw_t[NSWG];       /* Entprellzeit der Schalter, 2 ms */
    uint8_t   takt;               /* 1-ms-Takte 0..39: teilt die langsamen Aufgaben auf */
    uint16_t  hfm_raw, maf_q32;        /* letzter Rohwert; Luftmasse in 1/32 kg/h, ueber ein Segment gemittelt */
    uint32_t  hfm_sum;
    uint16_t  hfm_n, hfm_bad, hfm_dead;
    struct { int32_t p, pa, fa; uint32_t t; uint16_t kgh; uint8_t druck; } sm;      /* Saugrohr: Druck 1/16 hPa; Faktoren 1.0 = 1 << 18; Zylinderluft 1/32 kg/h */
    uint8_t   hfm_fail;                /* bis Zuendung aus gespeichert */
    uint8_t   fault;                   /* Bit je Fuehler: Messwert unplausibel */
    uint16_t  filt[AD_N];              /* gefilterte Rohwerte * 8 */
    uint32_t  now, next_ms;
    uint16_t  cam_mask;               /* eingerichtete Nockeneingaenge, Bit = Kanal */
    uint16_t  last16, off_b;
    uint16_t  an;                      /* Bit je Ausgang o[]: Puls in der Hardware laeuft */
    uint32_t  late;                    /* verpasste Pulse */
    uint8_t   inhibit, held;           /* inhibit = 1: alle Ausgaenge aus (MU verlangt es) */
    void    (*poll)(void *);           /* K-Line-Empfang zwischen den 1-ms-Aufgaben abholen */
    void     *poll_arg;
    prot_t    prot;
    nk_t      nk;
    gpo_t     gpo[NGPO];
    uint8_t   gpo_div;
    serie_t   sf;                      /* Serienfunktionen (serie.c, fahr.c, diag.c) */
    bus_t     bus;                     /* BSD, Lenkradtasten, Oelstand (bus.c) */
    uint8_t   fq_ch;                   /* Frequenzeingang, 0 = keiner */
    revm_t    rm;                      /* Rev-Match (revmatch.c) */
} fw_t;

/* can.c: Groesse CH_... in festen Einheiten; Rueckgabe 0 = gerade nicht verwendbar oder nur fuer den CAN gedacht */
int fw_wert(const fw_t *f, unsigned ch, int32_t *x);
void can_1ms(fw_t *f);
void saugrohr(fw_t *f);        /* saugrohr.c, je ms nach dem HFM */
void nk_init(fw_t *f);         /* nk.c (Flash) */
void nk_10ms(fw_t *f);
void gpo_init(fw_t *f);        /* gpo.c (Flash): freie Ausgaenge, Drehzahlmesser */
void gpo_1ms(fw_t *f);         /* rechnet alle 10 ms */
void prot_5ms(fw_t *f);        /* protect.c (Flash) */
void dt_set(fw_t *f, int n, int an);          /* Fehler melden oder zuruecknehmen */
int16_t ntc_get(const ntc_t *c, uint16_t x);
void fw_init(fw_t *f, const cfg_t *cfg);
void fw_service(fw_t *f);            /* nur Zahnflanken und Ausgaenge */
int  fw_flanke(void);                /* steht eine Flanke an, die fw_atem abholen wuerde? */
void fw_atem(void);                  /* fw_pause fuer Module ohne fw_t; vor dem ersten fw_step wirkungslos */
void fw_pause(void *f);              /* dasselbe und K-Line-Empfang; aus Wartestellen aufrufen */
void fw_step(fw_t *f);
#endif
