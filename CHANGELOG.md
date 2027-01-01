# Änderungen

Alles nur im Modell und im Emulator geprüft. **Version 21 bis 24 nicht benutzen:** Dort zählte die Luft des Leerlaufstellers zehnfach.

## Version 32 (01.01.2027)
- Aus dem Release-Kandidaten 30 übernommen (dieser wurde nie freigegeben): Hardwareumfang auf die serienmäßige MS45.1 begrenzt (Breitband nur CJ120, CJ125 entfernt), nicht unterstützte Lambdaquellen werden abgelehnt, alter Quellwert 4 schaltet keine Heizung ein, reproduzierbarer Release-Ablauf mit SHA-256-Prüfsummen.
- Protokollversion 32, passend neu gebaute Firmware und Tuner erforderlich.
- Zwischengas über CAN: zusätzliche Grenze nach Drehzahl. Die 8HP-Vorlage trägt die Serienwerte von BMW ein (50 Nm bis 2000/min, fallend auf 10 Nm bei 6000/min).

## Version 31 (01.01.2027)
- ZF 8HP: Momentenanforderung beim Schalten (0x0B0) mit schnellem Wert für die Zündung und langsamem Wert für den Luftpfad, Zwischengas beim Runterschalten, Gang aus Turbinen- und Abtriebsdrehzahl (0x1AF).
- Neues Kennfeld für den spätesten Zündwinkel beim Momenteneingriff. Reicht die Zündung nicht, lässt sich wahlweise die Einspritzung ausblenden.

## Version 30
- Acht Vorwärtsgänge: Drehzahlen je km/h, Ladedruck je Gang, Drehzahlgrenzen und Tempomat auch im 7. und 8. Gang.

## Version 29 (31.12.2026)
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
