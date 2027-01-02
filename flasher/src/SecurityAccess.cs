using System;
using System.Linq;
using System.Numerics;
using System.Security.Cryptography;

namespace MS45X_Standalone
{
    /// <summary>
    /// SecurityAccess Level 3 (RSA-Challenge-Response) fuer die MS45.1.
    /// Identische Mathematik wie Checksums_Signatures.GetSecurityAccessMessage()
    /// (nach terraphantm/MS45-Flasher, GPL-3.0) - eigenes Schluesselpaar, NICHT
    /// dasselbe wie fuer die Programmsignatur. Selbsttest mit festen Beispielwerten: SelfTest().
    /// </summary>
    static class SecurityAccess
    {
        static readonly BigInteger N = BigInteger.Parse(
            "8972339025878534711764289273376673716657892103603163846525142300863027035823902824753024958104010374518577719658056297243325957293507856591918471309133927");
        static readonly BigInteger D = BigInteger.Parse(
            "3845288153947943447898981117161431592853382330115641648510775271798440158210161294390718397115404567798616968157688687573437683643982238798574542074351303");

        /// <summary>userId: 4 frei waehlbare Bytes, serialNumber: 4 Bytes aus der Seriennummer
        /// (SID 0x1A localId 0x89, letzte 4 Datenbytes vor der Pruefsumme), seed: 8 Byte aus
        /// der Zufallszahl-Antwort. Rueckgabe: 64 Byte, werden als SID 0x31 RID 0x08, dann
        /// 4 Byte fester Prefix (00 00 00 10), dann diese 64 Byte gesendet.</summary>
        public static byte[] GetSecurityAccessMessage(byte[] userId, byte[] serialNumber, byte[] seed)
        {
            byte[] toHash = userId.Concat(serialNumber).Concat(seed).ToArray();
            byte[] hash = MD5.Create().ComputeHash(toHash);

            byte[] toEncryptBytes = hash.Concat(new byte[] { 0 }).ToArray(); // erzwingt positives Vorzeichen
            BigInteger toEncrypt = new BigInteger(toEncryptBytes);
            BigInteger encrypted = BigInteger.ModPow(toEncrypt, D, N);
            byte[] encBytes = encrypted.ToByteArray(); // little-endian, kann kuerzer als 64 sein
            byte[] enc64 = new byte[64];
            Array.Copy(encBytes, enc64, Math.Min(encBytes.Length, 64));

            byte[] payload = new byte[64];
            for (int i = 0; i < 16; i++)
            {
                payload[4 * i + 0] = enc64[3 + 4 * i];
                payload[4 * i + 1] = enc64[2 + 4 * i];
                payload[4 * i + 2] = enc64[1 + 4 * i];
                payload[4 * i + 3] = enc64[0 + 4 * i];
            }
            return payload;
        }

        /// <summary>Prueft die Implementierung gegen den Referenzwert. Wirft eine
        /// Exception, wenn das Ergebnis nicht byte-exakt passt.</summary>
        public static void SelfTest()
        {
            byte[] userId = HexToBytes("01020304");
            byte[] serialNumber = HexToBytes("30303031");
            byte[] seed = HexToBytes("0011223344556677");
            byte[] expected = HexToBytes(
                "2CDC9A61D6187E3BB41C577FF5BCBF11D18D1DED8246DEC8" +
                "BE58F85A9E513F2DE49002CEA5A325D8BB66FF48B663FF09" +
                "E4ACF8C7ABA193C60008EB8A217D0377");
            byte[] result = GetSecurityAccessMessage(userId, serialNumber, seed);
            if (!result.SequenceEqual(expected))
                throw new InvalidOperationException(
                    L.T("SecurityAccess-Implementierung weicht vom Referenzwert ab! ", "SecurityAccess implementation differs from the reference value! ") +
                    L.T("berechnet=", "computed=") + BitConverter.ToString(result).Replace("-", ""));
        }

        static byte[] HexToBytes(string hex)
        {
            byte[] b = new byte[hex.Length / 2];
            for (int i = 0; i < b.Length; i++)
                b[i] = Convert.ToByte(hex.Substring(i * 2, 2), 16);
            return b;
        }
    }
}
