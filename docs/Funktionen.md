# Funktionen der Version 32

[← Startseite](../README.md) · [Für BMW](BMW.md) · [Anderer Motor](Frei.md)

Alles nur im Modell oder Emulator geprüft. Die meisten Zusatzfunktionen sind ab Werk aus und werden einzeln eingeschaltet, Reihenfolge in der [Anleitung](Anleitung.html).

<details open>
<summary><b>Motor, Zündung und Einspritzung</b></summary>

- 1 bis 6 Zylinder mit eigenem Zünd- und Einspritzausgang, dazu 8 und 12 Zylinder mit zwei Zylindern je Ausgang (experimentell)
- Zündfolgen mit Beispielmotoren zur Auswahl, dazu freie Eingabe von Zündfolge und Zündabständen
- Geberräder 12-1, 24-1, 36-1, 36-2 und 60-2 geprüft, andere mit einer Lücke einstellbar
- Sequentiell mit Nockengeber, ohne ihn Wasted Spark
- Zwei Zündkennfelder 20 × 16, Füllungskennfelder 12 × 12, Lambda-Sollwert 8 × 8
- Einspritzmenge aus Düsendurchfluss, Kraftstoffdruck, Kraftstoffsorte und Wunsch-Lambda
- Anlassen, Warmlauf, Nachstart, Beschleunigungsanreicherung oder Wandfilmmodell
- Schubabschaltung mit Verzögerung und Anfettung danach
- Ladezeit und Düsentotzeit über Batteriespannung
- Menge und Zündwinkel je Zylinder trimmbar, Mehrfachzündung bei niedriger Drehzahl
- Drehzahlgrenze über Kraftstoff, Zündung oder beides, hart oder weich, bei kaltem Motor und je Gang (1. bis 8.)
- Fester Zündwinkel zum Abblitzen

</details>

<details>
<summary><b>Last und Sensoren</b></summary>

- Luftmassenmesser, MAP-Sensor (Speed Density) oder Alpha-N
- Zweite Lastquelle über der Drehzahl beimischbar, Ersatz bei Ausfall
- Saugrohrmodell mit laufendem Abgleich auf den Luftmassenmesser
- Kennlinien für fünf Bosch HFM5 nach Datenblatt, eigene Kennlinie möglich
- Höhenkorrektur über den Umgebungsdruck
- Frequenzeingang für Ethanolsensor oder Geschwindigkeit

</details>

<details>
<summary><b>VANOS, Lambda und Klopfen</b></summary>

- VANOS für Einlass und Auslass, Ruhelage wird nach jedem Start gelernt
- Zwei Breitbandsonden (Bosch LSU 4.2) mit Heizung und Regelung je Bank, über den serienmäßigen CJ120. Keine LSU 4.9, sie würde überhitzen
- Prüfung der Bausteinkennung: Bei falscher Auswahl bleibt die Sonde aus
- Alternativ fertiger Breitbandregler, Sprungsonde oder Lambda über CAN
- Nachkatsonden mit begrenzter Korrektur
- Test auf vertauschte Lambdasonden
- Klopfregelung mit Schwellenkennfeld, Messfenster über der Drehzahl und zwei Verfahren für den Grundpegel, je Zylinder mit Nockengeber, sonst je Zylinderpaar
- Vorbeugende Zündrücknahme beim Gasstoß
- Oktanfaktor zwischen 91- und 98-Oktan-Kennfeld, lernend, nach dem Tanken oder von Hand zurücksetzbar
- Gemisch- und Leerlaufadaption, Klopfadaption grob oder fein mit Lernwert je Zylinder

</details>

<details>
<summary><b>E-Gas, Moment und Rev-Match</b></summary>

- Lageregler mit zwei Pedalgebern und zwei Klappenpotis, Notlauf und Bremsvorrang
- Rev-Match: Zwischengas beim Runterschalten, ausgelöst durch Bremse oder Pedaltipp, auch nur mitlesend
- Momentenmodell aus der Luftmasse, momentengeführte Laststeuerung
- Momentenüberwachung im selben Prozessor. Sie ersetzt das Sicherheitskonzept der Serie nicht
- Tempomat und Höchstgeschwindigkeit

</details>

<details>
<summary><b>Leerlauf und Fahrbarkeit</b></summary>

- Leerlauf gesteuert oder geregelt, mit PWM-Steller, Schrittmotor oder über das E-Gas
- Anhebung für Klima, schwache Batterie, Fahrstufe ¹ und Katheizen
- Anfahrhilfe bei getretener Kupplung
- Zündwinkelregler, Momentenreserve und Schubluft
- Antiruckel und Lastschlagdämpfung

