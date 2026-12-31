# Für BMW: MS45.2 im M54 mit MS45.1

[← Startseite](../README.md) · [Frei anpassen](Frei.md)

Für alle, die den Serienmotor und das Fahrzeugumfeld behalten und die Steuerung selbst in der Hand haben wollen. **Nichts davon ist am Fahrzeug erprobt.** Eine MS45.0 geht nur mit externem und internem Flash der MS45.1, siehe [Anleitung, Kapitel 8](Anleitung.html#cj125). Gestartet wurde das nie.

## Start und Rückweg
- Auf dem Gerät läuft nur die eigene Software. Den früheren Doppelstart mit Wahlsignal gibt es seit Version 21 nicht mehr, ein automatisches Zurückfallen auf die BMW-Software also auch nicht.
- Aufspielen nur per BDM. Zurück zu BMW per BDM oder, bisher nur im Emulator, über den Programmiermodus und K-Line.
- Abstimmungen für M54B25 und M54B30 sind nicht enthalten, weil sie aus BMW-Kennfeldern abgeleitet wären. Der Assistent (F4) rechnet vorsichtige Startwerte, abgestimmt wird am Motor.

## Was der M54 mitbringt
| Funktion | Stand in der Firmware |
|---|---|
| Doppel-VANOS | Regelung mit Sollkennfeldern, Ruhelage wird gelernt |
| E-Gas | Lageregler mit eigenen Vorschlagswerten, eigene Überwachung |
| HFM | Kennlinien für fünf Bosch-Sensoren nach Datenblatt. Die Kennlinie des M54-Sensors ist nicht enthalten und muss gemessen werden |
| 2 × Breitband | über die Bausteine CJ120 auf der Platine, nach Umbau auch CJ125. Nur LSU 4.2 |
| Klopfen, Oktanfaktor | zwei Verfahren wählbar, Werte sind Vorschläge, ab Werk aus. Reihenfolge zum Einschalten: [Anleitung](Anleitung.html#klopf) |
| Rev-Match | Zwischengas beim Runterschalten, nur mit E-Gas, ab Werk aus |
| Thermostat | Ansteuerung am Serienpin |
| Kupplung, Bremse | als Schalter für Launch, Flatshift und Tempomat nutzbar |
| Tankentlüftung, Sekundärluft, E-Box-Lüfter, Kühlerklappe, Klima | Ansteuerung an den Serienpins, ab Werk aus |
| Tempomat | Bedienung über die Lenkradtasten der Serie, Schalter oder CAN |
| Wegfahrsperre | eigene Freigabe über Schalter oder CAN, **kein EWS-Wechselcode** (bewusst nicht nachgebaut) |
| Generator (BSD) | Spannung, Lastaufnahme und Auslastung, ab Werk aus |
| Ölzustandssensor (BSD) | Telegramm entschlüsselt, **nicht eingebaut** (M54 im E46 nutzt den Ölstandsgeber) |
| Ölstand, Geschwindigkeit, Umgebungsdruck | an den Serieneingängen, nicht gemessen |
| Diagnose | eigene Verfahren, OBD-Dienste mit genormten Fehlercodes, kein BMW-Protokoll |

## Momentenmodell
Enthalten ist eine allgemeine Vorlage nach Hubraum. Sie ist an keinem Motor abgeglichen.

## Kombi
Vorlage für das E46-Kombi (0x316, 0x329, 0x545). Kennungen und Skalierung stammen aus Forenangaben.

## Getriebe
| Vorlage | Getriebe | Eingriff |
|---|---|---|
| `gs20` | GM 5L40E / 5L50E | Momentenbegrenzung |
| `gs860` | ZF 5HP (GS8.60.x) | Momentenbegrenzung |
| `6hp-can11h` | ZF 6HP, CAN11H | Momentenbegrenzung |
| `ssg` | BMW SSG / SMG (nicht M3) | Reduzierung und Zwischengas |
| `gs860-smg` | ZF 5HP, SMG-Simulation | Reduzierung und Zwischengas |
| `6hp-bn2000` | ZF 6HP, BN2000 | Reduzierung und Zwischengas |
| `dsg-dq250-pq35` | VW DSG DQ250 (PQ35/PQ46) | Zwischengas über Zieldrehzahl |
| `dkg` | BMW DKG | nur Anzeige |
| `8hp` | ZF 8HP (F-Serie) | keiner |

- Zwischengas geht nur mit E-Gas.
- `6hp-bn2000` bildet zusätzlich Botschaften nach, die das Getriebe sonst von CAS, DSC und DME bekommt.
- Getestet nur gegen eine CAN-Nachbildung, **an keinem Getriebesteuergerät**.
- **SMG II im E46 M3 wird nicht unterstützt.** Es nutzt einen eigenen, nur teilweise bekannten Bus.
