using System;
using System.Diagnostics;
using System.IO;
using System.IO.Ports;
using System.Threading;

namespace MS45X_Standalone
{
    /// <summary>
    /// Eigenes, von Ediabas/BMW-.prg unabhaengiges K-Line-Protokoll fuer die MS45.1.
    ///
    /// Rahmen: B8 12 F1 &lt;LEN&gt; &lt;Daten...&gt; &lt;XOR-Pruefsumme&gt;.
    /// Anfrage (Tester->ECU): Ziel=0x12, Quelle=0xF1. Antwort laeuft umgekehrt, wird hier aber
    /// nur gelesen, nicht gebaut.
    ///
    /// Hinweis: Bei mehreren SID-0x31-Diensten (Schluessel senden,
    /// Loeschen, Signaturpruefung) antwortet das Geraet auf den ersten Versuch oft mit NRC 0x23
    /// ("routineNotCompleteOrServiceInProgress") oder gar nicht - das Geraet ist schlicht noch
    /// mit der vorherigen Operation beschaeftigt. RequestWithRetry() wiederholt automatisch.
    /// </summary>
    class NegativeResponseException : Exception
    {
        public byte Sid;
        public byte Nrc;
        public NegativeResponseException(byte sid, byte nrc)
            : base(L.T($"Negative Antwort auf SID 0x{sid:X2}: NRC 0x{nrc:X2}", $"Negative response to SID 0x{sid:X2}: NRC 0x{nrc:X2}"))
        {
            Sid = sid;
            Nrc = nrc;
        }
    }

    class KLine : IDisposable
    {
        const byte EcuAddr = 0x12;
        const byte TesterAddr = 0xF1;

        public const byte AreaRomx = 0x02; // externer Flash
        public const byte AreaLar = 0x00;  // interner MPC-Flash

        SerialPort port;

        // Aus dem erfolgreichen Mitschnitt (ifh.trc): EdiabasLib-Konzept 0x010D, 9600 Baud, 8E1,
        // keine Initialisierung, DTR/RTS aus, 25 ms Pause zwischen Antwort und naechster Anfrage.
        const int PauseNachAntwortMs = 25;
        StreamWriter log;
        // Schnelles Lesen (125000 Baud): kleinere Pause, Telegramme werden nicht einzeln protokolliert.
        int pauseMs = PauseNachAntwortMs;
        bool schnell;
        public bool Schnell => schnell;
        readonly Stopwatch seitAntwort = new Stopwatch();

        public KLine(string comPort, string logPath = null, int baud = 9600, int timeoutMs = 1000)
        {
            port = new SerialPort(comPort, baud, Parity.Even, 8, StopBits.One);
            port.ReadTimeout = timeoutMs;
            port.WriteTimeout = timeoutMs;
            port.Open();
            if (logPath != null)
            {
                log = new StreamWriter(logPath, false) { AutoFlush = true };
                log.WriteLine($"{DateTime.Now:yyyy-MM-dd HH:mm:ss}  {comPort} {baud} 8E1");
            }
        }

        void Log(string text, byte[] data = null, int count = -1)
        {
            if (log == null || (schnell && data != null && (text == "Send" || text == "Echo" || text == "Resp" || text == "    "))) return;
            if (data != null) text += " " + BitConverter.ToString(data, 0, count < 0 ? data.Length : count).Replace('-', ' ');
            log.WriteLine(DateTime.Now.ToString("HH:mm:ss.fff") + "  " + text);
        }

        public void Dispose()
        {
            if (port != null && port.IsOpen) port.Close();
            log?.Dispose();
        }

        public void SetBaud(int baud, int timeoutMs = 1000)
        {
            // Reine lokale Umkonfiguration des PC-COM-Ports (kein Telegramm) - wird erst NACH
            // dem erfolgreichen diagnose_mode-Telegramm (SID 0x10) aufgerufen.
            bool open = port.IsOpen;
            if (open) port.Close();
            port.BaudRate = baud;
            port.ReadTimeout = timeoutMs;
            port.WriteTimeout = timeoutMs;
            if (open) port.Open();
        }

