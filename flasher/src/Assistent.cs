using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Ports;
using System.Linq;
using System.Runtime.InteropServices;

namespace MS45X_Standalone
{
    /// <summary>
    /// Gefuehrter Ablauf beim Start ohne Angaben (Doppelklick): COM-Port und Zustand selbst erkennen,
    /// passende Sicherung anhand der Seriennummer selbst finden, Menue. Geschrieben wird ueber
    /// denselben Ablauf wie mit den Kommandozeilen-Angaben (Program.Run).
    /// </summary>
    static class Assistent
    {
        enum Zustand { Nichts, Bmw, Ms452 }

        static string Ordner => AppDomain.CurrentDomain.BaseDirectory;

        public static int Start()
        {
            int rc = 2;
            try { rc = Ablauf(); }
            catch (Exception ex)
            {
                Console.WriteLine();
                Console.WriteLine(L.T("ABGEBROCHEN: ", "ABORTED: ") + ex.Message);
            }
            Console.WriteLine();
            Console.Write(L.T("Enter druecken zum Beenden ...", "Press Enter to close ..."));
            Console.ReadLine();
            return rc;
        }

        static int Ablauf()
        {
            string port;
            Zustand z;
            while (true)
            {
                z = Suche(out port);
                if (z != Zustand.Nichts) break;
                Console.WriteLine();
                Console.WriteLine(L.T("Kein Steuergeraet gefunden. Bitte pruefen:", "No ECU found. Please check:"));
                Console.WriteLine(L.T("  1. K-Line-Kabel am PC und am Steuergeraet", "  1. K-line cable connected to PC and ECU"));
                Console.WriteLine(L.T("  2. 12 V am Steuergeraet, Zuendung (Kl.15) an", "  2. 12 V on the ECU, ignition (terminal 15) on"));
                Console.WriteLine(L.T("  3. Andere Diagnoseprogramme (INPA, TunerPro, Logger, Tuner) geschlossen", "  3. Other diagnostic programs (INPA, TunerPro, logger, tuner) closed"));
                Console.WriteLine(L.T("  Bei Abbruch waehrend des Schreibens: Zuendung 10 s aus und wieder an.", "  After an interrupted write: ignition off for 10 s, then on again."));
                if (Frage(L.T("Enter = erneut suchen, 0 = beenden: ", "Enter = search again, 0 = quit: ")) == "0") return 1;
            }

            Console.WriteLine();
            Console.WriteLine(z == Zustand.Ms452
                ? L.T($"Gefunden an {port}: MS45.2 (eigene Software)", $"Found on {port}: MS45.2 (own software)")
                : L.T($"Gefunden an {port}: BMW-Software oder Programmiermodus", $"Found on {port}: BMW software or programming mode"));
            Console.WriteLine();
            if (z == Zustand.Ms452)
            {
                Console.WriteLine(L.T("  Stand auf dem Geraet:  ", "  Build on the ECU:       ") + Update.StandText(standGeraet));
                Console.WriteLine(L.T("  Stand dieses Pakets:   ", "  Build of this package:  ") + Update.StandText(Program.TeilStand));
                Console.WriteLine(standGeraet == Program.TeilStand ? L.T("  Das Geraet ist aktuell.", "  The ECU is up to date.")
                    : standGeraet > Program.TeilStand ? L.T("  Das Geraet ist NEUER als dieses Paket. Bitte das aktuelle Paket laden.", "  The ECU is NEWER than this package. Please download the current one.")
                    : L.T("  Es gibt ein Update.", "  An update is available."));
                Console.WriteLine();
                Console.WriteLine(L.T("  2 = MS45.2 aktualisieren (Einstellungen werden gesichert und wieder geladen)", "  2 = Update MS45.2 (settings are saved and restored)"));
            }
            if (z == Zustand.Bmw)
            {
                Console.WriteLine(L.T("  1 = Nur auslesen (Sicherung), nichts wird veraendert", "  1 = Read only (backup), nothing is changed"));
                Console.WriteLine(L.T("  2 = MS45.2 aufspielen (liest vorher automatisch eine Sicherung)", "  2 = Install MS45.2 (reads a backup first)"));
            }
            Console.WriteLine(L.T("  3 = Zurueck zu BMW (Sicherung wird automatisch gesucht)", "  3 = Back to BMW (backup is found automatically)"));
            Console.WriteLine(L.T("  0 = Beenden", "  0 = Quit"));
            string wahl = Frage(L.T("Auswahl: ", "Choice: "));
            string sicherung = Path.Combine(Ordner, L.T("Sicherung", "backup"));

            if (wahl == "1" && z == Zustand.Bmw)
                return Program.Run(new[] { port, "--lesen", "--out", sicherung });
            if (wahl == "2" && z != Zustand.Nichts)
            {
                string bin = FindeMs452();
                if (bin == null)
                {
                    Console.WriteLine(L.T("MS45.2_standalone_V33.bin fehlt. Bitte neben diese Datei legen: ", "MS45.2_standalone_V33.bin is missing. Please put it next to this program: ") + Ordner);
                    return 2;
                }
                if (z == Zustand.Ms452)
                    return Update.Ablauf(port, bin, sicherung);
                return Program.Run(new[] { port, "--ms45.2", bin, "--out", sicherung });
            }
            if (wahl == "3")
                return Zurueck(port, sicherung);
            return 1;
        }

