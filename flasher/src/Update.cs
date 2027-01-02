using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;

namespace MS45X_Standalone
{
    /// <summary>
    /// MS45.2 auf MS45.2 aktualisieren, ohne Umweg ueber BMW: Einstellungen aus dem Geraet lesen, neues Programm
    /// zusammen mit der BMW-Sicherung schreiben (wie beim Rueckweg, nur mit eingesetzter MS45.2), danach die
    /// Einstellungen wieder laden. Das Schreiben loescht den Kennfeldspeicher, deshalb dieser Umweg.
    /// </summary>
    static class Update
    {
        const string Kopf = "MS452CFG";

        /// <summary>Ausgabestand aus der Antwort auf 1A 80; 0 = Firmware ohne Angabe (vor 02.01.2027, zweite Ausgabe).</summary>
        internal static uint Stand(KLine kl)
        {
            try
            {
                byte[] r = kl.RequestWithRetry(new byte[] { 0x1A, 0x81 }, 3, 300);
                return r.Length >= 6 ? (uint)(r[2] << 24 | r[3] << 16 | r[4] << 8 | r[5]) : 0;
            }
            catch (NegativeResponseException) { return 0; }
        }

        internal static string StandText(uint s) =>
            s == 0 ? L.T("ohne Angabe (aelter)", "unknown (older)") : $"{s / 100 % 100:00}.{s / 10000 % 100:00}.{s / 1000000} ({s % 100})";

        static byte[] Ident(KLine kl)
        {
            kl.SetBaud(38400);
            byte[] r = kl.RequestWithRetry(new byte[] { 0x1A, 0x80 }, 5, 300);
            if (r.Length < 13 || System.Text.Encoding.ASCII.GetString(r, 2, 8) != "MS45FW01")
                throw new IOException(L.T("Auf dem Geraet laeuft nicht MS45.2.", "The ECU is not running MS45.2."));
            return r;
        }

        static byte[] LiesKonfig(KLine kl, int laenge)
        {
            var d = new byte[laenge];
            for (int off = 0; off < laenge; off += 200)
            {
                int n = Math.Min(200, laenge - off);
                byte[] r = kl.RequestWithRetry(new byte[] { 0x23, 0, (byte)(off >> 8), (byte)off, (byte)n }, 3, 200);
                if (r.Length != n + 1)
                    throw new IOException(L.T("Einstellungen unvollstaendig gelesen.", "Settings only partly read."));
                Array.Copy(r, 1, d, off, n);
            }
            return d;
        }

        static ushort Crc(byte[] d)
        {
            int c = 0xFFFF;
            foreach (byte b in d)
            {
                c ^= b << 8;
                for (int i = 0; i < 8; i++)
                    c = ((c & 0x8000) != 0 ? c << 1 ^ 0x1021 : c << 1) & 0xFFFF;
            }
            return (ushort)c;
        }