        static byte[] BuildFrame(byte[] data)
        {
            byte[] f = new byte[4 + data.Length + 1];
            f[0] = 0xB8;
            f[1] = EcuAddr;
            f[2] = TesterAddr;
            f[3] = (byte)data.Length;
            Array.Copy(data, 0, f, 4, data.Length);
            byte x = 0;
            for (int i = 0; i < f.Length - 1; i++) x ^= f[i];
            f[f.Length - 1] = x;
            return f;
        }

        /// <summary>Liest genau count Byte; liefert zurueck, wie viele bis zum Timeout kamen.</summary>
        int ReadUpTo(byte[] buf, int count)
        {
            int read = 0;
            try
            {
                while (read < count)
                    read += port.Read(buf, read, count - read);
            }
            catch (TimeoutException) { }
            return read;
        }

        /// <summary>Ein Telegramm senden, Echo pruefen, Antwort lesen. Wirft bei 7F-Antwort
        /// NegativeResponseException, sonst TimeoutException/IOException mit Angabe der Stufe.</summary>
        public byte[] RawRequest(byte[] data)
        {
            byte[] frame = BuildFrame(data);
            int wartend = 0;
            // Schnell: genau warten (Thread.Sleep(1) dauert unter Windows oft 15 ms). Sonst wie bisher.
            while (seitAntwort.IsRunning && seitAntwort.Elapsed.TotalMilliseconds < pauseMs)
                if (schnell) Thread.SpinWait(200); else Thread.Sleep(1);
            port.DiscardInBuffer();
            port.Write(frame, 0, frame.Length);
            Log("Send", frame);

            byte[] echo = new byte[frame.Length];
            int n = ReadUpTo(echo, echo.Length);
            Log("Echo", echo, n);
            if (n < frame.Length)
                throw new TimeoutException(L.T($"Kein Echo ({n} von {frame.Length} Byte) - Adapter/COM-Port pruefen, ", $"No echo ({n} of {frame.Length} bytes) - check adapter/COM port, ") +
                    L.T("Steuergeraet bzw. Adapter mit 12 V versorgt?", "is the ECU / adapter powered with 12 V?"));
            for (int i = 0; i < frame.Length; i++)
                if (echo[i] != frame[i])
                    throw new IOException(L.T("Falsches Echo: ", "Wrong echo: ") + BitConverter.ToString(echo));

        naechsteAntwort:
            byte[] head = new byte[4];
            n = ReadUpTo(head, 4);
            if (n < 4)
            {
                Log("Keine Antwort, erhalten:", head, n);
                throw new TimeoutException(L.T("Echo ok, aber keine Antwort vom Steuergeraet - Zuendung (Kl.15) an? ", "Echo ok, but no response from the ECU - ignition (terminal 15) on? ") +
                    L.T("K-Line verbunden?", "K-line connected?"));
            }
            int length = head[3];
            byte[] body = new byte[length + 1]; // Daten + Pruefsumme
            n = ReadUpTo(body, body.Length);
            Log("Resp", head);
            Log("    ", body, n);
            if (n < body.Length)
                throw new TimeoutException(L.T("Antwort unvollstaendig.", "Incomplete response."));
            seitAntwort.Restart();

            byte x = 0;
            foreach (byte b in head) x ^= b;
            foreach (byte b in body) x ^= b;
            if (x != 0)
                throw new IOException(L.T("Pruefsumme der Antwort falsch.", "Response checksum wrong."));

            byte[] payload = new byte[length];
            Array.Copy(body, payload, length);
            // NRC 0x78 = "Antwort kommt noch": nicht neu senden, sondern weiterlesen.
            if (payload.Length > 2 && payload[0] == 0x7F && payload[2] == 0x78 && ++wartend <= 60)
                goto naechsteAntwort;
            if (payload.Length > 0 && payload[0] == 0x7F)
                throw new NegativeResponseException(payload[1], payload.Length > 2 ? payload[2] : (byte)0);
            return payload;
        }

