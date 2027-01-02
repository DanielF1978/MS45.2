# MS45X_Standalone 8.3 – installing MS45.2 via K-Line

[Deutsch](README.md)

Installs the MS45.2 firmware without BDM on an MS45.1 running BMW program **0044570LO02S**, and can restore it.
A single Windows executable, no Ediabas, no Python. German on German Windows, English otherwise (`--lang de|en`).

> **At your own risk, use a spare ECU on the bench first.** Please read [liability and use](../HAFTUNG.md).

## Usage

1. Put `MS45X_Standalone.exe` and `MS45.2_standalone_V33.bin` from the [release files](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.0) in one folder.
2. Connect the K-Line cable, power the ECU with 12 V, ignition on. Close other diagnostic programs.
3. Double-click the program and choose a number: **1** read only, **2** install MS45.2, **3** back to BMW.
4. It asks for `yes` before writing. Do not disconnect power or cable after that.

The program detects the COM port and the state of the ECU. Before installing it reads the whole ECU and saves both
backups in the subfolder `backup`. To restore, it looks for the backup with the matching serial number; a backup that
does not belong to the ECU is rejected before anything is erased.

**Keep the backups and do not share them:** they are the only way back and contain the BMW program and ECU data.
`ms45x_log.txt` contains ECU data as well.

Step by step with screen messages: [guide, chapter 2](../docs/en/Guide.html) (download it and open it in your browser).

## Updating MS45.2

If MS45.2 is already running, the program shows the build on the ECU and the build of the BIN. **2** updates without
going back to BMW: it saves your settings (`..._settings_V33.cfg`), writes, restores and verifies them. It needs the
BMW backup from the first installation. Learned values and fault memory are cleared. Settings that were not restored
can be loaded with `MS45X_Standalone.exe COM1 --config <file>.cfg`.

So far **verified against the simulated ECU on a PC only**, not on hardware.

## Installing an older version

If older released BIN files are next to the program (e.g. in `aeltere_Versionen`), choice **4** appears. It writes one
of them the same way an update does. Only files with a known checksum are accepted. This works as long as the running
software still answers on the K-line or the ECU is in programming mode. If it does not answer at all, only BDM is left.

**Interrupted update:** if MS45.2 is already in memory, **2** or **4** does not read the ECU again; it uses the BMW
backup from the first installation and offers the last saved settings. Verified on the simulated ECU only.

## Duration

| Step | Time |
|---|---|
| Reading the whole ECU | about 5 minutes (measured 4 min 57 s); about 30 minutes with `--slow` |
| Writing | about 10 to 11 minutes |

## Command line

```
MS45X_Standalone.exe COM1 --ident
MS45X_Standalone.exe COM1 --read --out backup
MS45X_Standalone.exe COM1 --ms45.2 MS45.2_standalone_V33.bin --out backup
MS45X_Standalone.exe COM1 --restore --flash-backup <..._Flash.bin> --mpc-backup <..._MPC.bin>
```

## What has been tested on an ECU

On one ECU on the bench, no actuators (2 January 2027, version 8.1): installation and restoring the BMW program, both
directions, and the fast read. **Only tested against a simulated ECU on a PC:** recovery after an interrupted write,
the fallback to slow reading and the error cases (foreign backup, missing file). K-Line adapters other than the one
on the bench have not been tried.

If writing is interrupted: keep the ECU powered, keep the log, ignition off for 10 s and on again, restart the
program and choose **3**. If that fails, use BDM.

## Building

`src/MS45X_Standalone.csproj` with Visual Studio or `msbuild` (.NET Framework 4.7.2), Release configuration.
With Mono, build against the .NET 4.7.2 reference assemblies (`-nostdlib`, `/usr/lib/mono/4.7.2-api`), otherwise the
program aborts on Windows with a "method not found" error.

## License

[GPL-3.0](LICENSE). Checksum and signature code is based on
[terraphantm/MS45-Flasher](https://github.com/terraphantm/MS45-Flasher). This license covers the `flasher/` folder
only; the rest of the repository remains under [PolyForm Noncommercial](../LICENSE).
