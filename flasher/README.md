# MS45X_Standalone 8.3 – MS45.2 über K-Line aufspielen

[English](README.en.md)

Spielt die MS45.2-Firmware ohne BDM auf eine MS45.1 mit BMW-Programm **0044570LO02S** und führt auch wieder zurück.
Eine einzelne Windows-Datei, ohne Ediabas und ohne Python. Deutsch bei deutschem Windows, sonst Englisch (`--lang de|en`).

> **Nur auf eigene Gefahr, zuerst auf einem Ersatzgerät am Tisch.** Bitte [Haftung und Einsatz](../HAFTUNG.md) lesen.

## Benutzen

1. `MS45X_Standalone.exe` und `MS45.2_standalone_V33.bin` aus den [Release-Dateien](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.0) in einen Ordner legen.
2. K-Line-Kabel anstecken, Steuergerät mit 12 V versorgen, Zündung ein. Andere Diagnoseprogramme schließen.
3. Programm doppelklicken und eine Zahl wählen: **1** nur auslesen, **2** MS45.2 aufspielen oder aktualisieren, **3** zurück zu BMW.
4. Vor dem Schreiben wird nach `ja` gefragt. Danach Strom und Kabel nicht trennen.

COM-Port und Zustand des Geräts erkennt das Programm selbst. Vor dem Aufspielen liest es das ganze Gerät aus und
speichert beide Sicherungen im Unterordner `Sicherung`. Beim Rückweg sucht es die Sicherung mit der passenden
Seriennummer; passt sie nicht zum Gerät, bricht es vor dem Löschen ab.

**Sicherungen aufheben und nicht weitergeben:** Nur damit geht es zurück, und sie enthalten BMW-Programm und
Gerätedaten. Auch `ms45x_log.txt` enthält Gerätedaten.

Ausführlich mit Bildschirmmeldungen: [Anleitung, Kapitel 2](../docs/Anleitung.html) (herunterladen und im Browser öffnen).

## MS45.2 aktualisieren

Läuft auf dem Gerät schon MS45.2, zeigt das Programm den Stand auf dem Gerät und den Stand der BIN an. **2**
aktualisiert ohne Umweg über BMW: Einstellungen sichern (`..._Einstellungen_V33.cfg`), schreiben, Einstellungen
zurückladen und vergleichen. Dafür braucht es die BMW-Sicherung vom ersten Aufspielen. Lernwerte und Fehlerspeicher
werden dabei gelöscht. Nicht geladene Einstellungen spielt `MS45X_Standalone.exe COM1 --konfig <Datei>.cfg` nach.

Bisher **nur gegen den Steuergeräte-Nachbau am PC geprüft**, nicht am Gerät.

## Ältere Version aufspielen

Liegen ältere, ausgelieferte BIN-Dateien neben dem Programm (z. B. im Ordner `aeltere_Versionen`), erscheint die
Wahl **4**. Sie schreibt eine davon, auf demselben Weg wie ein Update. Nur Dateien mit bekannter Prüfsumme werden
angenommen. Das hilft, solange die laufende Software noch auf der K-Line antwortet oder das Gerät im
Programmiermodus ist. Antwortet sie gar nicht mehr, bleibt BDM.

**Unterbrochenes Update:** Liegt schon MS45.2 im Speicher, liest **2** bzw. **4** nicht neu aus, sondern nimmt die
BMW-Sicherung vom ersten Aufspielen und bietet die zuletzt gesicherten Einstellungen an. Nur im Nachbau geprüft.

## Dauer

| Vorgang | Dauer |
|---|---|
| Ganzes Gerät auslesen | rund 5 Minuten (gemessen 4 min 57 s); mit `--langsam` rund 30 Minuten |
| Schreiben | etwa 10 bis 11 Minuten |

## Befehlszeile

```
MS45X_Standalone.exe COM1 --nur-ident
MS45X_Standalone.exe COM1 --lesen --out Sicherung
MS45X_Standalone.exe COM1 --ms45.2 MS45.2_standalone_V33.bin --out Sicherung
MS45X_Standalone.exe COM1 --zurueck --flash-backup <..._Flash.bin> --mpc-backup <..._MPC.bin>
```

## Was am Steuergerät geprüft ist

Auf einem Steuergerät am Tisch, ohne Aktoren (02.01.2027, Version 8.1): Aufspielen und Rückweg zu BMW, beide
Richtungen, und das schnelle Auslesen. **Nur gegen einen Steuergeräte-Nachbau am PC geprüft:** Rettung nach einem
abgebrochenen Schreiben, Rückfall auf langsames Lesen und die Fehlerfälle (fremde Sicherung, fehlende Datei).
Andere K-Line-Adapter als der eine am Tisch sind nicht erprobt.

Bricht das Schreiben ab: Gerät an der Versorgung lassen, Log aufheben, Zündung 10 s aus und an, Programm neu
starten und **3** wählen. Gelingt das nicht, hilft BDM.

## Bauen

`src/MS45X_Standalone.csproj` mit Visual Studio oder `msbuild` (.NET Framework 4.7.2), Konfiguration Release.
Mit Mono unbedingt gegen die Referenzbibliotheken von .NET 4.7.2 bauen (`-nostdlib`, `/usr/lib/mono/4.7.2-api`),
sonst bricht das Programm unter Windows mit „Methode nicht gefunden“ ab.

## Lizenz

[GPL-3.0](LICENSE). Prüfsummen und Signatur basieren auf
[terraphantm/MS45-Flasher](https://github.com/terraphantm/MS45-Flasher). Diese Lizenz gilt nur für den Ordner
`flasher/`; für den Rest des Repos gilt weiter [PolyForm Noncommercial](../LICENSE).