        /// <summary>Wie RawRequest(), wiederholt aber automatisch bei NRC 0x21/0x23 ("busy")
        /// und bei Antwort-Timeout - genau das im Mitschnitt beobachtete Verhalten bei
        /// SecurityAccess, Loeschen und Signaturpruefung (dort bis zu ~20 Wiederholungen).</summary>
        public byte[] RequestWithRetry(byte[] data, int maxVersuche = 40, int pauseMs = 200,
            Action<int> fortschritt = null)
        {
            for (int versuch = 1; versuch <= maxVersuche; versuch++)
            {
                try
                {
                    return RawRequest(data);
                }
                catch (NegativeResponseException e) when ((e.Nrc == 0x21 || e.Nrc == 0x23) && versuch < maxVersuche)
                {
                    fortschritt?.Invoke(versuch);
                    Thread.Sleep(pauseMs);
                }
                catch (Exception e) when ((e is TimeoutException || e is IOException) && versuch < maxVersuche)
                {
                    fortschritt?.Invoke(versuch);
                    Thread.Sleep(pauseMs);
                }
            }
            return RawRequest(data); // letzter Versuch, Exception wird durchgereicht
        }

        // ---------- Ident (SID 0x22 ReadDataByCommonIdentifier) ----------
        // Format verifiziert: "22 <2-Byte Common-ID>", Antwort "62 <2-Byte Common-ID Echo>
        // <ASCII-String, 3x wiederholt>".

        /// <summary>Erste Anfrage wie EdiabasLib beim Initialisieren: SID 0x1A, Option 0x80.</summary>
        public void Ident() => RequestWithRetry(new byte[] { 0x1A, 0x80 }, 5, 200,
            v => Console.WriteLine(L.T($"  keine Antwort, Versuch {v + 1} ...", $"  no response, attempt {v + 1} ...")));

        public string ReadCommonAscii(ushort commonId)
        {
            byte[] resp = RequestWithRetry(new byte[] { 0x22, (byte)(commonId >> 8), (byte)(commonId & 0xFF) }, 3);
            string s = System.Text.Encoding.ASCII.GetString(resp, 3, resp.Length - 3);
            int third = s.Length / 3;
            return third > 0 ? s.Substring(0, third) : s;
        }

        public string HardwareReferenz() => ReadCommonAscii(0x2502);
        public string DatenReferenz() => ReadCommonAscii(0x2504);

        // ---------- Speicher lesen (SID 0x23 ReadMemoryByAddress) ----------
        // Format verifiziert: "23 <3-Byte Adresse BE, relativ zum Segment> <Bereichs-ID>
        // <Laenge, max 0xFE>". Bereichs-ID 0x02=externer Flash (ROMX), 0x00=interner MPC (LAR).
        // Antwort: "63 <Daten>" (keine Adresse in der Antwort).

        // ---------- Schnelles Lesen ----------
        // 10 81 06 <01 E8 48> = 125000 Baud, 83 03 04 01 18 14 00 = P2 2 ms / P3 12 ms (danach faellt
        // das Geraet nach 5 s ohne Anfrage in den Grundzustand 9600 zurueck). Kein SecurityAccess noetig.
        // Dieselbe Folge nutzt der MS45X-Logger am Fahrzeug.
        static readonly byte[] Baud125000Request = { 0x10, 0x81, 0x06, 0x01, 0xE8, 0x48 };
        static readonly byte[] SchnellTimingRequest = { 0x83, 0x03, 0x04, 0x01, 0x18, 0x14, 0x00 };
        const int SchnellPauseMs = 13, SchnellPauseMaxMs = 30;
        int schnellPause = SchnellPauseMs;
        int telegrammeSeitFehler = 1000;

