/* Wie app.c, aber fuer die Bauvariante ohne Seriensoftware (standalone.ld): kein Lader, der
 * geflashte Stand von .ram liegt nicht mehr an einer festen Adresse, sondern dort, wo der
 * Linker ihn hinlegt (__ram_src). Sonst unveraendert. Author: DanielF1978 */
#include "../hw/fw.h"
#include "../hw/kline.h"
#include "mu.h"
#define SWSR (*(volatile uint16_t *)0x2FC00E)
#define MU_PERIOD (40 * TICKS_PER_MS)

extern cfg_t calibration;       /* liegt im RAM und ist ueber die K-Line verstellbar */
extern const uint8_t __ram_src[], __ram_dst[];
static fw_t fw;
static mu_t mu;
static kline_t kl;
static uint8_t restarts;

static void watchdog(void) { SWSR = 0x556C; SWSR = 0xAA39; }
void spi_idle(void) { fw_atem(); }       /* beim Warten auf die QSPI Zahnflanken abholen */

/* Neustart ueber den Watchdog: er wird nicht mehr bedient, der Baustein beginnt nach hoechstens 100 ms von vorn */
void kl_reset(void) { for (;;) ; }

/* Programmiermodus im Bootbereich, derselbe Weg wie im Original (0xFFF03498): der Zielcode setzt MSR, Stack und
 * Zeiger selbst neu und kehrt nicht zurueck. Er steht im unveraenderten Bootbereich des eigenen Dumps. */
extern void lader_start(void);
void kl_lader(void)
{
    watchdog();
    *(volatile uint32_t *)0x2FC104 &= ~0x00100000u;
    lader_start();
    __builtin_unreachable();
}

void app_main(void)
{
    watchdog();
    spi_init();
    /* geflashter Stand: dieselbe Stelle im Abbild wie .ram, nur im Flash statt im RAM */
    const cfg_t *ref = (const cfg_t *)(__ram_src + ((const uint8_t *)&calibration - __ram_dst));
    kl_init(&kl, &calibration, ref);         /* laedt Gespeichertes, vor allem anderen */
    watchdog();
    mu_init(&mu, 0, 0);
    fw_init(&fw, &calibration);
    fw.poll = kl_rx; fw.poll_arg = &kl;
    uint32_t next = fw.now + TICKS_PER_MS, t_poll = 0;
    int poll = 0;
    for (;;) {
        watchdog();
        fw_step(&fw);
        kl_step(&kl, &fw, fw.now);
        fw_service(&fw);
        if (poll && (int32_t)(fw.now - t_poll) >= 0) { mu_poll(&mu); poll = 0; }
        if ((int32_t)(fw.now - next) >= 0) {
            next += MU_PERIOD;
            poll = mu_begin(&mu);
            t_poll = fw.now + TICKS_PER_MS;
            fw.inhibit = mu.mu_disable || kl.neustart == 2;
            if (mu.fault) {              /* Original: Reset. Hier: Protokoll neu beginnen */
                uint8_t code = mu.fault;
                if (restarts < 7) restarts++;
                mu_init(&mu, code, restarts);
                poll = 0;
            }
        }
    }
}
