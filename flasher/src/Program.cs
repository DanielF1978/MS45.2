using System;
using System.IO;

namespace MS45X_Standalone
{
    /// <summary>
    /// Eigenstaendiges K-Line-Tool fuer die MS45.1 - KEINE Abhaengigkeit von Ediabas, der
    /// BMW-.prg/SGBD-Datei oder EdiabasLib. Spricht direkt per serieller Schnittstelle mit
    /// dem Steuergeraet (siehe KLine.cs).
    ///
    /// Vor jedem Schreiben Vollsicherung und ja/nein-Abfrage.
    /// Lizenz: GPL-3.0, siehe ../LICENSE.
    /// </summary>
    class Program
    {
        static int Main(string[] args)
        {
            int li = Array.FindIndex(args, x => string.Equals(x, "--lang", StringComparison.OrdinalIgnoreCase));
            if (li >= 0 && li + 1 < args.Length)
            {
                L.De = string.Equals(args[li + 1], "de", StringComparison.OrdinalIgnoreCase);
                var rest = new System.Collections.Generic.List<string>(args);
                rest.RemoveRange(li, 2);
                args = rest.ToArray();
            }
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            Console.WriteLine(L.T("MS45X_Standalone Version 8.3 (02.01.2027)", "MS45X_Standalone version 8.3 (02.01.2027)"));
            Assistent.WindowsAbsichern();
            if (args.Length == 0)
                return Assistent.Start();
            return Run(args);
        }