        /// <summary>Kommen Antwort-Ausfaelle kurz hintereinander, ist die Pause zu knapp: erhoehen.
        /// Ein einzelner Ausfall aendert nichts.</summary>
        void Ausfall(int versuch)
        {
            if (schnell && telegrammeSeitFehler < 20 && schnellPause < SchnellPauseMaxMs)
            {
                schnellPause = Math.Min(schnellPause + 3, SchnellPauseMaxMs);
                pauseMs = Math.Max(pauseMs, schnellPause);
                Log($"Schnell: Pause jetzt {pauseMs} ms");
            }
            telegrammeSeitFehler = 0;
        }

        /// <summary>Auf 125000 Baud umschalten. false = nicht moeglich, es geht mit 9600 weiter.</summary>
        public bool SchnellEin()
        {
            try
            {
                try { RawRequest(Baud125000Request); }
                catch (NegativeResponseException) { Log("125000 abgelehnt"); return false; }
                catch (Exception e) when (e is TimeoutException || e is IOException) { Log("125000: " + e.Message); }
                SetBaud(125000, 300);
                Thread.Sleep(60);
                schnell = true;
                pauseMs = 30;
                RequestWithRetry(new byte[] { 0x1A, 0x80 }, 3, 100);
                try
                {
                    RawRequest(SchnellTimingRequest);
                    pauseMs = schnellPause;
                }
                catch (NegativeResponseException) { Log("0x83 abgelehnt, Pause bleibt 30 ms"); }
                Log($"Schnell: 125000 Baud, Pause {pauseMs} ms");
                return true;
            }
            catch (Exception e)
            {
                Log("Umschaltung auf 125000 fehlgeschlagen: " + e.Message);
                Console.WriteLine(L.T("  125000 Baud geht nicht - zurueck auf 9600 (kann gut eine Minute dauern) ...", "  125000 baud does not work - back to 9600 (may take over a minute) ..."));
                Normalzustand(1000);
                for (int i = 0; i < 14; i++)
                {
                    try { RawRequest(new byte[] { 0x1A, 0x80 }); return false; }
                    catch (Exception) { Thread.Sleep(5000); }
                }
                throw new IOException(L.T("Steuergeraet antwortet nicht mehr. Zuendung 10 s aus und wieder an, dann mit --langsam starten.",
                    "ECU no longer responds. Ignition off for 10 s, on again, then start with --slow."));
            }
        }

        /// <summary>Zurueck auf 9600 Baud und Grundzustand, vor SecurityAccess/Schreiben.</summary>
        public void SchnellAus()
        {
            if (!schnell) return;
            try { RawRequest(new byte[] { 0x10, 0x81, 0x01 }); }
            catch (Exception e) { Log("Rueckschaltung: " + e.Message); }
            Normalzustand(6000); // nach 5 s ohne Anfrage gelten wieder die Grundwerte
            Ident();
        }

        void Normalzustand(int warten)
        {
            schnell = false;
            pauseMs = PauseNachAntwortMs;
            SetBaud(9600);
            Thread.Sleep(warten);
        }

        /// <summary>Lesen ist gefahrlos wiederholbar. Bei Fehlern im schnellen Betrieb: erst mehr
        /// Pause, dann neu verbinden, zuletzt mit 9600 weiterlesen.</summary>
        byte[] LeseMitRueckfall(byte area, uint address, int length)
        {
            for (int anlauf = 1; anlauf <= 3 && schnell; anlauf++)
            {
                try { return ReadMemoryChunk(area, address, length); }
                catch (Exception e) when (e is TimeoutException || e is IOException || e is NegativeResponseException)
                {
                    Log($"Lesefehler bei Bereich {area} Adresse 0x{address:X} (Anlauf {anlauf}): {e.Message}");
                    schnellPause = Math.Min(schnellPause + 6, SchnellPauseMaxMs);
                    Normalzustand(6000);
                    if (anlauf < 3) SchnellEin();
                }
            }
            return ReadMemoryChunk(area, address, length);
        }

