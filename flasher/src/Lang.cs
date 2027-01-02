using System;
using System.Globalization;

namespace MS45X_Standalone
{
    /// <summary>Deutsch bei deutscher Windows-Anzeigesprache, sonst Englisch; --lang de|en erzwingt.</summary>
    static class L
    {
        public static bool De = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "de";
        public static string T(string de, string en) => De ? de : en;
    }
}
