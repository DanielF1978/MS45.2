# Fremde Bestandteile

Der Quellcode in `firmware/` und `tests/` ist eigener Code. `LICENSE` gilt nur dafür.

In `MS45.2_Tuner_Windows.zip` stecken zusätzlich:

| Bestandteil | Lizenz | Wo steht sie |
|---|---|---|
| Python 3.12 für Windows, Bau von [python-build-standalone](https://github.com/astral-sh/python-build-standalone) | PSF License 2 und die Lizenzen der enthaltenen Bibliotheken | `python/LICENSE.txt` |
| pip | MIT | `python/Lib/site-packages/pip-*.dist-info/` |
| [pyserial](https://github.com/pyserial/pyserial) | BSD-3-Clause, (C) Chris Liechti | `python/Lib/site-packages/serial/`, Kopf der Dateien |

Sensorwerte stammen aus veröffentlichten Bosch-Datenblättern (HFM 5, LSU 4.2, CJ125, NTC). Pinangaben sind mit dem MS4X-Wiki abgeglichen.