        public byte[] ReadMemoryChunk(byte area, uint address, int length)
        {
            if (length <= 0 || length > 0xFE) throw new ArgumentOutOfRangeException(nameof(length));
            byte[] req = {
                0x23,
                (byte)((address >> 16) & 0xFF), (byte)((address >> 8) & 0xFF), (byte)(address & 0xFF),
                area, (byte)length
            };
            telegrammeSeitFehler++;
            byte[] resp = RequestWithRetry(req, 3, 200, Ausfall);
            if (resp.Length - 1 != length)
                throw new IOException(L.T($"Erwartet {length} Byte, erhalten {resp.Length - 1}.", $"Expected {length} bytes, got {resp.Length - 1}."));
            byte[] data = new byte[length];
            Array.Copy(resp, 1, data, 0, length);
            return data;
        }

        public byte[] ReadMemory(byte area, uint start, uint end, Action<int, int> onProgress = null)
        {
            int length = (int)(end - start + 1);
            byte[] outBuf = new byte[length];
            uint addr = start;
            int written = 0;
            while (written < length)
            {
                int chunkLen = Math.Min(0xFE, length - written);
                byte[] chunk = LeseMitRueckfall(area, addr, chunkLen);
                Array.Copy(chunk, 0, outBuf, written, chunkLen);
                addr += (uint)chunkLen;
                written += chunkLen;
                onProgress?.Invoke(written, length);
            }
            return outBuf;
        }

        // =====================================================================================
        // Schreibpfad (Baudwechsel, SecurityAccess Level 3, Loeschen, Download/TransferData/
        // TransferExit, Signaturpruefung, Reset).
        //
        // Bewusst nur fuer GENAU diese zwei Vollschreibvorgaenge (externer Flash, Bereich
        // 0x60000-0xFFF3F der 1-MB-Datei, und kompletter interner MPC-Flash, 0x70000 Byte) -
        // keine freie Adressierung. Das deckt exakt das ab, was MS45.2-Installation braucht.
        // =====================================================================================

        // RID 0x07/0x08 = Seed anfordern/Schluessel senden (SID 0x31), Level 3.
        static readonly byte[] SeedRequestPrefix = { 0x31, 0x07, 0x03 };
        static readonly byte[] KeySendPrefix = { 0x31, 0x08, 0x00, 0x00, 0x00, 0x10 };

        // RID 0x02 = Flash loeschen (ein einziger Aufruf loescht beide Bereiche).
        static readonly byte[] EraseRequest = { 0x31, 0x02, 0x06, 0x00, 0x00, 0x02, 0x0A, 0x00, 0x00 };

        // RID 0x09 = Programmsignatur pruefen.
        static readonly byte[] SignaturRequest = { 0x31, 0x09, 0x02 };

        // SID 0x34/0x37 fuer die beiden Bereiche - feste Byteform, siehe Mitschnitt.
        static readonly byte[] ExternDownloadReq = { 0x34, 0x06, 0x00, 0x00, 0x02, 0x00, 0x09, 0xFF, 0x40 };
        static readonly byte[] ExternExitReq = { 0x37, 0x06, 0x00, 0x00, 0x02, 0x00, 0x09, 0xFF, 0x40 };
        const int MaxNutzdaten = 0xFD; // 253: Blocklaenge 0xFE inklusive SID-Byte 0x36
        public const int ExternOffset = 0x60000;
        public const int ExternLength = 0x9FF40; // 654.144 Byte, Ende 0xFFF3F der 1-MB-Datei

