# Änderungen

Motorfunktionen nur im Modell und im Emulator geprüft. **Version 21 bis 24 nicht benutzen:** Dort zählte die Luft des Leerlaufstellers zehnfach.

## Tuner: CAN-Belegung (02.01.2027)
Firmware unverändert (Version 33).
- Neu unter „Gerät“: „CAN-Belegung anzeigen“. Je Botschaft ein Raster aus Byte und Bit, dazu Umrechnung und Wertelisten. Nur Anzeige.
- Vorlage `6hp-bn2000` an ein Fahrzeuglog (335i, 6HP) angeglichen: 0x130 Byte 0 = 0x45 (beim Start 0x55, noch in keinem Log gesehen), 0x0A8 Byte 5 und 6 = 0x0F. Weiterhin an keinem Getriebe geprüft.
- Windows: Nach Strg+C fragt das Fenster nicht mehr „Batchvorgang abbrechen (J/N)?“, eine Taste schließt es.

**Tuner (English):** new “CAN layout” view under “Device” (bytes and bits per message, scaling, value lists). The `6hp-bn2000` preset now matches a vehicle log in 0x130 and 0x0A8. After Ctrl+C, Windows no longer asks to terminate the batch job.
- 0x43F (Automatik): die Ansicht zeigt jetzt auch die Felder laut ms4x.net, die die DME nicht liest (grau schraffiert), und die Werte für Gang und Momentenrücknahme.
- Flasher 8.3: ältere, ausgelieferte Versionen lassen sich wieder aufspielen (Wahl 4); nach einem unterbrochenen Update wird nicht neu ausgelesen; eine Datei mit MS45.2 wird nicht als BMW-Sicherung angenommen; Protokolle werden fortgeschrieben statt überschrieben. Update und Zurückstufen am Gerät auf dem Tisch geprüft, der Rest nur im Nachbau.
- Flasher 8.2: MS45.2 lässt sich direkt aktualisieren (Einstellungen werden gesichert und zurückgeladen); zeigt den Stand auf dem Gerät. Der Flasher 8.1 nimmt die BIN mit der Rückwärtsgang-Korrektur nicht an.
- Firmware: meldet zusätzlich ihren Ausgabestand (02.01.2027, 2). Die Build-Prüfung bricht ab, wenn Flasher und BIN nicht zusammenpassen.
- Firmware: Rückwärtsgang bei CAN11H-Getrieben (0x43F, Wert 7 = R laut ms4x.net) zählt nicht mehr als 7. Gang; bei gemeldetem R wird auch kein Gang aus Drehzahl und Geschwindigkeit geschätzt. Neue BIN, Version bleibt 33. Nur in der Nachbildung geprüft.

## Tuner-Korrektur (02.01.2027)
- Der M54B22 wird als 320i, 2,2 l angezeigt (bisher fälschlich 325i, 2,5 l) und steht im Assistenten zur Wahl, wenn eine passende Konfiguration vorliegt. Werte unverändert.
- English: the M54B22 is now labelled 320i, 2.2 l (was wrongly shown as 325i, 2.5 l).

## Flasher 8.1 (02.01.2027)
Firmware und Tuner unverändert (Version 33).
- Bedienung per Doppelklick: COM-Port und Zustand werden selbst erkannt, Menü für Auslesen, Aufspielen und Rückweg.
- Die passende Sicherung wird anhand der Seriennummer gefunden; eine fremde Sicherung wird vor dem Löschen abgelehnt.
- Schnelles Auslesen mit 125000 Baud: rund 5 statt 30 Minuten (`--langsam` erzwingt den alten Weg).
- Windows geht während des Vorgangs nicht in den Ruhezustand; ein Klick ins Fenster hält das Programm nicht mehr an.
- Am Steuergerät auf dem Tisch geprüft: Aufspielen, Rückweg, schnelles Lesen. Rettung nach Abbruch nur im Nachbau.

**Flasher 8.1 (English):** double-click menu, automatic COM port and backup detection, serial number check, about 5 instead of 30 minutes for a full read. Firmware and tuner unchanged. Tried on a bench ECU only.

## Version 33 (01.01.2027)
- Neu: [Flasher](flasher/README.md) zum Aufspielen und Zurückspielen per K-Line, ohne BDM.
- Erstmals auf einem Steuergerät am Tisch: Aufspielen, Start, Tuner-Verbindung und Rückweg zu BMW.
- ZF 8HP: 0x3F9 meldet die wirksame Drehzahlgrenze. Bisher stand dort fest 3550/min.
- ZF 8HP: Gang aus der Ganganzeige in 0x3FD (nur in D); ohne Anzeige wie bisher aus Turbinen- und Abtriebsdrehzahl, 0x0BA hat weiter Vorrang.
- Beides nach einer rekonstruierten DBC des Getriebesteuergeräts, nicht am Getriebe geprüft. Wer eine eigene 8HP-Einstellung weiterverwendet, setzt die Vorlage `8hp` neu.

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