        internal static int Run(string[] args)
        {
            if (args.Length < 2)
            {
                Console.WriteLine(L.T("MS45X_Standalone - MS45.2 ueber K-Line, ohne Ediabas, ohne Python", "MS45X_Standalone - MS45.2 via K-line, no Ediabas, no Python"));
                Console.WriteLine();
                Console.WriteLine(L.T("MS45.2 aufspielen (Geraet laeuft mit BMW-Programm 0044570LO02S):", "Install MS45.2 (ECU runs BMW program 0044570LO02S):"));
                Console.WriteLine(L.T("  MS45X_Standalone.exe COM1 --ms45.2 MS45.2_standalone_V33.bin --out Sicherung", "  MS45X_Standalone.exe COM1 --ms45.2 MS45.2_standalone_V33.bin --out backup"));
                Console.WriteLine(L.T("      (optional ohne Volllesen: --flash-backup <fullread.bin> --mpc-backup <MPC.bin>)", "      (optional, skips the full read: --flash-backup <fullread.bin> --mpc-backup <MPC.bin>)"));
                Console.WriteLine();
                Console.WriteLine(L.T("Zurueck zu BMW (Geraet laeuft mit MS45.2 oder steht im Programmiermodus):", "Back to BMW (ECU runs MS45.2 or is in programming mode):"));
                Console.WriteLine(L.T("  MS45X_Standalone.exe COM1 --zurueck --flash-backup <..._Flash.bin> --mpc-backup <..._MPC.bin>", "  MS45X_Standalone.exe COM1 --restore --flash-backup <..._Flash.bin> --mpc-backup <..._MPC.bin>"));
                Console.WriteLine();
                Console.WriteLine(L.T("Am einfachsten: ohne Angaben starten (Doppelklick).", "Easiest: start without arguments (double click)."));
                Console.WriteLine(L.T("Nur lesen:", "Read only:"));
                Console.WriteLine(L.T("  MS45X_Standalone.exe COM1 --nur-ident", "  MS45X_Standalone.exe COM1 --ident"));
                Console.WriteLine(L.T("  MS45X_Standalone.exe COM1 --lesen --out Sicherung", "  MS45X_Standalone.exe COM1 --read --out backup"));
                Console.WriteLine(L.T("  Gelesen wird mit 125000 Baud; --langsam erzwingt 9600.", "  Reading uses 125000 baud; --slow forces 9600."));
                return 1;
            }

            string comPort = args[0];
            bool nurIdent = false;
            bool selbsttest = false;
            bool zurueck = false, lesen = false, langsam = false, update = false;
            string konfigDatei = null;
            Geschrieben = false;
            string abbildPfad = null;
            string outDir = Directory.GetCurrentDirectory();
            string vorhandenerFlashBackup = null, vorhandenerMpcBackup = null;
            for (int i = 1; i < args.Length; i++)
            {
                if (Ist(args[i], "--nur-ident", "--ident"))
                    nurIdent = true;
                else if (Ist(args[i], "--selbsttest", "--selftest"))
                    selbsttest = true;
                else if (Ist(args[i], "--zurueck", "--restore"))
                    zurueck = true;
                else if (Ist(args[i], "--lesen", "--read"))
                    lesen = true;
                else if (Ist(args[i], "--langsam", "--slow"))
                    langsam = true;
                else if (string.Equals(args[i], "--ms45.2", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    abbildPfad = args[++i];
                else if (string.Equals(args[i], "--update", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                { abbildPfad = args[++i]; update = true; }
                else if (Ist(args[i], "--konfig", "--config") && i + 1 < args.Length)
                    konfigDatei = args[++i];
                else if (string.Equals(args[i], "--out", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    outDir = args[++i];
                else if (string.Equals(args[i], "--flash-backup", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    vorhandenerFlashBackup = args[++i];
                else if (string.Equals(args[i], "--mpc-backup", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    vorhandenerMpcBackup = args[++i];
                else
                {
                    Console.WriteLine(L.T("ABGEBROCHEN: Unbekannte oder unvollstaendige Angabe: ", "ABORTED: unknown or incomplete argument: ") + args[i]);
                    return 2;
                }
            }
            Directory.CreateDirectory(outDir);
            if (konfigDatei != null)
            {
                if (args.Length > 5 || abbildPfad != null || zurueck || lesen || nurIdent || selbsttest)
                {
                    Console.WriteLine(L.T("ABGEBROCHEN: --konfig steht allein.", "ABORTED: --config is used on its own."));
                    return 2;
                }
                return Update.KonfigZurueck(comPort, konfigDatei, Path.Combine(outDir, "ms45x_log.txt"));
            }
            bool schreiben = selbsttest || abbildPfad != null || zurueck;
            if ((selbsttest ? 1 : 0) + (abbildPfad != null ? 1 : 0) + (zurueck ? 1 : 0) + (lesen ? 1 : 0) + (nurIdent ? 1 : 0) != 1)
            {
                Console.WriteLine(L.T("ABGEBROCHEN: Genau eines angeben: --ms45.2, --update, --zurueck, --lesen, --nur-ident oder --selbsttest.", "ABORTED: give exactly one of --ms45.2, --update, --restore, --read, --ident or --selftest."));
                return 2;
            }
            if (zurueck && (vorhandenerFlashBackup == null || vorhandenerMpcBackup == null))
            {
                Console.WriteLine(L.T("ABGEBROCHEN: --zurueck braucht --flash-backup und --mpc-backup (die beim Aufspielen gespeicherten Dateien).", "ABORTED: --restore needs --flash-backup and --mpc-backup (the files saved during installation)."));
                return 2;
            }
            if (update && (vorhandenerFlashBackup == null || vorhandenerMpcBackup == null))
            {
                Console.WriteLine(L.T("ABGEBROCHEN: --update braucht --flash-backup und --mpc-backup (die beim Aufspielen gespeicherten Dateien).", "ABORTED: --update needs --flash-backup and --mpc-backup (the files saved during installation)."));
                return 2;
            }
            bool vorhanden = vorhandenerFlashBackup != null || vorhandenerMpcBackup != null;
            if (vorhanden && (vorhandenerFlashBackup == null || vorhandenerMpcBackup == null || !(abbildPfad != null || zurueck)))
            {
                Console.WriteLine(L.T("ABGEBROCHEN: --flash-backup und --mpc-backup nur gemeinsam, mit --ms45.2 oder --zurueck.", "ABORTED: --flash-backup and --mpc-backup only together, with --ms45.2 or --restore."));
                return 2;
            }

            try
            {
                SecurityAccess.SelfTest();
            }
            catch (Exception ex)
            {
                Console.WriteLine(L.T("ABGEBROCHEN: Selbsttest der SecurityAccess-Implementierung fehlgeschlagen: ", "ABORTED: SecurityAccess self-test failed: ") + ex.Message);
                Console.WriteLine(L.T("(Das Programm wurde nicht verifiziert gestartet - sicherheitshalber kein Zugriff aufs Geraet.)", "(The program could not verify itself - to be safe, the ECU is not accessed.)"));
                return 2;
            }

            byte[] teil = null, flashSicherung = null, mpcSicherung = null;
            try
            {
                if (abbildPfad != null)
                {
                    Console.WriteLine(L.T("Lade MS45.2 aus ", "Loading MS45.2 from ") + abbildPfad + " ...");
                    teil = File.ReadAllBytes(abbildPfad);
                    PruefeTeil(teil);
                    Console.WriteLine(L.T("  Datei ist unveraendert (SHA-256 stimmt).", "  File is unmodified (SHA-256 matches)."));
                }
                if (vorhanden)
                {
                    flashSicherung = File.ReadAllBytes(vorhandenerFlashBackup);
                    mpcSicherung = File.ReadAllBytes(vorhandenerMpcBackup);
                    PruefeSicherung(flashSicherung, mpcSicherung);
                    Console.WriteLine(L.T("  Sicherung geprueft: BMW-Programm 0044570LO02S.", "  Backup checked: BMW program 0044570LO02S."));
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine(L.T("ABGEBROCHEN: ", "ABORTED: ") + ex.Message);
                return 2;
            }

            bool loeschenBegonnen = false;
            try
            {
                string logPath = Path.Combine(outDir, "ms45x_log.txt");
                Console.WriteLine(L.T("Protokolldatei: ", "Log file: ") + logPath);
                using (var kl = new KLine(comPort, logPath))
                {
                    string ts = DateTime.Now.ToString("yyyyMMdd_HHmmss");
                    byte[] flash, mpc;
                    if (zurueck || update)
                    {
                        InDenProgrammiermodus(kl);
                        flash = flashSicherung;
                        mpc = mpcSicherung;
                    }
                    else
                    {
                        Console.WriteLine(L.T("== Identifiziere Steuergeraet ==", "== Identifying ECU =="));
                        try { kl.Ident(); }
                        catch (Exception ex)
                        {
                            throw new InvalidOperationException(ex.Message + L.T(" (Laeuft schon MS45.2? Dann antwortet es ", " (Is MS45.2 already running? Then it only ") +
                                L.T("nur mit --zurueck.)", "responds to --restore.)"));
                        }
                        string hwRef = kl.HardwareReferenz();
                        string swRef = kl.DatenReferenz();
                        Console.WriteLine(L.T("  Hardware-Referenz: ", "  Hardware reference: ") + hwRef);
                        Console.WriteLine(L.T("  Datenstand: ", "  Data version: ") + swRef);
                        if (hwRef != "0044570")
                        {
                            Console.WriteLine(L.T($"  WARNUNG: Hardware-Referenz {hwRef}, erwartet 0044570 (MS45.1).", $"  WARNING: hardware reference {hwRef}, expected 0044570 (MS45.1)."));
                            if (schreiben)
                            {
                                Console.WriteLine(L.T("ABGEBROCHEN: Schreiben nur fuer MS45.1 (0044570) vorgesehen.", "ABORTED: writing is only supported on MS45.1 (0044570)."));
                                return 2;
                            }
                        }
                        if (nurIdent)
                            return 0;

                        if (vorhanden)
                        {
                            VergleicheMitGeraet(kl, flashSicherung, mpcSicherung);
                            flash = flashSicherung;
                            mpc = mpcSicherung;
                            File.WriteAllBytes(Path.Combine(outDir, L.T($"{ts}_vor_Installation_Flash.bin", $"{ts}_before_install_Flash.bin")), flash);
                            File.WriteAllBytes(Path.Combine(outDir, L.T($"{ts}_vor_Installation_MPC.bin", $"{ts}_before_install_MPC.bin")), mpc);
                            Console.WriteLine(L.T($"  Sicherung fuer den Rueckweg abgelegt: {Path.Combine(outDir, ts + "_vor_Installation_*.bin")}", $"  Backup for restoring saved: {Path.Combine(outDir, ts + "_before_install_*.bin")}"));
                        }
                        else
                        {
                        Console.WriteLine();
                        var uhr = System.Diagnostics.Stopwatch.StartNew();
                        if (!langsam)
                            Console.WriteLine(kl.SchnellEin()
                                ? L.T("Lese mit 125000 Baud.", "Reading at 125000 baud.")
                                : L.T("Lese mit 9600 Baud (dauert ca. 30 Minuten).", "Reading at 9600 baud (takes about 30 minutes)."));
                        Console.WriteLine(L.T("== Lese externen Flash (1 MB) ==", "== Reading external flash (1 MB) =="));
                        flash = kl.ReadMemory(KLine.AreaRomx, 0, 0xFFFFF, (done, total) =>
                            Console.Write($"\r  {done * 100 / total,3}%"));
                        Console.WriteLine();
                        bool bmw = IstBmwAbbild(flash);
                        string flashPath = Path.Combine(outDir, schreiben && bmw ? L.T($"{ts}_vor_Installation_Flash.bin", $"{ts}_before_install_Flash.bin") : $"{ts}_Flash.bin");
                        File.WriteAllBytes(flashPath, flash);
                        Console.WriteLine(L.T("  gespeichert: ", "  saved: ") + flashPath);

                        Console.WriteLine(L.T("== Lese internen (MPC-)Flash (448 KB) ==", "== Reading internal (MPC) flash (448 KB) =="));
                        mpc = kl.ReadMemory(KLine.AreaLar, 0, (uint)(KLine.InternLength - 1), (done, total) =>
                            Console.Write($"\r  {done * 100 / total,3}%"));
                        Console.WriteLine();
                        string mpcPath = Path.Combine(outDir, schreiben && bmw ? L.T($"{ts}_vor_Installation_MPC.bin", $"{ts}_before_install_MPC.bin") : $"{ts}_MPC.bin");
                        File.WriteAllBytes(mpcPath, mpc);
                        Console.WriteLine(L.T("  gespeichert: ", "  saved: ") + mpcPath);
                        Console.WriteLine(L.T($"  Lesezeit: {(int)uhr.Elapsed.TotalMinutes} min {uhr.Elapsed.Seconds} s", $"  Read time: {(int)uhr.Elapsed.TotalMinutes} min {uhr.Elapsed.Seconds} s"));
                        kl.SchnellAus();

                        Console.WriteLine();
                        Console.WriteLine(L.T("WICHTIG: Diese Backups enthalten BMW-Daten deines Geraets. Nicht weitergeben.", "IMPORTANT: these backups contain BMW data from your ECU. Do not share them."));
                        if (!schreiben)
                            return 0;
                        }
                    }

                    byte[] neu;
                    if (selbsttest)
                    {
                        Console.WriteLine();
                        Console.WriteLine(L.T("== Selbsttest: keine Firmware-Aenderung ==", "== Self-test: no firmware change =="));
                        Console.WriteLine(L.T("  Uebernehme den soeben gelesenen/vorhandenen Dump unveraendert.", "  Using the dump just read / provided, unchanged."));
                        neu = flash;
                    }
                    else if (zurueck)
                    {
                        neu = (byte[])flash.Clone();
                    }
                    else
                    {
                        Console.WriteLine();
                        Console.WriteLine(L.T("== MS45.2 einsetzen ==", "== Inserting MS45.2 =="));
                        PruefeSicherung(flash, mpc);
                        neu = (byte[])flash.Clone();
                        Array.Copy(teil, 0, neu, HookOffset, teil.Length);
                        Console.WriteLine(L.T($"  {teil.Length} Byte ab 0xFFF717B4 ersetzt (kein Doppelstart, BMW-Programm wird ueberschrieben).", $"  {teil.Length} bytes replaced at 0xFFF717B4 (no dual boot, the BMW program is overwritten)."));
                    }

                    var sign = new Checksums_Signatures();
                    Console.WriteLine(L.T("  Rechne Pruefsumme + Signatur neu (gegen das gerade gelesene MPC) ...", "  Recalculating checksum + signature (using the MPC contents) ..."));
                    neu = sign.CorrectProgramChecksums(neu, mpc);
                    neu = sign.SignMS45Program(neu, mpc);

                    string installBackup = Path.Combine(outDir, zurueck ? L.T($"{ts}_BMW_wird_geschrieben.bin", $"{ts}_BMW_to_write.bin") : L.T($"{ts}_MS45.2_wird_geschrieben.bin", $"{ts}_MS45.2_to_write.bin"));
                    File.WriteAllBytes(installBackup, neu);
                    Console.WriteLine(L.T($"  Fertiges Abbild lokal gespeichert: {installBackup}", $"  Finished image saved locally: {installBackup}"));
                    
                    Console.WriteLine();
                    if (!SchreibenBestaetigt())
                    {
                        Console.WriteLine(L.T("Abgebrochen auf Wunsch - nichts geschrieben.", "Cancelled on request - nothing written."));
                        return 0;
                    }

                    Console.WriteLine();
                    Console.WriteLine("== SecurityAccess ==");
                    byte[] seriennummer = kl.LeseSeriennummerFuerSecurityAccess();
                    // Vor dem Loeschen: gehoert die Sicherung zu diesem Steuergeraet?
                    string inDatei = Seriennummer(flash);
                    if (inDatei != null && !inDatei.EndsWith(System.Text.Encoding.ASCII.GetString(seriennummer), StringComparison.Ordinal))
                        throw new InvalidOperationException(L.T("Diese Sicherung stammt von einem ANDEREN Steuergeraet (Seriennummer passt nicht).", "This backup is from a DIFFERENT ECU (serial number does not match)."));
                    kl.SecurityAccessLevel3(seriennummer); // noch bei 9600 Baud ...
                    kl.UmschaltenAuf115200();              // ... erst danach Programmiermodus

                    Console.WriteLine();
                    Console.WriteLine(L.T("== Loesche Flash ==  (ab hier Strom und Kabel nicht trennen)", "== Erasing flash ==  (do not disconnect power or cable from now on)"));
                    loeschenBegonnen = true;
                    kl.FlashLoeschen();

                    Console.WriteLine();
                    Console.WriteLine(L.T("== Schreibe externes Programm ==", "== Writing external program =="));
                    kl.SchreibeExternenFlash(neu, (done, total) => Console.Write($"\r  {done * 100 / total,3}%"));
                    Console.WriteLine();

                    Console.WriteLine(L.T("== Schreibe internes (MPC-)Programm ==", "== Writing internal (MPC) program =="));
                    kl.SchreibeInternenFlash(mpc, (done, total) => Console.Write($"\r  {done * 100 / total,3}%"));
                    Console.WriteLine();

                    Console.WriteLine();
                    Console.WriteLine(L.T("== Abschluss ==", "== Finishing =="));
                    kl.UmschaltenAuf9600();
                    try { Console.WriteLine(L.T("Programmierstatus: ", "Programming status: ") + BitConverter.ToString(kl.ProgrammierStatus())); }
                    catch (Exception ex) { Console.WriteLine(L.T("Programmierstatus nicht lesbar: ", "Programming status not readable: ") + ex.Message); }
                    Console.WriteLine(L.T("Pruefe Signatur ...", "Checking signature ..."));
                    try
                    {
                        kl.SignaturPruefen();
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine(L.T("SIGNATURPRUEFUNG FEHLGESCHLAGEN: ", "SIGNATURE CHECK FAILED: ") + ex.Message);
                        Console.WriteLine(Rettung);
                        return 2;
                    }
                    kl.Reset();
                    Geschrieben = true;
                    Console.WriteLine();
                    Console.WriteLine(L.T("Fertig. Geschrieben und das Steuergeraet wurde zurueckgesetzt.", "Done. Written, and the ECU has been reset."));
                    if (abbildPfad != null && !PruefeStartMs452(kl))
                        return 2;
                }
                return 0;
            }
            catch (Exception ex)
            {
                Console.WriteLine();
                Console.WriteLine(L.T("ABGEBROCHEN: ", "ABORTED: ") + ex.Message);
                if (loeschenBegonnen)
                {
                    Console.WriteLine(L.T("Das Loeschen war schon begonnen.", "Erasing had already started."));
                    Console.WriteLine(Rettung);
                }
                else if (schreiben)
                {
                    Console.WriteLine(L.T("Es wurde noch NICHTS geloescht oder geschrieben. Zuendung 10 s aus und wieder an.", "NOTHING has been erased or written yet. Ignition off for 10 s, then on again."));
                }
                return 2;
            }
        }

        /// <summary>true, wenn der letzte Aufruf von Run bis zum Reset geschrieben hat.</summary>
        internal static bool Geschrieben;

        internal const int HookOffset = 0x717B4;
        internal const int TeilLaenge = 396616;
        const string TeilSha256 = "09f9ced60716ea8bb73cbd3d7bc50eff03d7d5a6a91203b55625cc8824c58e32";
        internal const uint TeilStand = 2027010202;
        static string Rettung => L.T("Zuendung 10 s aus und wieder an. Ohne gueltiges Programm bleibt der Startcode im\n" +
            "Programmiermodus; dann mit --zurueck und den ..._vor_Installation_... Dateien BMW zurueckschreiben.\n" +
            "(Im Emulator geprueft, nicht am Geraet. Letzter Ausweg: BDM.)",
            "Ignition off for 10 s, then on again. Without a valid program the boot code stays in\n" +
            "programming mode; then use --restore with the ..._before_install_... files to write BMW back.\n" +
            "(Checked in the emulator, not on hardware. Last resort: BDM.)");

        // Tasten, die waehrend des langen Auslesens gedrueckt wurden, duerfen die Frage nicht
        // beantworten. Deshalb erst den Puffer leeren und nur "ja" oder "nein" gelten lassen.
        static bool SchreibenBestaetigt()
        {
            if (!Console.IsInputRedirected)
                while (Console.KeyAvailable)
                    Console.ReadKey(true);
            while (true)
            {
                Console.Write(L.T("Jetzt wirklich auf das Steuergeraet schreiben? [ja/nein]: ", "Really write to the ECU now? [yes/no]: "));
                string antwort = Console.ReadLine();
                if (antwort == null)
                    return false;
                if (Ist(antwort.Trim(), "ja", "yes"))
                    return true;
                if (Ist(antwort.Trim(), "nein", "no"))
                    return false;
                Console.WriteLine(L.T("  Bitte ja oder nein eingeben.", "  Please type yes or no."));
            }
        }

        static bool Ist(string s, string a, string b) =>
            string.Equals(s, a, StringComparison.OrdinalIgnoreCase) || string.Equals(s, b, StringComparison.OrdinalIgnoreCase);

        /// <summary>Fruehere, ausgelieferte Ausgaben: duerfen zum Zuruecksetzen auf einen aelteren Stand geschrieben werden.</summary>
        static readonly string[][] Aeltere =
        {
            new[] { "396616", "096ae65c3950c383c05aeaa7f5301c502ecabb55556f629eeb2643b4002539ca", "v0.33.0, 02.01.2027" },
            new[] { "396504", "33a1ed68a9bd0f92eb23b3e3761b9511dd70007e4c999740273e3d1d1c289468", "erste Ausgabe / first build, 02.01.2027" },
        };

        /// <summary>Bekannte MS45.2-Datei? "" = die aktuelle dieses Pakets, sonst Bezeichnung der aelteren, null = unbekannt.</summary>
        internal static string Ausgabe(byte[] teil)
        {
            string sha;
            using (var s = System.Security.Cryptography.SHA256.Create())
                sha = BitConverter.ToString(s.ComputeHash(teil)).Replace("-", "").ToLowerInvariant();
            if (teil.Length == TeilLaenge && sha == TeilSha256) return "";
            foreach (string[] a in Aeltere)
                if (teil.Length.ToString() == a[0] && sha == a[1]) return a[2];
            return null;
        }

        internal static void PruefeTeil(byte[] teil)
        {
            if (Ausgabe(teil) == null)
                throw new InvalidOperationException(L.T("Das ist nicht die gepruefte MS45.2-Datei (Laenge oder SHA-256 passt nicht).", "This is not the verified MS45.2 file (length or SHA-256 mismatch)."));
        }

        /// <summary>Sicherung bzw. frisch gelesener Stand: muss BMW 0044570LO02S sein, sonst wuerde
        /// MS45.2 nicht starten bzw. kein BMW-Programm zurueckgeschrieben.</summary>
        internal static void PruefeSicherung(byte[] flash, byte[] mpc)
        {
            if (flash.Length != 0x100000)
                throw new InvalidOperationException(L.T($"Flash-Datei hat {flash.Length} Byte, erwartet 1048576.", $"Flash file has {flash.Length} bytes, expected 1048576."));
            if (mpc.Length != KLine.InternLength)
                throw new InvalidOperationException(L.T($"MPC-Datei hat {mpc.Length} Byte, erwartet {KLine.InternLength}.", $"MPC file has {mpc.Length} bytes, expected {KLine.InternLength}."));
            string stand = System.Text.Encoding.ASCII.GetString(flash, 0x6031C, 12);
            if (stand != "0044570LO02S")
                throw new InvalidOperationException(L.T("Programmstand ist nicht 0044570LO02S.", "Program version is not 0044570LO02S."));
            if (!IstBmwAbbild(flash))
                throw new InvalidOperationException(L.T("Diese Datei enthaelt schon MS45.2 und ist KEINE BMW-Sicherung. Bitte die Sicherung von der ersten Installation nehmen.",
                                                        "This file already contains MS45.2 and is NOT a BMW backup. Please use the backup from the first installation."));
        }

        /// <summary>Seriennummer (9 Zeichen, wie SID 1A 89) aus einem 1-MB-Abbild; null = nicht vorhanden.
        /// Der Bereich liegt ausserhalb dessen, was dieses Programm schreibt.</summary>
        internal static string Seriennummer(byte[] flash)
        {
            const int ort = 0x1F98E;
            for (int i = 0; i < 9; i++)
                if (flash[ort + i] < 0x30 || flash[ort + i] > 0x5A) return null;
            return System.Text.Encoding.ASCII.GetString(flash, ort, 9);
        }

        /// <summary>Am Einsprung von MS45.2 steht noch der BMW-Befehl.</summary>
        internal static bool IstBmwAbbild(byte[] flash) =>
            flash[HookOffset] == 0x38 && flash[HookOffset + 1] == 0 && flash[HookOffset + 2] == 0 && flash[HookOffset + 3] == 0;

        /// <summary>Vorhandene Dateien statt Volllesen: Stichproben aus Programm (extern 0x60000-0xFFF3F
        /// und MPC) muessen byteidentisch zum Geraet sein.</summary>
        static void VergleicheMitGeraet(KLine kl, byte[] flash, byte[] mpc)
        {
            Console.WriteLine();
            Console.WriteLine(L.T("== Vergleiche deine Dateien stichprobenartig mit dem Geraet ==", "== Spot-checking your files against the ECU =="));
            Vergleiche(kl, KLine.AreaRomx, flash, 0x6031C, 12);
            Stichproben(kl, KLine.AreaRomx, flash, KLine.ExternOffset, KLine.ExternOffset + KLine.ExternLength, 160);
            Stichproben(kl, KLine.AreaLar, mpc, 0, KLine.InternLength, 96);
            Console.WriteLine(L.T("\r  alle Stichproben gleich.", "\r  all samples match."));
        }

        static void Stichproben(KLine kl, byte area, byte[] datei, int von, int bis, int anzahl)
        {
            const int n = 128;
            for (int i = 0; i < anzahl; i++)
            {
                Console.Write($"\r  {(area == KLine.AreaRomx ? "extern" : "MPC")} {i + 1}/{anzahl}   ");
                Vergleiche(kl, area, datei, von + (int)((long)(bis - von - n) * i / (anzahl - 1)), n);
            }
        }

        static void Vergleiche(KLine kl, byte area, byte[] datei, int adresse, int n)
        {
            byte[] g = kl.ReadMemoryChunk(area, (uint)adresse, n);
            for (int k = 0; k < n; k++)
                if (g[k] != datei[adresse + k])
                    throw new InvalidOperationException(L.T($"Datei und Geraet unterscheiden sich ({(area == KLine.AreaRomx ? "Flash" : "MPC")} ", $"File and ECU differ ({(area == KLine.AreaRomx ? "Flash" : "MPC")} ") +
                        L.T($"0x{adresse + k:X}). Diese Dateien nicht verwenden - ohne --flash-backup/--mpc-backup neu lesen.", $"0x{adresse + k:X}). Do not use these files - read again without --flash-backup/--mpc-backup."));
        }

        /// <summary>Aus MS45.2 (38400 Baud) in den Programmiermodus des Startcodes (9600 Baud).
        /// Antwortet nichts auf 38400, steht das Geraet evtl. schon im Programmiermodus.</summary>
        internal static void InDenProgrammiermodus(KLine kl)
        {
            Console.WriteLine(L.T("== MS45.2 in den Programmiermodus schicken (38400 Baud) ==", "== Sending MS45.2 into programming mode (38400 baud) =="));
            kl.SetBaud(38400);
            bool ok = false;
            try
            {
                byte[] r = kl.RequestWithRetry(new byte[] { 0x31, 0x09, 0x4C, 0x44 }, 3, 300);
                ok = r.Length >= 1 && r[0] == 0x71;
            }
            catch (NegativeResponseException)
            {
                throw new InvalidOperationException(L.T("MS45.2 lehnt ab (Motor dreht oder Speichern laeuft). Nichts geschrieben.", "MS45.2 refuses (engine turning or save in progress). Nothing written."));
            }
            catch (Exception ex)
            {
                if (!(ex is TimeoutException || ex is IOException)) throw;
            }
            if (ok)
            {
                Console.WriteLine(L.T("  angenommen.", "  accepted."));
                System.Threading.Thread.Sleep(2000);
            }
            else
            {
                Console.WriteLine(L.T("  keine Antwort - versuche den Programmiermodus direkt.", "  no response - trying programming mode directly."));
                System.Threading.Thread.Sleep(6000);
            }
            kl.SetBaud(9600);
            kl.Ident();
            Console.WriteLine(L.T("  Programmiermodus antwortet auf 9600 Baud.", "  Programming mode responds at 9600 baud."));
        }

        /// <summary>Nach dem Neustart: meldet sich MS45.2?</summary>
        static bool PruefeStartMs452(KLine kl)
        {
            Console.WriteLine();
            Console.WriteLine(L.T("== Laeuft MS45.2? (38400 Baud) ==", "== Is MS45.2 running? (38400 baud) =="));
            System.Threading.Thread.Sleep(3000);
            kl.SetBaud(38400);
            try
            {
                byte[] r = kl.RequestWithRetry(new byte[] { 0x1A, 0x80 }, 5, 500);
                string name = r.Length >= 10 ? System.Text.Encoding.ASCII.GetString(r, 2, 8) : "";
                if (name == "MS45FW01")
                {
                    uint stand = Update.Stand(kl);
                    Console.WriteLine(L.T($"  JA: {name}, Version {r[10]}, Stand {Update.StandText(stand)}.", $"  YES: {name}, version {r[10]}, build {Update.StandText(stand)}."));
                    return true;
                }
                Console.WriteLine(L.T("  Unerwartete Antwort: ", "  Unexpected response: ") + BitConverter.ToString(r));
            }
            catch (Exception ex)
            {
                Console.WriteLine(L.T("  Keine Antwort: ", "  No response: ") + ex.Message);
            }
            Console.WriteLine(L.T("  Zuendung 10 s aus und wieder an, dann --zurueck versuchen.", "  Ignition off for 10 s, then on again, then try --restore."));
            return false;
        }
    }
}