        internal static int Ablauf(string port, string bin, string sicherung)
        {
            Directory.CreateDirectory(sicherung);
            string log = Path.Combine(sicherung, "ms45x_assistent_log.txt"), datei, seriennummer;
            try
            {
                Program.PruefeTeil(File.ReadAllBytes(bin));
                using (var kl = new KLine(port, log))
                {
                    byte[] id = Ident(kl);
                    Console.WriteLine();
                    Console.WriteLine(L.T("== Sichere deine Einstellungen ==", "== Saving your settings =="));
                    byte[] cfg = LiesKonfig(kl, id[11] << 8 | id[12]);
                    datei = Path.Combine(sicherung, DateTime.Now.ToString("yyyyMMdd_HHmmss") + L.T("_Einstellungen", "_settings") + $"_V{id[10]}.cfg");
                    File.WriteAllBytes(datei, System.Text.Encoding.ASCII.GetBytes(Kopf).Concat(new[] { id[10] }).Concat(cfg).ToArray());
                    Console.WriteLine(L.T("  gespeichert: ", "  saved: ") + datei);
                    Program.InDenProgrammiermodus(kl);
                    seriennummer = kl.Seriennummer();
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine(L.T("ABGEBROCHEN: ", "ABORTED: ") + ex.Message);
                Console.WriteLine(L.T("Es wurde NICHTS geschrieben. Zuendung 10 s aus und wieder an.", "NOTHING has been written. Ignition off for 10 s, then on again."));
                return 2;
            }

            string flash = Assistent.SicherungWaehlen(seriennummer);
            if (flash == null)
                return 1;
            int rc = Program.Run(new[] { port, "--update", bin, "--flash-backup", flash, "--mpc-backup", Assistent.MpcZu(flash), "--out", sicherung });
            if (!Program.Geschrieben || rc != 0)
            {
                Console.WriteLine();
                Console.WriteLine(L.T("Deine Einstellungen liegen in: ", "Your settings are in: ") + datei);
                Console.WriteLine(L.T("Zurueckladen, sobald MS45.2 laeuft: MS45X_Standalone.exe " + port + " --konfig \"<diese Datei>\"",
                                      "Reload once MS45.2 is running: MS45X_Standalone.exe " + port + " --config \"<this file>\""));
                return rc;
            }
            return KonfigZurueck(port, datei, log);
        }

        internal static int KonfigZurueck(string port, string datei, string log)
        {
            try
            {
                byte[] roh = File.ReadAllBytes(datei);
                if (roh.Length < 10 || System.Text.Encoding.ASCII.GetString(roh, 0, 8) != Kopf)
                    throw new InvalidOperationException(L.T("Das ist keine Einstellungsdatei dieses Programms.", "This is not a settings file of this program."));
                int version = roh[8];
                byte[] cfg = roh.Skip(9).ToArray();
                Console.WriteLine();
                Console.WriteLine(L.T("== Lade deine Einstellungen zurueck ==", "== Restoring your settings =="));
                using (var kl = new KLine(port, log))
                {
                    byte[] id = Ident(kl);
                    if (id[10] != version || (id[11] << 8 | id[12]) != cfg.Length)
                        throw new InvalidOperationException(L.T($"Die Firmware hat Version {id[10]}, die Datei Version {version}. Bitte die Werte im Tuner neu laden.",
                                                               $"The firmware is version {id[10]}, the file version {version}. Please load your values again in the tuner."));
                    ushort crc = Crc(cfg);
                    byte[] r = kl.RequestWithRetry(new byte[] { 0x31, 5, (byte)version, (byte)(cfg.Length >> 8), (byte)cfg.Length, (byte)(crc >> 8), (byte)crc }, 3, 300);
                    var ende = DateTime.Now.AddSeconds(150);
                    while (r[2] == 0)                                  // Speicher wird erst geloescht
                    {
                        if (DateTime.Now > ende)
                            throw new IOException(L.T("Kennfeldspeicher wird nicht bereit.", "Map memory does not become ready."));
                        Thread.Sleep(200);
                        r = kl.RequestWithRetry(new byte[] { 0x31, 7 }, 3, 300);
                    }
                    for (int i = 0; i < cfg.Length; i += 128)
                    {
                        var block = new List<byte> { 0x36, (byte)(i >> 8), (byte)i };
                        block.AddRange(cfg.Skip(i).Take(128));
                        kl.RequestWithRetry(block.ToArray(), 3, 200);
                        Console.Write($"\r  {Math.Min(i + 128, cfg.Length) * 100 / cfg.Length,3}%");
                    }
                    Console.WriteLine();
                    kl.RequestWithRetry(new byte[] { 0x31, 6 }, 3, 300);
                    for (int versuch = 0; versuch < 8; versuch++)      // nach dem Neustart vergleichen
                    {
                        Thread.Sleep(1500);
                        try
                        {
                            if (LiesKonfig(kl, cfg.Length).SequenceEqual(cfg))
                            {
                                Console.WriteLine(L.T("  Einstellungen sind wieder auf dem Geraet (verglichen).", "  Settings are back on the ECU (verified)."));
                                Console.WriteLine(L.T("  Lernwerte und Fehlerspeicher wurden dabei geloescht.", "  Learned values and fault memory were cleared."));
                                return 0;
                            }
                        }
                        catch (Exception ex) when (ex is TimeoutException || ex is IOException || ex is NegativeResponseException) { }
                    }
                    throw new IOException(L.T("Vergleich nach dem Neustart schlaegt fehl.", "Comparison after restart failed."));
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine();
                Console.WriteLine(L.T("EINSTELLUNGEN NICHT GELADEN: ", "SETTINGS NOT RESTORED: ") + ex.Message);
                Console.WriteLine(L.T("Das Geraet laeuft mit Werkseinstellungen. Nicht starten, erst die Einstellungen laden:", "The ECU runs on factory defaults. Do not start the engine before loading your settings:"));
                Console.WriteLine($"  MS45X_Standalone.exe {port} {L.T("--konfig", "--config")} \"{datei}\"");
                return 2;
            }
        }
    }
}
