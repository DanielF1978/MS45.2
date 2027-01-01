# BMW M54 on MS45.1

For owners keeping the original M54 and vehicle environment while calibrating their own engine management. Nothing has been tested in a vehicle.

## Start and recovery
- Since v21 the standalone firmware replaces the BMW program; no dual boot or automatic fallback.
- Initial installation via BDM only. Recovery via BDM, or via programming mode and K-Line (emulator only).
- M54B25/B30 calibrations are not included. The F4 assistant calculates initial values, not verified tunes.

## Vehicle integration
| Function | Firmware status |
|---|---|
| Double VANOS | Target maps, learns rest position |
| Electronic throttle | Position control with its own initial values and monitoring |
| HFM | Five Bosch curves from datasheets; the M54 sensor curve must be measured |
| Dual wideband | Factory CJ120, LSU 4.2 only |
| Knock / octane | Two methods, initial values only, disabled by default |
| Rev-match | E-throttle only, disabled by default |
| Thermostat | Original pin |
| Clutch / brake | Switch inputs for launch, flatshift and cruise |
| Auxiliaries | Purge, secondary air, E-box fan, radiator flap and A/C: original pins, disabled by default |
| Cruise | Steering wheel buttons, switches or CAN |
| Start authorisation | Switch or CAN; no EWS rolling code |
| BSD alternator | Voltage, load, duty; disabled by default |
| BSD oil condition | Message decoded, not implemented; E46 M54 uses an oil-level sensor |
| Oil level, speed, ambient pressure | Original inputs, not measured |
| Diagnostics | Own methods and standard OBD codes; not BMW protocol |

## Torque model and cluster
Generic displacement-based model, not matched to an engine. E46 cluster template (0x316, 0x329, 0x545) uses community-reported identifiers and scaling.

## Gearbox
| Template | Transmission | Intervention |
|---|---|---|
| gs20 | GM 5L40E / 5L50E | Torque limit |
| gs860 | ZF 5HP | Torque limit |
| 6hp-can11h | ZF 6HP CAN11H | Torque limit |
| ssg | BMW SSG / SMG (not M3) | Reduction and rev-match |
| gs860-smg | ZF 5HP SMG simulation | Reduction and rev-match |
| 6hp-bn2000 | ZF 6HP BN2000 | Reduction and rev-match |
| dsg-dq250-pq35 | VW DSG DQ250 PQ35/PQ46 | Target rpm rev-match |
| dkg | BMW DKG | Display only |
| 8hp | ZF 8HP F-series, basic framework with gear detection for 1st to 8th gear | None |

Rev-match requires electronic throttle. BN2000 also emulates messages normally sent by CAS, DSC and DME. Only simulated CAN tests; no transmission controller tested. E46 M3 SMG II is not supported.
