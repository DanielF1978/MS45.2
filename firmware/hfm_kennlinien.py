"""HFM-Kennlinien, Index = Rohwert/4, Einheit 1/32 kg/h. Alle aus dem Bosch-Datenblatt gerechnet."""
# Alle Sensoren geben 0..5 V aus, passend zum HFM-Eingang (Index = Spannung * 1023 / 5 / 4).
# (Durchfluss kg/h, Ausgangsspannung V) aus dem Bosch-Datenblatt "Hot-film air-mass meter, Type HFM 5", Tabelle der Kennlinien,
# Genauigkeit 3 %. Der letzte Punkt ist das Ende des Messbereichs. 0 kg/h bei 1,0 V ist eine Annahme (nur unterhalb des Messbereichs wirksam).
_QM = (8, 10, 15, 30, 60, 120, 250, 370, 480, 640, 850, 1000)
_HFM5 = {
    '0 280 217 123': (60, 370, 0, (1.4837, 1.5819, 1.7898, 2.2739, 2.8868, 3.6255, 4.4727, 4.9406)),
    '0 280 218 019': (70, 480, 0, (1.2390, 1.3644, 1.5241, 1.8748, 2.3710, 2.9998, 3.7494, 4.1695, 4.4578)),
    '0 280 217 531': (80, 640, 1, (1.2695, 1.4060, 1.7100, 2.1563, 2.7522, 3.5070, 3.9393, 4.2349, 4.5669)),
    '0 280 218 008': (86, 850, 2, (1.3395, 1.6251, 2.0109, 2.5564, 3.2655, 3.6717, 3.9490, 4.2600, 4.5727)),
    '0 281 002 421': (92, 1000, 2, (1.2315, 1.4758, 1.8310, 2.3074, 2.9212, 3.2874, 3.5461, 3.8432, 4.1499, 4.3312)),
}
_FAHRZEUG = {'0 280 218 019': 'Alfa Romeo, Fiat, Lancia'}


def _pchip(x, y, v):
    """Monotone kubische Interpolation (Fritsch-Carlson), ausserhalb linear mit der Randsteigung."""
    n = len(x); h = [x[i + 1] - x[i] for i in range(n - 1)]; d = [(y[i + 1] - y[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else (h[i - 1] + h[i]) * 3 / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
                  for i in range(1, n - 1)] + [d[-1]]
    if v >= x[-1]:
        return y[-1] + m[-1] * (v - x[-1])
    i = max(k for k in range(n - 1) if x[k] <= v or k == 0); t = (v - x[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def aus_punkten(punkte):
    """[(kg/h, V)] -> 256 Werte. Zwischen den Punkten im Logarithmus des Durchflusses, darunter gerade bis 0 kg/h bei 1,0 V,
    darueber weiter ansteigend, damit das Gemisch ausserhalb des Messbereichs nicht mager wird."""
    from math import exp, log
    x = [u for _, u in punkte]; y = [log(q) for q, _ in punkte]; r = []
    for i in range(256):
        u = i * 4 * 5 / 1023
        q = 0 if u <= 1 else punkte[0][0] * (u - 1) / (x[0] - 1) if u < x[0] else exp(_pchip(x, y, u))
        r.append(min(65535, round(q * 32)))
    return r


SENSOREN = []
for _n, (_d, _m, _ab, _u) in _HFM5.items():
    SENSOREN.append({'k': _n.replace(' ', ''), 'nr': _n, 'fuer': _FAHRZEUG.get(_n, ''), 'rohr': _d, 'max': _m, 'kurve': aus_punkten(list(zip(_QM[_ab:], _u))),
                     'quelle': 'Bosch-Datenblatt HFM5'})

KURVE = {x['k']: x['kurve'] for x in SENSOREN}
VORGABE = KURVE['0280218008']
