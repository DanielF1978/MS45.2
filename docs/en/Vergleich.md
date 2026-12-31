# Compare engine controllers

The German [comparison](../Vergleich.md) lists supplier specifications and prices recorded by the project on 26 December 2026. They are indicative, not a current market survey. MS45.2 v29 has never been tested on hardware.

## Hardware
| | MS45.2 (MS45.1) | EMU Black | MS3Pro Evo | Speeduino 0.4 | rusEFI uaEFI / Proteus |
|---|---|---|---|---|---|
| Injection | 6 | 6¹ | 10 saturated | 4 | uaEFI up to 6 / Proteus 16 low-side |
| Ignition | 6 direct | 6 direct or logic | 8 logic | 4 logic | Proteus 12 logic |
| Wideband | On board | Yes | External | External | uaEFI yes |
| E-throttle | H-bridge present | Yes | — | — | Yes |
| CAN | 2 | Yes | Yes | — | Proteus 2 |
| SD logger | No | — | Yes | — | Proteus yes |
| Connection | K-Line 38400 baud | USB | USB, serial | USB | USB |
| Price | Used OEM ECU | ~US$1299 | ~US$1150–1300 | ~£186 assembled | Proteus from US$800 |

— means absent or not stated in the project's sources. ¹ A US dealer says eight; ECUMaster specifies six.

## Firmware and maturity
MS45.2 has model/emulator implementations of HFM/MAP/alpha-N, sequential control, lambda and knock, throttle, cam adjustment, launch/flatshift, cruise, OBD, misfire detection and six configurable outputs. Eight and twelve cylinders are experimental. The tuner offers an assistant, 3D maps and logs; the ECU connection is untested. Established commercial systems vary by model and have real engine experience, unlike MS45.2.

## Conclusion
A proven controller is the faster path to a running engine. MS45.2 is an experimental route to reuse original drivers, wideband electronics and enclosure. See the German comparison for the original sources and detailed feature table.