        static string Frage(string text)
        {
            Console.Write(text);
            string s = Console.ReadLine();
            return s == null ? "0" : s.Trim();
        }

        static uint standGeraet;

        static Zustand Suche(out string port)
        {
            port = null;
            string[] ports = SerialPort.GetPortNames().Distinct().OrderBy(p => p).ToArray();
            if (ports.Length == 0)
            {
                Console.WriteLine(L.T("Kein COM-Port vorhanden - Kabel einstecken (Treiber installiert?).", "No COM port - plug in the cable (driver installed?)."));
                return Zustand.Nichts;
            }
            foreach (string p in ports)
            {
                Console.WriteLine(L.T($"Suche Steuergeraet an {p} ...", $"Looking for the ECU on {p} ..."));
                try
                {
                    using (var kl = new KLine(p, null, 9600, 700))
                    {
                        if (Antwortet(kl) != null) { port = p; return Zustand.Bmw; }
                        kl.SetBaud(38400, 700);
                        byte[] r = Antwortet(kl);
                        if (r != null && r.Length >= 10 && System.Text.Encoding.ASCII.GetString(r, 2, 8) == "MS45FW01")
                        {
                            port = p;
                            standGeraet = Update.Stand(kl);
                            return Zustand.Ms452;
                        }
                    }
                }
                catch (Exception ex) { Console.WriteLine($"  {p}: {ex.Message}"); }
            }
            return Zustand.Nichts;
        }

        static byte[] Antwortet(KLine kl)
        {
            try { return kl.RequestWithRetry(new byte[] { 0x1A, 0x80 }, 2, 300); }
            catch (Exception ex) when (ex is TimeoutException || ex is IOException || ex is NegativeResponseException) { return null; }
        }

        static string FindeMs452()
        {
            foreach (string f in Dateien(Ordner, "*.bin", 2))
                if (new FileInfo(f).Length == Program.TeilLaenge)
                    return f;
            return null;
        }

        static IEnumerable<string> Dateien(string ordner, string muster, int tiefe)
        {
            string[] f = new string[0], u = new string[0];
            try { f = Directory.GetFiles(ordner, muster); u = Directory.GetDirectories(ordner); }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException) { }
            foreach (string x in f) yield return x;
            if (tiefe > 0)
                foreach (string d in u)
                    foreach (string x in Dateien(d, muster, tiefe - 1)) yield return x;
        }

        /// <summary>Alle vollstaendigen BMW-Sicherungen DIESES Geraets im Programmordner, neueste zuerst.</summary>
        static List<string> Sicherungen(string seriennummer)
        {
            var treffer = new List<string>();
            foreach (string f in Dateien(Ordner, "*_Flash.bin", 3))
            {
                string m = MpcZu(f);
                try
                {
                    if (!File.Exists(m)) continue;
                    byte[] flash = File.ReadAllBytes(f), mpc = File.ReadAllBytes(m);
                    Program.PruefeSicherung(flash, mpc);
                    if (Program.Seriennummer(flash) == seriennummer && Program.IstBmwAbbild(flash))
                        treffer.Add(f);
                }
                catch (Exception) { }
            }
            return treffer.OrderByDescending(File.GetLastWriteTimeUtc).ToList();
        }

