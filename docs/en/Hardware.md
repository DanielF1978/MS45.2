# Hardware and pinout

Derived from analysis and the MS4X wiki, not measured. Verify before wiring. See the [German bench guide](../Anleitung.html#tisch) for measurement plan and stop limits.

## M54 cylinder assignments (1-5-3-6-2-4)
| Cylinder | Injection | Ignition |
|---|---|---|
| 1 | X60003-13 | X60005-6 |
| 2 | X60003-6 | X60005-7 |
| 3 | X60003-26 | X60005-4 |
| 4 | X60003-7 | X60005-8 |
| 5 | X60003-11 | X60005-1 |
| 6 | X60003-8 | X60005-9 |

## Four-cylinder default (1-3-4-2)
| Cylinder | Injection | Ignition |
|---|---|---|
| 1 | X60003-13 | X60005-6 |
| 2 | X60003-11 | X60005-1 |
| 3 | X60003-26 | X60005-4 |
| 4 | X60003-8 | X60005-9 |

## Selected PWM outputs
| Pin | Original function |
|---|---|
| X60004-10 | Fuel pump |
| X60004-3 | Secondary air pump |
| X60004-4 | Electric fan |
| X60003-21 | Purge |
| X60003-22 / 23 | Idle valve |
| X60003-10 / 9 | VANOS |

## On-board hardware
| Component | Firmware status |
|---|---|
| 2 × CJ120 wideband | Implemented, emulator only |
| Knock chip | Implemented, emulator only |
| Throttle bridge (X60003-42 / 43) | Implemented, emulator only |
| Cam inputs (X60003-29 / 30) | Implemented, channel assignment open |
| HFM (X60003-1) | Model only |
| CAN A (X60004-36 / 37), CAN B (X60004-35 / 31) | Implemented, transceivers untested |
| Thermostat (X60003-12) | Model only |

## Important
Factory CJ120: Bosch LSU 4.2 only; LSU 4.9 is incompatible and can overheat. Direct ignition drivers may not suit smart coils. High-impedance injectors only. Confirm crank sensor type.
