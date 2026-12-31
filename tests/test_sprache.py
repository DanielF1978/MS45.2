"""Fehlt eine englische Uebersetzung? Sucht alle Texte in ui.html, den Python-Dateien des Tuners und der Feldordnung und
vergleicht sie mit englisch.json. Gleiche Woerter (MAP, Lambda ...) stehen dort ebenfalls, damit nichts still fehlt.

    python3 tests/test_sprache.py            Rueckgabe 1, wenn etwas fehlt"""
import ast, os, re, sys
O = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'firmware'); sys.path[:0] = [O, os.path.join(O, 'hw')]
os.chdir(O)
import demo_sim, params, hfm_kennlinien, sprache, tune, tuner

D = sprache.woerter(); fehlt = []; gesucht = set()


def pruefe(t, wo):
    if not t or t in gesucht:
        return
    gesucht.add(t)
    if t not in D:
        fehlt.append('%s: %r' % (wo, t))


# Feldordnung. Pin- und Groessennamen aus ENUM_FELD sind Bezeichner und bleiben.
namen = set(params.AUS) | {x for v in params.ENUM_FELD.values() for x in (v.values() if isinstance(v, dict) else v)}
wort = lambda t: re.search('[A-Za-zÄÖÜäöüß]{3}', t or '') and not re.fullmatch('[0-9 .,/→]*|cm³(/min)?|AN|ADC', t)
for p in params.schema():
    for k in ('label', 'help', 'group', 'sub', 'wie', 'unit', 'xunit', 'cunit'):
        if wort(p.get(k)):
            pruefe(p[k], p['name'] + '.' + k)
    e = p.get('enum') or []
    for t in e.values() if isinstance(e, dict) else e:
        if t not in namen and wort(t):
            pruefe(t, p['name'] + ' Auswahl')
for v in params.ENUM_FELD.values():
    for t in v.values() if isinstance(v, dict) else v:
        if re.search('[ ÄÖÜäöüß]', str(t)):
            pruefe(t, 'ENUM_FELD')
for s in hfm_kennlinien.SENSOREN:
    pruefe(s['fuer'], 'hfm_kennlinien'); pruefe(s['quelle'], 'hfm_kennlinien')
for t in (x for v in tuner.GETRIEBE.values() for x in v):
    pruefe(t, 'tuner.GETRIEBE')
for t in tune.DTC + tuple(tune.OBD.values()) + tuple(tune.ERR.values()) + tuple(tuner.SPEICHER):
    pruefe(t, 'tune/tuner')

# Python: _('...'), sprache._('...'), raise X('...'), wenn(..., '...')
for f in ('tuner.py', 'tune.py'):
    for n in ast.walk(ast.parse(open(f, encoding='utf-8').read())):
        r = []
        if isinstance(n, ast.Call):
            fn = getattr(n.func, 'id', getattr(n.func, 'attr', ''))
            r = n.args[:1] if fn == '_' or fn.endswith('Error') else n.args[1:2] if fn == 'wenn' else []
        elif isinstance(n, ast.Assert) and n.msg:
            r = [n.msg]
        for a in r:
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                pruefe(a.value, '%s:%d' % (f, n.lineno))

# Oberflaeche: alle Zeichenketten des Skripts, die nach Text aussehen, und die festen Texte im HTML
html = open('ui.html', encoding='utf-8').read(); i = html.index('<script>'); js = html[i:html.rindex('</script>')]
TECHNIK = re.compile(r"[#.\[/&?]|use strict|application/json|Content-Type|X-Tuner|POST|GET|\d+px |Segoe|width:|NumpadSubtract|Page(Up|Down)|Arrow|Enter$|Escape$|INPUT$|SELECT$|OPTION$|SCRIPT$|MS45X_$"
                     r"|chk |tag k-|box |cards |note$|Switch to English|Auf Deutsch umschalten|OFFLINE$|ONLINE$|DEMO$|[A-Z][A-Za-z]+[ -][A-Z0-9][\w. -]*( · Version )?$")
js = re.sub(r'/\*.*?\*/', '', js, flags=re.S); js = re.sub(r"(?m)(?<=[;{}\s])// .*$|   // .*$", '', js)
for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'", js):
    t = m[1].replace('\\n', '\n').replace("\\'", "'")
    if t in D:
        gesucht.add(t); continue
    if re.search('[ÄÖÜäöüß]|[A-Za-z]{3} [A-Za-z]|^[A-Z][a-z]{2}', t) and not re.search('[;=(){}<>]', t.replace('{0}', '').replace('{1}', '')) and not TECHNIK.match(t.strip()):
        pruefe(t, 'ui.html:%d' % (html[:i].count('\n') + js[:m.start()].count('\n') + 1))
fest = re.sub('<style>.*?</style>', '', html[:i], flags=re.S)
for t in re.findall(r'>([^<>]*[A-Za-zÄÖÜäöü]{3}[^<>]*)<', fest) + re.findall(r'(?:title|placeholder)="([^"]+)"', fest):
    if t.strip() and t.strip() not in ('MS45.2 Tuner', 'CSV', 'OFFLINE', 'Pause'):
        pruefe(t.strip(), 'ui.html fest')

for a, b in D.items():
    if sorted(re.findall(r'\{\d\}|%[sdr]|%02x', a)) != sorted(re.findall(r'\{\d\}|%[sdr]|%02x', b)):
        fehlt.append('Platzhalter passen nicht: %r' % a)
print('%d Texte geprueft, %d in englisch.json' % (len(gesucht), len(D)))
for f in fehlt:
    print('FEHLT', f)
print('GESAMT', 'FEHLER' if fehlt else 'ok'); sys.exit(bool(fehlt))
