<p align="center"><img src="assets/evolution.svg" alt="MS45.2: die Evolution der MS45.1" width="100%"></p>

<p align="center"><b>Deutsch</b> · <a href="README.en.md">English</a> · <a href="index.html">Wiki (HTML-Quelle)</a></p>

<p align="center">
<b>Eigene Firmware und eigener Tuner für die Siemens MS45.1.</b><br>
Vom BMW M54 bis zum Einzylinder, auf einem gebrauchten Seriensteuergerät.
</p>

<p align="center">
<a href="#tuner">Tuner</a> · <a href="#funktionen">Funktionen</a> · <a href="#stand">Stand</a> · <a href="#ausprobieren">Ausprobieren</a> · <a href="#zwei-wege">Zwei Wege</a> · <a href="#fahrplan">Fahrplan</a> · <a href="#mitarbeiten">Mitarbeiten</a>
</p>

<p align="center"><img src="assets/zahlen.svg" alt="Version 33 in Zahlen: 1 bis 12 Zylinder, 521 Einstellungen, 154 Messwerte, 27 Zündfolgen, 49 Fehlercodes, 1232 bestandene Einzelprüfungen" width="100%"></p>

> [!WARNING]
> **Entwicklungsstand.** Aufspielen per K-Line, Tuner-Verbindung und Rückweg sind auf einem Steuergerät am Tisch geprüft. Alles, was den Motor steuert, ist nur im Rechenmodell und im Emulator geprüft und noch nie an einem Motor oder im Fahrzeug gelaufen. Nicht für den Straßenverkehr. Bitte zuerst [Haftung und Einsatz](HAFTUNG.md) lesen.

## Was ist MS45.2?

> **Quellstand 33 – Vorabversion, am Steuergerät nur auf dem Tisch erprobt, ohne Motor.** [Download und Prüfsummen](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1). Screenshots und einige Prüfwerte stammen von Version 29.

Die MS45.1 aus dem E46 bringt mit, was ein freies Steuergerät braucht: 32-Bit-Prozessor, je sechs Zünd- und Einspritzendstufen, Breitbandsonden, Klopfbaustein, E-Gas und zwei CAN-Busse. **MS45.2** ersetzt das BMW-Programm durch eine eigene, in C geschriebene Firmware. Eingestellt wird sie mit einem eigenen Programm am PC, ohne Programmierkenntnisse.

MS45.2 ist ein Projektname, keine Bezeichnung von BMW oder Siemens. Projektumfang: unveränderte MS45.1-Hardware mit serienmäßigen CJ120-Breitbandbausteinen. Der Quellcode steht unter einer nichtkommerziellen Lizenz.

### Neu in Version 30 bis 33

| Version | Neu |
|---|---|
| **33** | 8HP: das Getriebe erhält die echte Drehzahlgrenze; der Gang kommt aus der Ganganzeige des Getriebes |
| **32** | Zwischengas über CAN zusätzlich nach Drehzahl begrenzbar; die 8HP-Vorlage trägt die Serienwerte von BMW ein |
| **31** | Momenteneingriff für ZF 8HP: beim Hochschalten Zündung nach Kennfeld, Rest Einspritzausblendung oder Luftpfad; beim Runterschalten Zwischengas; Gangerkennung aus den Getriebedrehzahlen |
| **30** | 8 Gänge: Ladedruck, Drehzahlgrenze und Rev-Match bis zum 8. Gang, Tempomat in 7 und 8 getestet |

Nur im Modell geprüft. Der Luftpfad braucht die momentengeführte Laststeuerung (`mf_on`); dem 8HP fehlen noch weitere Botschaften. Einzelheiten: [Änderungen](CHANGELOG.md), [8HP](docs/BMW.md).

## Tuner

<p align="center"><img src="assets/tuner-3d.png" alt="MS45.2 Tuner mit Zündkennfeld in 3D, Messwerten und Graph-Log" width="100%"></p>

<table>
<tr>
<td width="50%"><img src="assets/tuner-assistent.png" alt="Assistent Motor einrichten mit Auswahl der Zündfolge"></td>
<td width="50%"><img src="assets/tuner-checkliste.png" alt="Checkliste vor dem ersten Start"></td>
</tr>
<tr>
<td><b>Assistent „Motor einrichten“</b><br>In 7 Schritten zur Grundkonfiguration, auch für eigene Motoren.</td>
<td><b>Checkliste vor dem ersten Start</b><br>Was gemessen sein muss, bevor Spulen und Düsen angeschlossen werden.</td>
</tr>
</table>

