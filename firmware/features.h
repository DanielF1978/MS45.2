/* Bausteine, die sich beim Bauen abwaehlen lassen, um Flash zu sparen. Jeder Baustein bleibt in cfg_t
 * vorhanden (gleiche Kalibrierdatei fuer jeden Bau), nur der Code fehlt, wenn abgewaehlt. Lauffaehigkeit
 * bleibt unberuehrt: ein abgewaehlter Baustein tut so, als waere er in der Kalibrierung ausgeschaltet.
 * Abwaehlen ueber die Umgebungsvariable FEAT beim Bauen, z. B.: FEAT="-DFEAT_MFL=0 -DFEAT_BSD_GEN=0" sh flash/build.sh
 * Sinnvoll fuer andere MS45-Fahrzeuge, die einen Baustein nicht verbaut haben: der Code dafuer kostet dann
 * keinen Platz. Author: DanielF1978 */
#ifndef FEATURES_H
#define FEATURES_H

#ifndef FEAT_BSD_GEN
#define FEAT_BSD_GEN 1      /* Lichtmaschine ueber BSD (X60003-19) */
#endif
#ifndef FEAT_MFL
#define FEAT_MFL 1          /* Tempomattasten am Lenkrad (TPU_B 8) */
#endif
#ifndef FEAT_OIL_LEVEL
#define FEAT_OIL_LEVEL 1    /* Oelstandsgeber (X60003-50) */
#endif
#ifndef FEAT_ENDST_DIAG
#define FEAT_ENDST_DIAG 1   /* Rueckmeldung der Schaltendstufenbausteine (Kurzschluss, offen) */
#endif
#ifndef FEAT_BMW_DIAG
#define FEAT_BMW_DIAG 0     /* K-Line: Baudumschaltung (SID 10), frei waehlbare Messwertliste (SID 2C/21 F0,
                             * wie beim Original), OBD-Dienste 05 und 06. Standardmaessig aus: kostet rund
                             * 1,8 KB, zu viel fuer die Doppelstart-Variante (900 Byte frei); mit FEAT=
                             * "-DFEAT_BMW_DIAG=1" dazunehmen. Bei der Bauvariante ohne Seriensoftware ist
                             * der Baustein an (siehe standalone_build.sh), dort reicht der Platz leicht. */
#endif
#ifndef FEAT_KSP
#define FEAT_KSP 0          /* Kennfeldspeicher im externen Flash statt im EEPROM; nur ohne Seriensoftware */
#endif

#endif