        static readonly byte[] InternDownloadReq = { 0x34, 0x00, 0x00, 0x00, 0x06, 0x00, 0x07, 0x00, 0x00 };
        static readonly byte[] InternExitReq = { 0x37, 0x00, 0x00, 0x00, 0x06, 0x00, 0x07, 0x00, 0x00 };
        public const int InternLength = 0x70000; // 458.752 Byte, kompletter interner Flash

        /// <summary>SID 0x1A, lokale ID 0x89: liefert 9 ASCII-Ziffern/Buchstaben, die letzten 4
        /// davon sind die fuer SecurityAccess benoetigte "Seriennummer" (siehe SecurityAccess.cs).
        /// Gegen den Mitschnitt verifiziert.</summary>
        public byte[] LeseSeriennummerFuerSecurityAccess()
        {
            byte[] resp = RequestWithRetry(new byte[] { 0x1A, 0x89 }, 5, 200);
            // resp = SID-Echo(0x5A) + LocalID-Echo(0x89) + 9 ASCII-Byte
            if (resp.Length < 6)
                throw new IOException(L.T("Antwort auf Seriennummer-Abfrage (1A 89) zu kurz.", "Response to serial number request (1A 89) too short."));
            byte[] s = new byte[4];
            Array.Copy(resp, resp.Length - 4, s, 0, 4);
            return s;
        }

        /// <summary>Ganze Seriennummer (9 Zeichen) aus 1A 89.</summary>
        public string Seriennummer()
        {
            byte[] resp = RequestWithRetry(new byte[] { 0x1A, 0x89 }, 5, 200);
            if (resp.Length < 11)
                throw new IOException(L.T("Antwort auf Seriennummer-Abfrage (1A 89) zu kurz.", "Response to serial number request (1A 89) too short."));
            return System.Text.Encoding.ASCII.GetString(resp, resp.Length - 9, 9);
        }

        /// <summary>Umschaltung auf 115200 Baud, inkl. Timing-Parameter - genau die Telegramme
        /// und Reihenfolge aus dem Mitschnitt (diagnose_mode ECUPM;PC115200, dann
        /// ACCESS_TIMING_PARAMETER 00;120;24;240;00).</summary>
        public void UmschaltenAuf115200()
        {
            RequestWithRetry(new byte[] { 0x10, 0x85, 0x05 }, 5, 200);
            SetBaud(115200, 5000);
            RequestWithRetry(new byte[] { 0x83, 0x03, 0x00, 0x78, 0x18, 0xF0, 0x00 }, 5, 200);
        }

        /// <summary>Zurueck auf 9600 Baud (diagnose_mode DEFAULT;PC9600) - Reihenfolge wie im
        /// Mitschnitt nach abgeschlossenem Schreibvorgang.</summary>
        public void UmschaltenAuf9600()
        {
            RequestWithRetry(new byte[] { 0x10, 0x81, 0x01 }, 5, 200);
            SetBaud(9600);
        }