- **Drei Level:** Anfänger, Pro und Experte zeigen 111, 300 oder alle 521 Einstellungen.
- **Erklärt sich selbst:** Zu jeder Einstellung gibt es Hilfe, zulässige Grenzen und die Herkunft des Werts.
- **Deutsch und Englisch,** jederzeit umschaltbar.
- **Kennfelder** als Tabelle und in 3D, Graph-Log, CSV-Export, Rückgängig, Autotune.
- **Windows-Paket ohne Installation,** mit Demomodus ohne Steuergerät.

## Funktionen

<table>
<tr><td width="50%"><b>1 bis 6, 8 und 12 Zylinder</b><br>Bis 6 mit eigener Zündung und Einspritzung je Zylinder. 8 und 12 experimentell, zwei Zylinder je Ausgang. 27 Zündfolgen, auch V2 oder Crossplane</td><td width="50%"><b>Luftmasse, MAP oder Alpha-N</b><br>umschaltbar und mischbar, 5 Bosch-Luftmassenmesser hinterlegt</td></tr>
<tr><td width="50%"><b>Doppel-VANOS</b><br>Einlass und Auslass mit eigenem Sollkennfeld</td><td width="50%"><b>E-Gas und Rev-Match</b><br>Zwischengas beim Runterschalten, Tempomat, Momentenführung</td></tr>
<tr><td width="50%"><b>Lambda und Klopfen</b><br>zwei Breitbandsonden, Klopfregelung je Zylinder, lernender Oktanfaktor</td><td width="50%"><b>Ladedruck und Flex Fuel</b><br>Regelung je Gang bis 8, Ethanolanteil per Sensor</td></tr>
<tr><td width="50%"><b>Launch, Flatshift, Traktion</b><br>dazu Pit Limiter, Anti-Lag und zweites Zündkennfeld</td><td width="50%"><b>CAN, frei belegbar</b><br>zwei Busse, 16 Botschaften, 72 Signale, 9 Getriebevorlagen</td></tr>
</table>

<sub>Die meisten Zusatzfunktionen sind ab Werk aus und werden einzeln eingeschaltet.</sub>

### Alle Funktionen

<details open>
<summary><b>Motor, Zündung und Einspritzung</b></summary>

- 1 bis 6 Zylinder mit eigenem Zünd- und Einspritzausgang, davon hat die MS45.1 je sechs
- 8 und 12 Zylinder mit zwei Zylindern je Ausgang: Wasted Spark mit Doppelfunkenspulen, Einspritzung paarweise (experimentell)
- 27 Zündfolgen mit Beispielmotoren, dazu freie Eingabe von Zündfolge und Zündabständen
- Geberräder 12-1, 24-1, 36-1, 36-2 und 60-2 geprüft, andere mit einer Lücke einstellbar
- Sequentiell mit Nockengeber, ohne ihn Wasted Spark
- Zwei Zündkennfelder 20 × 16, Füllungskennfelder 12 × 12, Lambda-Sollwert 8 × 8
- Einspritzmenge aus Düsendurchfluss, Kraftstoffdruck, Kraftstoffsorte und Wunsch-Lambda
- Anlassen, Warmlauf, Nachstart, Beschleunigungsanreicherung oder Wandfilmmodell
- Schubabschaltung mit Verzögerung und Anfettung danach
- Ladezeit und Düsentotzeit über Batteriespannung
- Menge und Zündwinkel je Zylinder trimmbar, Mehrfachzündung bei niedriger Drehzahl
- Drehzahlgrenze über Kraftstoff, Zündung oder beides, hart oder weich, bei kaltem Motor und je Gang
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
- Zwei Breitbandsonden (Bosch LSU 4.2) mit Heizung und Regelung je Bank
- Serienmäßiger CJ120-Breitbandbaustein; nur Bosch LSU 4.2. Keine LSU 4.9 anschließen.
- Prüfung der Bausteinkennung: Bei falscher Auswahl bleibt die Sonde aus
- Alternativ fertiger Breitbandregler, Sprungsonde oder Lambda über CAN
- Nachkatsonden mit begrenzter Korrektur
- Test auf vertauschte Lambdasonden
- Klopfregelung mit Schwellenkennfeld, Messfenster über der Drehzahl und Verfahren wie in der Serie, je Zylinder mit Nockengeber, sonst je Zylinderpaar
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
- Ladedruckregelung mit Vorsteuerung, Sollwert je Gang (bis 8) und Überdruckabschaltung
- Flex Fuel: Menge, Zündung, Start, Warmlauf und Ladedruck nach Ethanolanteil
- Gangerkennung und Schaltlampe

</details>

<details>
<summary><b>CAN und Getriebe</b></summary>

