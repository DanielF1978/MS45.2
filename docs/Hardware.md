# Hardware

[← Startseite](../README.md)

Zuordnung aus eigener Analyse und dem MS4X-Wiki. **Nichts nachgemessen. Vor dem Verdrahten messen.**

Messplan mit Sollwerten und Abbruchgrenzen: [Anleitung, Tischprüfung](Anleitung.html#tisch).

## Zylinder M54 (Zündfolge 1-5-3-6-2-4)
| Zylinder | Einspritzung | Zündung |
|---|---|---|
| 1 | X60003-13 | X60005-6 |
| 2 | X60003-6 | X60005-7 |
| 3 | X60003-26 | X60005-4 |
| 4 | X60003-7 | X60005-8 |
| 5 | X60003-11 | X60005-1 |
| 6 | X60003-8 | X60005-9 |

## Zylinder (Vorgabe für 4 Zylinder, Zündfolge 1-3-4-2)
| Zylinder | Einspritzung | Zündung |
|---|---|---|
| 1 | X60003-13 | X60005-6 |
| 2 | X60003-11 | X60005-1 |
| 3 | X60003-26 | X60005-4 |
| 4 | X60003-8 | X60005-9 |

## Frei nutzbare Ausgänge mit PWM (Auswahl)
| Pin | In der Serie |
|---|---|
| X60004-10 | Kraftstoffpumpe |
| X60004-3 | Sekundärluftpumpe |
| X60004-4 | E-Lüfter |
| X60003-21 | Tankentlüftung |
| X60003-22 / 23 | Leerlaufsteller |
| X60003-10 / 9 | VANOS |

## Sensorik und Stellglieder auf der Platine
| Funktion | In der Firmware |
|---|---|
| 2 × Breitbandbaustein CJ120 | eingebaut, nur emuliert |
| CJ125 statt CJ120 (nachgerüstet) | wählbar, nur im Modell und Emulator geprüft. Pinbelegung, Gehäuse und Beschaltung am Gerät offen |
| Klopfbaustein | eingebaut, nur emuliert |
| H-Brücke für die Drosselklappe (X60003-42 / 43) | eingebaut, nur emuliert |
| Nockengeber-Eingänge (X60003-29 / 30) | eingebaut, Kanalzuordnung offen |
| HFM-Signal (X60003-1) | eingebaut, nur gegen Modell |
| CAN A (X60004-36 / 37) und CAN B (X60004-35 / 31) | eingebaut, Transceiver am Gerät nicht geprüft |
| Thermostat (X60003-12) | eingebaut, nur gegen Modell |

## Zu beachten
- An CJ120 und CJ125 nur die LSU 4.2 anschließen. Eine LSU 4.9 würde überhitzen, die Firmware erkennt sie nicht.
- MS45.0: ab Werk ohne Breitbandbausteine. Vor dem Umbau [Kapitel 8 der Anleitung](Anleitung.html#cj125) lesen.
- Die Zündendstufen schalten die Spule direkt. Spulen mit eingebautem Zündmodul passen vermutlich nicht.
- Einspritzdüsen hochohmig.
- Sensortyp des Kurbelgebers vorab klären.
