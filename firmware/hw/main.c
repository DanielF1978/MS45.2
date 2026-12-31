/* Nur zum Uebersetzen und Groessenpruefen der Hardwareschicht. Der lauffaehige Einstieg
 * steht in ../flash/app.c. */
#include "fw.h"
static fw_t fw;
extern cfg_t calibration;
void fw_main(void)
{
    fw_init(&fw, &calibration);
    for (;;) fw_step(&fw);
}
cfg_t calibration;