- Zwei CAN-Busse, 125 bis 1000 kbit/s, 11- und 29-Bit-Kennungen, Zähler und Prüfsummen
- Vorlage für das E46-Kombi, Drehzahl- und Öltemperaturleuchten des M3-Kombis ¹
- Momenteneingriff: GM 5L40E, ZF 5HP, ZF 6HP, ZF 8HP (unerprobt), BMW SSG
- Spätester Zündwinkel beim Eingriff als Kennfeld, den Rest wahlweise Einspritzung ausblenden oder Funken auslassen
- Gangerkennung bis zum 8. Gang
- Zwischengas auf Anforderung des Getriebes: SSG, 5HP mit SMG-Simulation, 6HP (BN2000), 8HP, VW DSG DQ250 (PQ35/PQ46), mit Grenze nach Drehzahl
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

## Stand

**Aktueller Stand: Version 33 (v0.33.0), 01.01.2027.** PowerPC-Build, Gesamttest im Modell und Emulator, Paketprüfung und Windows-Demo-Backend bestanden. [Download und Prüfsummen](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) · [Änderungen](CHANGELOG.md).


Am Steuergerät auf dem Tisch geprüft: Tuner-Verbindung mit Live-Werten (01.01.2027), Aufspielen, Rückweg, Update und Zurückstufen per K-Line mit [Flasher 8.3](flasher/README.md) (02.01.2027). Erprobung am Motor steht noch aus.

| Baustein | Umgesetzt | Simuliert geprüft | Am Steuergerät |
|---|:---:|:---:|:---:|
| Zündung, Einspritzung, Geberräder | ✅ | ✅ Modell und Emulator | ⬜ |
| Start ohne BMW-Programm | ✅ | ✅ Modell und Emulator | ✅ Tisch |
| Speichern im Flash | ✅ | ✅ Modell und Emulator | ⬜ |
| Aufspielen und Rückweg per K-Line | ✅ | ✅ Steuergeräte-Nachbau | ✅ Tisch |
| VANOS, E-Gas, Lambda, Klopfen, Oktanfaktor | ✅ | ✅ Modell | ⬜ |
| Rev-Match, Moment, Tempomat | ✅ | ✅ Modell | ⬜ |
| Sport, Ladedruck, Flex Fuel | ✅ | ✅ Modell | ⬜ |
| CAN, Kombi, Getriebe | ✅ | ✅ Modell | ⬜ |
| Nebenaggregate, Schutz, Diagnose, OBD | ✅ | ✅ Modell | ⬜ |
| MS45.2 Tuner | ✅ | ✅ Demo-Backend unter Windows geprüft | ✅ Verbindung, Live-Werte |

**Modell** heißt: Die Firmware läuft am PC gegen einen gerechneten Motor. **Emulator** heißt: Der fertige Maschinencode läuft in einem nachgebildeten PowerPC-Prozessor.

<details>
<summary><b>Laufzeit im Emulator (Referenz Version 29)</b></summary>

| Fall | 3000/min | 7000/min |
|---|:---:|:---:|
| 6 Zylinder, 60-2, Grundeinstellung | 100 % | 100 % |
| 6 Zylinder, 60-2, viele Funktionen zugleich | 100 % | 100 % |
| dazu Serienfunktionen und Diagnosen | 100 % | 100 % |
| 4 Zylinder, 36-1, viele Funktionen zugleich | 100 % | 99,6 % |
| 8 und 12 Zylinder, experimentell | 100 % | 100 % |
| Klopfregelung und Oktanfaktor aktiv | 100 % | 100 % |

Anteil richtig gesetzter Zündfunken, ohne Synchronisationsverlust. Die Speicherzeiten sind angenommen und am Gerät noch nicht gemessen. Mit vielen Funktionen zugleich laufen die langsamen Regler bei 7000/min nur noch mit 50 bis 81 % ihres Takts.

</details>

**Noch offen**

- Pegel der Zünd- und Einspritzausgänge, Kurbelflanke und einige Pinzuordnungen messen
- E-Gas, VANOS, Lambda und Klopfen an echten Bauteilen prüfen
- Speichern aus dem Tuner und Neustart am Steuergerät prüfen
- Alle Startwerte am Motor abstimmen

## Ausprobieren

**Ohne Steuergerät – zuerst die Demo:** [Windows-Paket v0.33.0](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) herunterladen, ganz entpacken und `Tuner_Demo_starten.bat` doppelklicken. Der Tuner läuft dann gegen einen gerechneten Motor. Das Windows-Demo-Backend ist automatisiert geprüft; die Verbindung zum Steuergerät ist auf dem Tisch geprüft.

**Auf der Werkbank,** nur mit Ersatzgerät und K-Line-Adapter (Programmstand 0044570LO02S):