        internal static string MpcZu(string flashPfad) =>
            flashPfad.Substring(0, flashPfad.Length - "Flash.bin".Length) + "MPC.bin";

        /// <summary>Passende BMW-Sicherung suchen, sonst erfragen; null = abgebrochen.</summary>
        internal static string SicherungWaehlen(string seriennummer)
        {
            List<string> treffer = Sicherungen(seriennummer);
            string flashPfad;
            if (treffer.Count > 0)
            {
                flashPfad = treffer[0];
                Console.WriteLine(L.T("Passende Sicherung gefunden", "Matching backup found") +
                    (treffer.Count > 1 ? L.T($" ({treffer.Count} Stueck, die neueste wird genommen)", $" ({treffer.Count} of them, using the newest)") : "") + ":");
                Console.WriteLine("  " + flashPfad);
                Console.WriteLine(L.T("  vom ", "  dated ") + File.GetLastWriteTime(flashPfad).ToString("dd.MM.yyyy HH:mm"));
            }
            else
            {
                Console.WriteLine(L.T("Keine passende Sicherung im Programmordner gefunden: ", "No matching backup found in the program folder: ") + Ordner);
                flashPfad = Frage(L.T("Die ..._Flash.bin hier ins Fenster ziehen und Enter (0 = beenden): ", "Drag the ..._Flash.bin into this window and press Enter (0 = quit): ")).Trim(new[] { '"' });
                if (flashPfad == "0" || !flashPfad.EndsWith("Flash.bin", StringComparison.OrdinalIgnoreCase) || !File.Exists(flashPfad) || !File.Exists(MpcZu(flashPfad)))
                {
                    Console.WriteLine(L.T("Nichts geschrieben. Zuendung 10 s aus und wieder an.", "Nothing written. Ignition off for 10 s, then on again."));
                    return null;
                }
            }
            return flashPfad;
        }

        static int Zurueck(string port, string sicherung)
        {
            Directory.CreateDirectory(sicherung);
            string seriennummer;
            using (var kl = new KLine(port, Path.Combine(sicherung, "ms45x_assistent_log.txt")))
            {
                Program.InDenProgrammiermodus(kl);
                seriennummer = kl.Seriennummer();
            }
            Console.WriteLine();
            Console.WriteLine(L.T("Seriennummer des Steuergeraets: ", "ECU serial number: ") + seriennummer);
            string flashPfad = SicherungWaehlen(seriennummer);
            if (flashPfad == null)
                return 1;
            return Program.Run(new[] { port, "--zurueck", "--flash-backup", flashPfad, "--mpc-backup", MpcZu(flashPfad), "--out", sicherung });
        }

        // ---------- Windows: Ruhezustand und "Markieren haelt das Programm an" verhindern ----------
        [DllImport("kernel32.dll")] static extern uint SetThreadExecutionState(uint flags);
        [DllImport("kernel32.dll")] static extern IntPtr GetStdHandle(int handle);
        [DllImport("kernel32.dll")] static extern bool GetConsoleMode(IntPtr handle, out uint mode);
        [DllImport("kernel32.dll")] static extern bool SetConsoleMode(IntPtr handle, uint mode);

        public static void WindowsAbsichern()
        {
            try
            {
                SetThreadExecutionState(0x80000001); // ES_CONTINUOUS | ES_SYSTEM_REQUIRED
                IntPtr ein = GetStdHandle(-10);
                uint mode;
                if (GetConsoleMode(ein, out mode))
                    SetConsoleMode(ein, (mode & ~0x40u) | 0x80u); // QuickEdit aus, ENABLE_EXTENDED_FLAGS
            }
            catch (Exception ex) when (ex is DllNotFoundException || ex is EntryPointNotFoundException) { }
        }
    }
}
