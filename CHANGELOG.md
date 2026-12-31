# Änderungen

Alles nur im Modell und im Emulator geprüft. **Version 21 bis 24 nicht benutzen:** Dort zählte die Luft des Leerlaufstellers zehnfach.

## Version 29 (31.12.2026)
- Lambdabaustein CJ125 statt CJ120 wählbar, nur für die LSU 4.2. Falsche Auswahl wird an der Kennung erkannt, die Sonde bleibt dann aus.
- Öffentliche Fassung: Kennlinien für Temperaturfühler, Luftmasse, Lambda, Umgebungsdruck und E-Gas-Regler sind aus Datenblättern gerechnet oder eigene Vorschlagswerte. Diagnosekennungen sind Platzhalter.

## Version 28
- Zweites Verfahren für den Klopf-Grundpegel, Erkennung schneller Wechsel je Zündung, vorbeugende Zündrücknahme beim Gasstoß.
- Oktanfaktor startet einstellbar und lässt sich nach dem Tanken oder von Hand zurücksetzen.

## Version 27
- Klopfschwelle als Kennfeld, Korrektur je Zylinder, Messfenster über der Drehzahl, feine Adaption, lernender Oktanfaktor.

## Version 26
- 8 und 12 Zylinder (experimentell), Zwischengas über CAN für ZF 6HP (BN2000) und VW DSG DQ250.

## Version 25
- Rev-Match (Zwischengas beim Runterschalten), Luft des Leerlaufstellers im Saugrohrmodell berichtigt.
