# Für BMW: MS45.2 im M54 mit MS45.1

[← Startseite](../README.md) · [Frei anpassen](Frei.md)

Für alle, die den Serienmotor und das Fahrzeugumfeld behalten und die Steuerung selbst in der Hand haben wollen. **Nichts davon ist am Fahrzeug erprobt.**

## Start und Rückweg
- Auf dem Gerät läuft nur die eigene Software. Den früheren Doppelstart mit Wahlsignal gibt es seit Version 21 nicht mehr, ein automatisches Zurückfallen auf die BMW-Software also auch nicht.
- Aufspielen und Rückweg per K-Line mit dem [Flasher](../flasher/README.md), auf einem Gerät am Tisch geprüft. BDM als Notfallweg.
- Abstimmungen für M54B25 und M54B30 sind nicht enthalten, weil sie aus BMW-Kennfeldern abgeleitet wären. Der Assistent (F4) rechnet vorsichtige Startwerte, abgestimmt wird am Motor.

## Was der M54 mitbringt
| Funktion | Stand in der Firmware |
|---|---|
| Doppel-VANOS | Regelung mit Sollkennfeldern, Ruhelage wird gelernt |
| E-Gas | Lageregler mit eigenen Vorschlagswerten, eigene Überwachung |
| HFM | Kennlinien für fünf Bosch-Sensoren nach Datenblatt. Die Kennlinie des M54-Sensors ist nicht enthalten und muss gemessen werden |
| 2 × Breitband | über die Bausteine CJ120 auf der Platine. Nur LSU 4.2 |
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
| `8hp` | ZF 8HP (F-Serie), unerprobt, siehe unten | Zündung nach Kennfeld, Rest Einspritzung oder Luftpfad; Zwischengas |

- Zwischengas geht nur mit E-Gas.
- `6hp-bn2000` bildet zusätzlich Botschaften nach, die das Getriebe sonst von CAS, DSC und DME bekommt.
- Getestet nur gegen eine CAN-Nachbildung, **an keinem Getriebesteuergerät**.
- **SMG II im E46 M3 wird nicht unterstützt.** Es nutzt einen eigenen, nur teilweise bekannten Bus.

## ZF 8HP: Momenteneingriff

Nach den Mitschnitten und der Beschreibung in [damienmaguire/8HP-TCU](https://github.com/damienmaguire/8HP-TCU) (F11 mit 8HP, CAN-Botschaften auf PT-CAN2). Nur in der Simulation geprüft.

| Botschaft | Inhalt |
|---|---|
| `0x0B0` (10 ms) | Momentenanforderung: langsamer Wert (Luft), schneller Wert (Zündung), Art des Eingriffs |
| `0x1AF` (20 ms) | Turbinen- und Abtriebsdrehzahl, daraus der Gang |
| `0x3FD` (100 ms) | Anzeige P, R, N, D; ein Gang wird nur in D erkannt |

- Hochschalten: Zuerst geht die Zündung zurück, höchstens um „Rücknahme max“ und nie später als das Kennfeld „Spätester Zündwinkel beim Eingriff“. Den Rest übernimmt die Einspritzausblendung (nur sequentiell, sonst fallen Funken aus). Mit „Momentengeführte Laststeuerung“ (`mf_on`) schließt zusätzlich die Drosselklappe nach dem langsamen Wert.
- Runterschalten: Zwischengas, begrenzt durch „Höchstes Moment beim Zwischengas“ und zusätzlich durch „Zwischengas: Grenze nach Drehzahl“ (die Vorlage trägt die Serienwerte ein: 50 Nm bis 2000/min, 10 Nm bei 6000/min). Braucht E-Gas.
- Offen: Eine echte Momentenanforderung wurde noch nicht mitgeschnitten, die Botschaft `0x0B0` ist dem Getriebe nur „wahrscheinlich“ zugeordnet. Die Einheit der Abtriebsdrehzahl ist nicht bestätigt. Dem Getriebe fehlen weitere Botschaften (unter anderem die Antwort der Wegfahrsperre), ohne die es vermutlich keinen Gang einlegt.
