# Vergleich mit anderen Steuergeräten

[← Startseite](../README.md)

Herstellerangaben, abgerufen am 26.12.2026. Firmware-Stand: Version 29, 31.12.2026. Preise sind Händlerpreise und schwanken.
Die Spalte MS45.2 beschreibt die vorhandene Hardware und den Firmware-Stand, nichts davon ist am Gerät gemessen.

## Hardware

| | **MS45.2 (auf MS45.1)** | ECUMaster EMU Black | MS3Pro Evo | Speeduino 0.4 | rusEFI uaEFI / Proteus |
|---|---|---|---|---|---|
| Einspritzausgänge | 6 | 6 ¹ | 10 (gesättigt) | 4 | uaEFI bis 6 Zyl. / Proteus 16 Low-Side |
| Zündung | 6, Spule direkt | 6, Spule direkt oder Logik | 8 Logik | 4 Logik | Proteus 12 Logik |
| Breitband | auf der Platine | ja | extern | extern | uaEFI ja |
| E-Gas | H-Brücke vorhanden | ja | – | – | ja |
| CAN | 2 | ja | ja | – | Proteus 2 |
| SD-Logger | nein | – | ja | – | Proteus ja |
| Anschluss | K-Line (38400 Baud) | USB | USB, seriell | USB | USB |
| Preis | gebrauchtes Seriengerät | ca. 1.299 US$ | ca. 1.150–1.300 US$ | ca. 186 £ (bestückt) | Proteus ab 800 US$ |

– = nicht vorhanden oder in den gelesenen Quellen nicht genannt.
¹ Ein US-Händler nennt 8, ECUMaster selbst 6.

## Firmware heute

| Funktion | **MS45.2** | Fertige Geräte |
|---|---|---|
| HFM / MAP / Alpha-N | 🟡 emuliert, umschaltbar und mischbar | ✅ |
| Kennfelder | Zündung 20×16, Füllung 12×12 | EMU Black: Zündung 16×20 |
| Sequentiell mit Nockengeber | 🟡 emuliert | je nach Gerät ✅ |
| 8 und 12 Zylinder (Wasted Spark / Batch) | 🟡 experimentell | je nach Gerät |
| Lambda- und Klopfregelung | 🟡 emuliert | ✅ / je nach Gerät |
| E-Gas | 🟡 emuliert, Überwachung im selben Rechner | je nach Gerät |
| Nockenwellenverstellung | 🟡 emuliert | je nach Gerät |
| Launch Control, Flatshift | 🟡 emuliert | ✅ |
| Tempomat, OBD, Aussetzererkennung | 🟡 emuliert | je nach Gerät |
| Frei programmierbare Ausgänge | 🟡 6, emuliert | je nach Gerät |
| PC-Software | 🟡 Tuner mit Assistent, 3D und Log, Verbindung zum Gerät nie geprüft | ✅ ausgereift |
| Erprobt am Motor | ❌ | ✅ |

## Fazit

Wer nur einen Motor zum Laufen bringen will, ist mit einem fertigen Gerät viel schneller. Die MS45.2 ist reizvoll, weil Endstufen, Breitband und Gehäuse in einem gebrauchten Seriengerät schon vorhanden sind. Die Arbeit steckt in der Firmware.

## Quellen

- https://www.ecumaster.com/products/emu-black/
- https://ecumasterusa.com/products/ecumaster-emu-black-standalone-ecu
- https://mcgeeracing.com/products/ms3pro-evo-standalone-engine-management-system-ecu-only
- https://fuelinjectorconnection.com/products/ms3pro-evo-standalone-engine-management-system
- https://wiki.speeduino.com/en/boards/V04
- https://diy-efi.co.uk/product/speeduino_0-4-4_assembled
- https://rusefi.com/
- https://www.shop.rusefi.com/shop/p/spring-blade-cyy7n