        /// <summary>SecurityAccess Level 3 (RSA-Challenge-Response). Braucht die Seriennummer
        /// (siehe LeseSeriennummerFuerSecurityAccess) und einen frei waehlbaren 4-Byte-UserID.
        /// Wiederholt das Schluesselsenden automatisch bei NRC 0x23 ("routineNotComplete...") -
        /// im Mitschnitt war das normal (Geraet rechnet die RSA-Pruefung selbst).</summary>
        public void SecurityAccessLevel3(byte[] seriennummer)
        {
            // Antwort "71 08 01" = angenommen, "71 08 00" = abgelehnt (beides im Mitschnitt
            // gesehen). Bei Ablehnung: neue UserID, neuer Seed, hoechstens 3 Versuche.
            for (int anlauf = 1; anlauf <= 3; anlauf++)
            {
                byte[] userId = new byte[4];
                using (var rng = System.Security.Cryptography.RandomNumberGenerator.Create())
                    rng.GetBytes(userId);

                byte[] seedResp = RequestWithRetry(Verbinde(SeedRequestPrefix, userId), 5, 200);
                if (seedResp.Length < 2 + 8)
                    throw new IOException(L.T("Seed-Antwort (SecurityAccess) zu kurz.", "Seed response (SecurityAccess) too short."));
                byte[] seed = new byte[8];
                Array.Copy(seedResp, seedResp.Length - 8, seed, 0, 8);

                byte[] key = SecurityAccess.GetSecurityAccessMessage(userId, seriennummer, seed);
                byte[] resp = RequestWithRetry(Verbinde(KeySendPrefix, key), 40, 200,
                    v => Console.WriteLine(L.T($"  SecurityAccess: Geraet noch beschaeftigt, Versuch {v + 1} ...", $"  SecurityAccess: ECU still busy, attempt {v + 1} ...")));
                if (resp.Length >= 3 && resp[2] == 0x01)
                {
                    Console.WriteLine(L.T("  Zugriff erteilt.", "  Access granted."));
                    return;
                }
                Console.WriteLine(L.T($"  Schluessel abgelehnt (Anlauf {anlauf} von 3).", $"  Key rejected (try {anlauf} of 3)."));
                Thread.Sleep(2000);
            }
            throw new IOException(L.T("SecurityAccess nicht erteilt. Zuendung 10 s aus, dann erneut versuchen.", "SecurityAccess not granted. Ignition off for 10 s, then try again."));
        }

        static byte[] Verbinde(byte[] a, byte[] b)
        {
            byte[] r = new byte[a.Length + b.Length];
            Array.Copy(a, r, a.Length);
            Array.Copy(b, 0, r, a.Length, b.Length);
            return r;
        }

        /// <summary>RID 0x02: loescht beide Flash-Bereiche in einem Aufruf. Dauert real mehrere
        /// Sekunden und meldet sich in dieser Zeit wiederholt mit NRC 0x23/Timeout - genau dafuer
        /// ist RequestWithRetry da (im Mitschnitt ca. 13 Wiederholungen bis zur Bestaetigung).</summary>
        public void FlashLoeschen()
        {
            byte[] r = RequestWithRetry(EraseRequest, 60, 300, v => Console.WriteLine(L.T($"  Loesche Flash, Versuch {v + 1} ...", $"  Erasing flash, attempt {v + 1} ...")));
            if (r.Length < 3 || r[2] != 0x01)
                throw new IOException(L.T("Loeschen nicht bestaetigt: ", "Erase not confirmed: ") + BitConverter.ToString(r));
        }

        /// <summary>TransferData (SID 0x36) wird bewusst NICHT automatisch wiederholt: anders als
        /// bei Loeschen/SecurityAccess/Signaturpruefung (reine "noch beschaeftigt"-Antworten,
        /// gefahrlos erneut zu senden) wuerde ein erneutes Senden desselben Datenblocks nach einem
        /// Antwort-Timeout, bei dem das Geraet den Block in Wirklichkeit schon uebernommen hat,
        /// denselben Block doppelt ins Flash schreiben und damit ALLE nachfolgenden Daten um
        /// genau diese Blocklaenge verschieben - ein still falsches, aber plausibel aussehendes
        /// Abbild. Im echten Mitschnitt kam bei keinem einzigen TransferData-Telegramm ein
        /// Timeout/NRC vor - jede Abweichung davon ist deshalb ein Abbruchgrund, kein
        /// Wiederholungsgrund.</summary>
        void SchreibeBereich(byte[] downloadReq, byte[] exitReq, byte[] daten, Action<int, int> onProgress)
        {
            RequestWithRetry(downloadReq, 5, 200); // Antwort: 74 FE (maxBlockLaenge 0xFE), noch nichts geschrieben - gefahrlos wiederholbar
            int written = 0;
            while (written < daten.Length)
            {
                int chunkLen = Math.Min(MaxNutzdaten, daten.Length - written);
                byte[] req = new byte[1 + chunkLen];
                req[0] = 0x36;
                Array.Copy(daten, written, req, 1, chunkLen);
                byte[] resp;
                try
                {
                    resp = RawRequest(req);
                }
                catch (Exception e)
                {
                    throw new IOException(
                        L.T($"TransferData bei Byte {written}/{daten.Length} fehlgeschlagen ({e.Message}). ", $"TransferData failed at byte {written}/{daten.Length} ({e.Message}). ") +
                        L.T("NICHT automatisch wiederholt (Gefahr eines doppelt geschriebenen Blocks). ", "NOT retried automatically (risk of writing a block twice). ") +
                        L.T("Backup-Dateien aufheben.", "Keep the backup files."), e);
                }
                if (resp.Length != 4 || resp[0] != 0x76 || resp[3] != 0x01)
                    throw new IOException(
                        L.T($"Unerwartete TransferData-Antwort bei Byte {written}/{daten.Length}: ", $"Unexpected TransferData response at byte {written}/{daten.Length}: ") +
                        BitConverter.ToString(resp));
                written += chunkLen;
                onProgress?.Invoke(written, daten.Length);
            }
            RequestWithRetry(exitReq, 5, 200);
        }