1. [Flasher](flasher/README.md) und `MS45.2_standalone_V33.bin` aus den [Release-Dateien](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) laden.
2. Flasher doppelklicken und **2** wählen. Vorher wird das ganze Gerät gesichert (rund 5 Minuten), die Dateien aufheben.
3. Im Tuner den Assistenten (**F4**) und danach die Checkliste (**F3**) durchgehen.
4. Zurück zu BMW: Flasher doppelklicken und **3** wählen, die Sicherung wird selbst gefunden. Ein BDM-Adapter als Notfallweg ist empfohlen.

> [!CAUTION]
> Keine Zündspulen anschließen, bevor die Pegel am Oszilloskop gemessen sind. Falsch gepolt stehen sie dauernd unter Strom.

Ausführlich, mit Prüfplan und Sollwerten: [Anleitung](docs/Anleitung.html) (herunterladen und im Browser öffnen).

## Zwei Wege

| [BMW M54](docs/BMW.md) | [Eigener Motor](docs/Frei.md) |
|---|---|
| 325i und 330i mit MS45.1 | 1 bis 6 Zylinder, 8 und 12 experimentell, Auto oder Motorrad |
| Startwerte selbst eingeben, Abstimmungen für M54B25 und M54B30 sind nicht enthalten | Tuner rechnet vorsichtige Startwerte zum ersten Anlassen |
| VANOS, E-Gas, Kombi und Getriebe über CAN | Geber, Ausgänge, Sensoren und Schalter frei zuordnen |

## So ist es aufgebaut

<p align="center"><img src="assets/aufbau.svg" alt="Aufbau: Sensoren und Schalter gehen in die MS45.2-Firmware, diese steuert Zündung, Einspritzung und Aggregate; CAN zum Fahrzeug, K-Line zum Tuner" width="100%"></p>

## Fahrplan

- [x] Eigener Motorkern, Treiber und Start ohne BMW-Programm
- [x] Funktionen der MS45.1 mit eigenen Verfahren nachgebaut
- [x] Sportfunktionen, Rev-Match und freie Motorauswahl
- [x] Tuner mit Assistent, Checkliste und Demo, Deutsch und Englisch
- [ ] Werkbank: Ersatzgerät mit Geberrad und Oszilloskop, ohne Spulen und Düsen
- [ ] Erster Motorlauf
- [ ] Abstimmung am Motor
- [ ] Getriebe und CAN am Fahrzeug

## Mitarbeiten

| Ordner | Inhalt |
|---|---|
| [Windows-Paket v0.33.0](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) | Tuner für Windows, startfertig, mit eigenem Python |
| [Flasher](flasher/README.md) | spielt MS45.2 per K-Line auf und stellt BMW wieder her |
| [`docs/`](docs/) | [Anleitung](docs/Anleitung.html), [Funktionen](docs/Funktionen.md), [Hardware](docs/Hardware.md), [Vergleich](docs/Vergleich.md) |
| [`firmware/`](firmware/) | Quellcode der Firmware (C) und des Tuners (Python) |
| [`tests/`](tests/) | Prüfungen gegen Modell und Emulator |

```sh
sh firmware/absichern.sh      # alles bauen, Größen, Version und Grenzen prüfen
sh tests/alle_tests.sh        # alle Tests, einzelne: sh tests/alle_tests.sh can klopf
```

Gebaut wird unter Linux oder WSL mit `gcc`, `clang`, `lld`, `llvm` und Python 3, für den Emulator zusätzlich `unicorn`.

Wer das BMW-Programm behalten und erweitern will, findet das passende Projekt unter [MS45X](https://github.com/DanielF1978/MS45X).

---

## Kaffeekasse

Wenn dir das Projekt hilft, kannst du freiwillig etwas in die Kaffeekasse geben: [paypal.me/DanielF1978](https://paypal.me/DanielF1978). Es gibt dafür keine Gegenleistung und keine Spendenquittung.

## Lizenz

[PolyForm Noncommercial 1.0.0](LICENSE): private und andere nicht gewerbliche Nutzung ist erlaubt, gewerbliche nicht. Fremde Bestandteile: [LIZENZEN_DRITTER.md](LIZENZEN_DRITTER.md).

<sub>Nicht enthalten sind BMW-Programme, Dumps, Kennfelder und daraus abgeleitete Abstimmungen. Wie das Steuergerät angesteuert wird, ist durch Analyse eines Geräts ermittelt, der Code ist selbst geschrieben. Das Projekt steht in keiner Verbindung zu BMW, Siemens oder Bosch. Alle Marken gehören ihren Inhabern.</sub>
