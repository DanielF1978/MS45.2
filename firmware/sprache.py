"""Sprache des Tuners: Deutsch oder Englisch. Author: DanielF1978

Im Programm steht nur Deutsch. Der deutsche Text ist zugleich der Schluessel in englisch.json; fehlt er dort, bleibt der Text deutsch.
hw/test_sprache.py meldet Texte ohne Uebersetzung. Welche Sprache gilt:
  1. die im Tuner gewaehlte (Schalter DE/EN), gemerkt in MS45X_Motoren/sprache.txt im Benutzerordner
  2. sonst die Anzeigesprache von Windows: Deutsch bleibt deutsch, jede andere wird englisch
"""
import json, os, sys

HIER = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.abspath(__file__))
SPRACHEN = ('de', 'en')
aktuell = 'de'                  # start() stellt um; ohne start() bleiben die Kommandozeilenwerkzeuge deutsch
_woerter = None


def ordner():
    """Hier liegen die selbst gespeicherten Motoren und die gewaehlte Sprache, ausserhalb des Pakets: ein neues Paket findet beides wieder."""
    return os.environ.get('MS45X_MOTOREN') or os.path.join(os.path.expanduser('~'), 'MS45X_Motoren')


def datei():
    return os.path.join(ordner(), 'sprache.txt')


def woerter():
    global _woerter
    if _woerter is None:
        try:
            with open(os.path.join(HIER, 'englisch.json'), encoding='utf-8') as f:
                _woerter = json.load(f)
        except (OSError, ValueError):
            _woerter = {}
    return _woerter


def system():
    """Anzeigesprache des Rechners."""
    if sys.platform == 'win32':
        try:
            import ctypes
            return 'de' if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 7 else 'en'      # 7 = Deutsch, auch AT und CH
        except (OSError, AttributeError):
            return 'en'
    for n in ('LC_ALL', 'LC_MESSAGES', 'LANG'):
        if os.environ.get(n):
            return 'de' if os.environ[n].lower().startswith('de') else 'en'
    return 'en'


def start():
    """Beim Programmstart: gemerkte Wahl, sonst Sprache des Rechners."""
    global aktuell
    try:
        with open(datei(), encoding='utf-8') as f:
            s = f.read(20).strip().lower()
    except (OSError, ValueError):
        s = ''
    aktuell = s if s in SPRACHEN else system()
    return aktuell


def setze(s):
    """Umschalten und merken. Laesst sich die Wahl nicht speichern, gilt sie nur bis zum Beenden."""
    global aktuell
    if s not in SPRACHEN:
        raise ValueError('unbekannt')
    aktuell = s
    try:
        os.makedirs(ordner(), exist_ok=True)
        with open(datei(), 'w', encoding='utf-8') as f:
            f.write(s + '\n')
    except OSError:
        pass


def _(text):
    return woerter().get(text, text) if aktuell == 'en' else text
