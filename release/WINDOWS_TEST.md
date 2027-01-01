# Windows acceptance / Windows-Abnahme

Only test the demo without an ECU. / Nur Demo ohne angeschlossenes Steuergerät.

1. Check SHA256 against the independently obtained release manifest: PowerShell `Get-FileHash -Algorithm SHA256 <zip-file>`. Do not bypass warnings from an untrusted source.
2. Scan with Windows Security, extract completely in a new directory, start `Tuner_Demo_starten.bat`. No additional Python installation.
3. Check demo starts, 3D maps, live values and log. Switch DE/EN, restart and verify the preference persists.
4. Open F4 and F3; verify only factory wideband, external 0–5 V controller, narrowband and CAN are offered. Check old invalid lambda-source configurations are rejected, not silently mapped.
5. Save a demo configuration, reopen it, export CSV, then close the demo. Check there is no leftover unwanted process.
6. Record Windows version, release/ZIP SHA256, success/failure of each test and screenshots of errors. No real ECU connection or engine test is implied.

DE: Windows-Version, ZIP-Prüfsumme und Ergebnis je Prüfschritt zurückmelden. Erst nach bestandener Abnahme freigeben. Hardwarevalidierung bleibt offen.

## Deutsche Kurz-Checkliste
- ZIP-Prüfsumme in PowerShell mit `Get-FileHash -Algorithm SHA256 <Datei>` prüfen. Unbekannte Downloads nicht trotz Warnung starten.
- Vollständig entpacken; nur `Tuner_Demo_starten.bat` starten. Kein Steuergerät verbinden.
- 3D-Kennfeld, Messwerte, Log, DE/EN-Umschaltung samt Neustart sowie F4 und F3 ausprobieren.
- Verfügbare Lambdaquellen kontrollieren; ungültige Altkonfiguration muss abgelehnt werden.
- Demo-Konfiguration speichern und laden, CSV exportieren, Demo schließen. Windows-Version, ZIP-SHA256 und Fehler dokumentieren.