        /// <summary>Schreibt den externen Flash-Bereich (Offset 0x60000, 0x9FF40 Byte aus der
        /// uebergebenen 1-MB-Datei - exakt der Bereich, den auch MS45X_Installer schreibt).</summary>
        public void SchreibeExternenFlash(byte[] flash1MB, Action<int, int> onProgress = null)
        {
            if (flash1MB.Length != 0x100000)
                throw new ArgumentException(L.T($"Flash-Abbild muss 1.048.576 Byte gross sein, war {flash1MB.Length}.", $"Flash image must be 1,048,576 bytes, was {flash1MB.Length}."));
            byte[] daten = new byte[ExternLength];
            Array.Copy(flash1MB, ExternOffset, daten, 0, ExternLength);
            SchreibeBereich(ExternDownloadReq, ExternExitReq, daten, onProgress);
        }

        /// <summary>Schreibt den kompletten internen MPC-Flash (0x70000 Byte).</summary>
        public void SchreibeInternenFlash(byte[] mpc, Action<int, int> onProgress = null)
        {
            if (mpc.Length != InternLength)
                throw new ArgumentException(L.T($"MPC-Abbild muss {InternLength} Byte gross sein, war {mpc.Length}.", $"MPC image must be {InternLength} bytes, was {mpc.Length}."));
            SchreibeBereich(InternDownloadReq, InternExitReq, mpc, onProgress);
        }

        /// <summary>RID 0x0A: Programmierstatus lesen (nur Anzeige, wie im Mitschnitt).</summary>
        public byte[] ProgrammierStatus() => RequestWithRetry(new byte[] { 0x31, 0x0A }, 5, 200);

        /// <summary>RID 0x09: prueft die gerade geschriebene Programmsignatur. Wirft bei
        /// negativer Antwort eine NegativeResponseException (siehe RawRequest) - in diesem Fall
        /// NICHT selbst zuruecksetzen, siehe Sicherheitshinweise in Program.cs/README.</summary>
        public void SignaturPruefen()
        {
            byte[] r = RequestWithRetry(SignaturRequest, 40, 200, v => Console.WriteLine(L.T($"  Pruefe Signatur, Versuch {v + 1} ...", $"  Checking signature, attempt {v + 1} ...")));
            if (r.Length < 3 || r[2] != 0x01)
                throw new IOException(L.T("Signatur vom Steuergeraet abgelehnt: ", "Signature rejected by the ECU: ") + BitConverter.ToString(r));
        }

        /// <summary>SID 0x11, Subfunktion 0x01: Steuergeraete-Reset.</summary>
        public void Reset()
        {
            RequestWithRetry(new byte[] { 0x11, 0x01 }, 3, 200);
        }
    }
}