</details>

<details>
<summary><b>Sport, Ladedruck und Flex Fuel</b></summary>

- Launch Control, Flatshift und Pit Limiter
- Traktionskontrolle über vier Raddrehzahlen vom CAN
- Anti-Lag mit Zeit- und Temperaturgrenzen
- Umschaltung auf zweites Zündkennfeld mit eigener Drehzahlgrenze und eigenem Ladedruck
- Ladedruckregelung mit Vorsteuerung, Sollwert je Gang (1. bis 8.) und Überdruckabschaltung
- Flex Fuel: Menge, Zündung, Start, Warmlauf und Ladedruck nach Ethanolanteil
- Gangerkennung und Schaltlampe

</details>

<details>
<summary><b>CAN und Getriebe</b></summary>

- Zwei CAN-Busse, 125 bis 1000 kbit/s, 11- und 29-Bit-Kennungen, Zähler und Prüfsummen
- Vorlage für das E46-Kombi, Drehzahl- und Öltemperaturleuchten des M3-Kombis ¹
- Momenteneingriff: GM 5L40E, ZF 5HP, ZF 6HP, BMW SSG
- Zwischengas auf Anforderung des Getriebes: SSG, 5HP mit SMG-Simulation, 6HP (BN2000), 8HP, VW DSG DQ250 (PQ35/PQ46), mit Grenze nach Drehzahl
- ZF 8HP (unerprobt): Momenteneingriff mit Zündwinkel-Kennfeld, Einspritzausblendung oder Luftpfad, Gang aus den Getriebedrehzahlen
- DKG bisher nur Anzeige; dem 8HP fehlen noch Botschaften, ohne die es vermutlich keinen Gang einlegt

</details>

<details>
<summary><b>Nebenaggregate der Serie</b></summary>

- Anlasser mit Startautomatik, Klimakompressor, Lüfter mit Nachlauf, Kühlerluftklappe, E-Box-Lüfter
- Tankentlüftung, Sekundärluft, Katheizen, E-Thermostat
- Kraftstoffpumpe über Relais oder PWM
- Lichtmaschine über BSD, Ölstandsgeber, Lenkradtasten, Drehzahlmesser
- Eigene Startfreigabe über Schalter oder CAN. Die EWS ist bewusst nicht nachgebaut

</details>

<details>
<summary><b>Freie Ein- und Ausgänge</b></summary>

- Sechs frei programmierbare Ausgänge mit Bedingungen, Hysterese, Verzögerung und PWM
- Auf Wunsch mit Wirkung auf Zündwinkel und Menge, zum Beispiel für Wassereinspritzung
- Drei weitere Schaltausgänge für Abgasklappe oder Schaltsaugrohr
- 14 Schalterfunktionen, je über Pin, Analogeingang, Lenkradtaste oder CAN

</details>

<details>
<summary><b>Motorschutz und Diagnose</b></summary>

- Magerabschaltung, Öldruck- und Öltemperaturschutz, Rücknahme bei heißer Ansaugluft
- Abgastemperaturmodell mit Anfettung zum Bauteilschutz
- Aussetzererkennung je Zylinder, mit Schlechtwegerkennung und Pause bei leerem Tank
- Katalysatorprüfung und Plausibilitätsprüfungen für Sensoren, Schalter, CAN und Endstufen
- Fehlerspeicher mit 49 Fehlercodes, Motorkontrollleuchte mit Fahrzyklen
- OBD über K-Line: Dienste 01 bis 07 und 09 mit Fahrgestellnummer
- Stellgliedtest bei stehendem Motor

</details>

<details>
<summary><b>Speichern und Daten</b></summary>

- Ganze Motorkonfigurationen laden und speichern, eigene Motoren als Vorlage merken
- Speicher im Flash mit Platz für 35 Stände nacheinander. Bricht das Speichern ab, gilt der vorige
- Prüfung jeder Datei auf Version, Länge und Grenzen vor dem Schreiben
- Live-Werte und Verstellen im Betrieb über K-Line
- Log-Datei für TunerPro, dort noch nicht ausprobiert

</details>

<sub>¹ Eingebaut, aber noch ohne eigenen Test.</sub>

## Noch offen

- Kaltstart und alle Schwellen der Diagnosen am Motor abstimmen
- Alles an echter Hardware
