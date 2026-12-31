# Frei anpassen: anderer Motor, anderes Fahrzeug

[← Startseite](../README.md) · [Für BMW](BMW.md)

Für alle, die die MS45.1 als günstige Hardware für ein freies Steuergerät nutzen wollen. Alles nur im Modell oder Emulator geprüft.

Einstieg im Tuner: **Assistent** mit F4. Er fragt den Motor in 7 Schritten ab und rechnet vorsichtige Startwerte. Neu flashen ist dafür nicht nötig.

## 1. Motor festlegen (im Tuner, gilt nach Neustart)
| Einstellung | Möglich |
|---|---|
| Zylinder | 1–6 mit eigenen Ausgängen |
| 8 und 12 Zylinder | experimentell, Wasted Spark und Batch, zwei Zylinder je Ausgang |
| Geberrad | Zähne und Lücke wählbar, geprüft: 12-1, 24-1, 36-2, 36-1, 60-2 |
| Nockengeber | optional, ohne ihn Wasted Spark |
| Ausgänge | je Zylinder und Aggregat zuordenbar |

## 2. Last und Kraftstoff
- HFM, MAP (Speed Density) oder Alpha-N, im Lauf umschaltbar oder über der Drehzahl gemischt
- Lambda aus dem eigenen Baustein, einem fertigen Breitbandregler, einer Sprungsonde oder vom CAN
- Frequenzeingang für Ethanolsensor oder Geschwindigkeitsgeber
- Einspritzrechnung aus Düsendurchfluss, Hubraum, Kraftstoffdaten und Wunsch-Lambda
- Zündkennfelder 20 × 16, Füllung 12 × 12, Wandfilmkorrektur, Flex Fuel

## 3. Abstimmen
- Oberfläche im Browser über K-Line: Kennfelder, Kurven, Live-Werte, AutoTune auf Wunsch-Lambda
- Speichern im Flash des Geräts, ganze Motoren als Datei. **Vor dem ersten Einschalten Flash, MPC und EEPROM sichern.**

## 4. Erweitern
- CAN frei belegen: 16 Botschaften und 72 Signale mit Skalierung, Zähler und Prüfsummen
- Momentenmodell mit allgemeiner Vorlage nach Hubraum
- Ladedruck je Gang, zweites Zündkennfeld, Schaltlampe
- Sechs frei programmierbare Ausgänge mit Bedingungen und PWM, Drehzahlmesser-Signal
- Schaltausgänge für Abgasklappe oder Schaltsaugrohr
- 14 Schalterfunktionen, je wahlweise Pin, Analogeingang oder CAN
- Leerlaufsteller als PWM, Schrittmotor oder über das E-Gas
- Korrektur von Menge und Zündwinkel je Zylinder

## Vorher prüfen
- Die Zündendstufen schalten die Spule direkt. Spulen mit eingebautem Zündmodul passen vermutlich nicht.
- Einspritzdüsen hochohmig. Bei 8 und 12 Zylindern hängen zwei an einer Endstufe, ob sie das verträgt, ist offen.
- Nur eine H-Brücke, also eine elektronische Drosselklappe.
- Sensortyp des Kurbelgebers klären und Pinbelegung nachmessen, siehe [Hardware](Hardware.md).
