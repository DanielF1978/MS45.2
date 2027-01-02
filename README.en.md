<p align="center"><img src="assets/evolution.svg" alt="MS45.2: the evolution of the MS45.1" width="100%"></p>

<p align="center"><a href="README.md">Deutsch</a> · <b>English</b> · <a href="index.html">Wiki (HTML source)</a></p>

<p align="center">
<b>Standalone firmware and its own tuner for the Siemens MS45.1.</b><br>
From the BMW M54 down to a single cylinder, on a used production ECU.
</p>

<p align="center">
<a href="#tuner">Tuner</a> · <a href="#features">Features</a> · <a href="#status">Status</a> · <a href="#try-it">Try it</a> · <a href="#two-paths">Two paths</a> · <a href="#roadmap">Roadmap</a> · <a href="#contributing">Contributing</a>
</p>

<p align="center"><img src="assets/zahlen-en.svg" alt="Version 33 in numbers: 1 to 12 cylinders, 521 settings, 154 live values, 27 firing orders, 49 fault codes, 1232 individual checks passed" width="100%"></p>

> [!WARNING]
> **In development.** Installation via K-Line, the tuner connection and restoring have been tested on one ECU on the bench. Everything that controls an engine has only been checked in a computer model and an emulator, never on an engine or in a vehicle. Not for use on public roads. Please read [liability and use](HAFTUNG.md) first.

## What is MS45.2?

> **Source revision 33 – pre-release, tried on an ECU on the bench only, without an engine.** [Download and checksums](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1). Screenshots and some test metrics are from version 29.

The MS45.1 from the E46 already has what a configurable engine controller needs: a 32-bit processor, six ignition and six injection drivers, wideband sensors, a knock chip, electronic throttle and two CAN buses. **MS45.2** replaces the BMW program with its own firmware written in C. You set it up with its own PC program, no programming skills needed.

MS45.2 is a project name, not a BMW or Siemens designation. Public project scope: original MS45.1 hardware with its factory CJ120 wideband controllers. Source available under a noncommercial license.

### New in versions 30 to 33

| Version | New |
|---|---|
| **33** | 8HP: the gearbox receives the real rev limit; the gear is taken from the gearbox's own gear display |
| **32** | Blip requested over CAN can additionally be limited by engine speed; the 8HP template enters BMW's stock values |
| **31** | Torque intervention for ZF 8HP: ignition by map on upshifts, remainder by injection cut or air path; throttle blip on downshifts; gear detection from the transmission speeds |
| **30** | 8 gears: boost, rev limit and rev-match up to 8th gear, cruise control tested in 7th and 8th |

Model tested only. The air path needs torque-based load control (`mf_on`); the 8HP still lacks further messages. Details: [changelog](CHANGELOG.md) (German), [8HP](docs/en/BMW.md).

## Tuner

<p align="center"><img src="assets/tuner-3d-en.png" alt="MS45.2 Tuner with ignition map in 3D, live values and graph log" width="100%"></p>

<table>
<tr>
<td width="50%"><img src="assets/tuner-assistent-en.png" alt="Set up engine assistant with firing order selection"></td>
<td width="50%"><img src="assets/tuner-checkliste-en.png" alt="Checklist before the first start"></td>
</tr>
<tr>
<td><b>“Set up engine” assistant</b><br>A base configuration in 7 steps, also for your own engine.</td>
<td><b>Checklist before the first start</b><br>What must be measured before coils and injectors are connected.</td>
</tr>
</table>

- **Three levels:** Beginner, Pro and Expert show 111, 300 or all 521 settings.
- **Explains itself:** Every setting comes with help, permitted limits and the origin of its value.
- **German and English,** switchable at any time.
- **Maps** as a table and in 3D, graph log, CSV export, undo, autotune.
- **Windows package without installation,** with a demo mode that needs no ECU.

## Features

<table>
<tr><td width="50%"><b>1 to 6, 8 and 12 cylinders</b><br>Up to 6 with their own ignition and injection output each. 8 and 12 are experimental, two cylinders per output. 27 firing orders, including V-twin and crossplane</td><td width="50%"><b>Air mass, MAP or Alpha-N</b><br>switchable and blendable, 5 Bosch air mass meters included</td></tr>
<tr><td width="50%"><b>Double VANOS</b><br>intake and exhaust, each with its own target map</td><td width="50%"><b>E-throttle and rev-match</b><br>throttle blip on downshifts, cruise control, torque-based control</td></tr>
<tr><td width="50%"><b>Lambda and knock</b><br>two wideband sensors, knock control per cylinder, learning octane factor</td><td width="50%"><b>Boost and flex fuel</b><br>control per gear up to 8th, ethanol content from a sensor</td></tr>
<tr><td width="50%"><b>Launch, flat shift, traction</b><br>plus pit limiter, anti-lag and a second ignition map</td><td width="50%"><b>Freely assignable CAN</b><br>two buses, 16 messages, 72 signals, 9 gearbox templates</td></tr>
</table>

<sub>Most additional functions are off by default and are switched on one by one.</sub>

### All features

<details open>
<summary><b>Engine, ignition and injection</b></summary>

- 1 to 6 cylinders with their own ignition and injection output, the MS45.1 has six of each
- 8 and 12 cylinders with two cylinders per output: wasted spark with dual-spark coils, paired injection (experimental)
- 27 firing orders with example engines, plus free entry of firing order and firing intervals
- Trigger wheels 12-1, 24-1, 36-1, 36-2 and 60-2 checked, others with one gap can be configured
- Sequential with a cam sensor, wasted spark without one
- Two ignition maps 20 × 16, filling maps 12 × 12, lambda target 8 × 8
- Fuel quantity from injector flow, fuel pressure, fuel type and target lambda
- Cranking, warm-up, after-start, acceleration enrichment or wall film model
- Overrun fuel cut with delay and enrichment afterwards
- Dwell time and injector dead time vs. battery voltage
- Fuel and ignition trim per cylinder, multiple sparks at low engine speed
- Rev limit via fuel, ignition or both, hard or soft, for a cold engine and per gear
- Fixed ignition angle for checking with a timing light

</details>

<details>
<summary><b>Load and sensors</b></summary>

- Air mass meter, MAP sensor (speed density) or Alpha-N
- Second load source blendable over engine speed, fallback on failure
- Intake manifold model, continuously matched to the air mass meter
- Curves for five Bosch HFM5 from the datasheet, custom curve possible
- Altitude correction from ambient pressure
- Frequency input for ethanol sensor or vehicle speed

</details>

<details>
<summary><b>VANOS, lambda and knock</b></summary>

- VANOS for intake and exhaust, rest position is learned after every start
- Two wideband sensors (Bosch LSU 4.2) with heater and control per bank
- Factory CJ120 wideband controller; Bosch LSU 4.2 only. Do not connect LSU 4.9.
- Chip ID check: with the wrong selection the sensor stays off
- Alternatively an external wideband controller, a narrowband sensor or lambda via CAN
- Post-cat sensors with limited correction
- Test for swapped lambda sensors
- Knock control with threshold map, measuring window over engine speed and the method of the original ECU, per cylinder with a cam sensor, otherwise per cylinder pair
- Preventive ignition retard on throttle tip-in
- Octane factor between the 91 and 98 RON maps, learning, can be reset after refuelling or by hand
- Mixture and idle adaptation, knock adaptation coarse or fine with a learned value per cylinder

</details>

<details>
<summary><b>E-throttle, torque and rev-match</b></summary>

- Position controller with two pedal sensors and two throttle potentiometers, limp mode and brake override
- Rev-match: throttle blip on downshifts, triggered by the brake or a pedal tap, also in listen-only mode
- Torque model based on air mass, torque-based load control
- Torque monitoring in the same processor. It does not replace the safety concept of the original ECU
- Cruise control and speed limiter

</details>

<details>
<summary><b>Idle and driveability</b></summary>

- Idle open-loop or closed-loop, with PWM valve, stepper motor or via the e-throttle
- Idle-up for A/C, low battery, automatic in gear ¹ and catalyst heating
- Pull-away assist when the clutch is pressed
- Ignition angle controller, torque reserve and dashpot air
- Anti-jerk and load change damping

</details>

<details>
<summary><b>Sport, boost and flex fuel</b></summary>

- Launch control, flat shift and pit limiter
- Traction control using four wheel speeds from CAN
- Anti-lag with time and temperature limits
- Switchover to a second ignition map with its own rev limit and boost level
- Boost control with feed-forward, target per gear (up to 8th) and overboost cut
- Flex fuel: quantity, ignition, start, warm-up and boost by ethanol content
- Gear detection and shift light

</details>

<details>
<summary><b>CAN and gearboxes</b></summary>

- Two CAN buses, 125 to 1000 kbit/s, 11- and 29-bit identifiers, counters and checksums
- Template for the E46 cluster, rpm and oil temperature lights of the M3 cluster ¹
- Torque intervention: GM 5L40E, ZF 5HP, ZF 6HP, BMW SSG
- Throttle blip on gearbox request: SSG, 5HP with SMG simulation, 6HP (BN2000), 8HP, VW DSG DQ250 (PQ35/PQ46), with a limit by engine speed
- Latest ignition angle during intervention as a map, remainder by injection cut or skipped sparks
- Gear detection up to 8th gear
- DCT is display only so far; 8HP torque intervention is untested and the transmission still lacks messages

</details>

<details>
<summary><b>Production car auxiliaries</b></summary>

- Starter with automatic start, A/C compressor, fan with run-on, radiator shutter, E-box fan
- Tank purge, secondary air, catalyst heating, electric thermostat
- Fuel pump via relay or PWM
- Alternator via BSD, oil level sensor, steering wheel buttons, rev counter
- Own start enable via switch or CAN. The EWS immobiliser is deliberately not replicated

</details>

<details>
<summary><b>Free inputs and outputs</b></summary>

- Six freely programmable outputs with conditions, hysteresis, delay and PWM
- Optionally acting on ignition angle and fuel quantity, for example for water injection
- Three more switched outputs for exhaust flap or variable intake manifold
- 14 switch functions, each via pin, analogue input, steering wheel button or CAN

</details>

<details>
<summary><b>Engine protection and diagnosis</b></summary>

- Lean cut, oil pressure and oil temperature protection, ignition retard with hot intake air
- Exhaust temperature model with enrichment for component protection
- Misfire detection per cylinder, with rough road detection and a pause when the tank is empty
- Catalyst check and plausibility checks for sensors, switches, CAN and output stages
- Fault memory with 49 fault codes, check engine light with driving cycles
- OBD via K-Line: services 01 to 07 and 09 with vehicle identification number
- Actuator test with the engine stopped

</details>

<details>
<summary><b>Saving and data</b></summary>

- Load and save complete engine configurations, keep your own engines as templates
- Flash storage with room for 35 consecutive saves. If a save is interrupted, the previous one stays valid
- Every file is checked for version, length and limits before writing
- Live values and adjustment while running via K-Line
- Log definition for TunerPro, not tried there yet

</details>

<sub>¹ Built in, but without its own test so far.</sub>

## Status

**Current state: version 33 (v0.33.0), 1 January 2027.** PowerPC build, full test suite on model and emulator, package integrity and Windows demo backend passed. [Download and checksums](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) · [Changelog](CHANGELOG.md) (German).


Tested on an ECU on the bench: tuner connection with live values (1 January 2027), installation, restoring, update and downgrade via K-Line with [flasher 8.3](flasher/README.en.md) (2 January 2027). Engine validation remains pending.

| Component | Implemented | Checked in simulation | On the ECU |
|---|:---:|:---:|:---:|
| Ignition, injection, trigger wheels | ✅ | ✅ Model and emulator | ⬜ |
| Start without the BMW program | ✅ | ✅ Model and emulator | ✅ Bench |
| Saving to flash | ✅ | ✅ Model and emulator | ⬜ |
| Install and restore via K-Line | ✅ | ✅ Simulated ECU | ✅ Bench |
| VANOS, e-throttle, lambda, knock, octane factor | ✅ | ✅ Model | ⬜ |
| Rev-match, torque, cruise control | ✅ | ✅ Model | ⬜ |
| Sport, boost, flex fuel | ✅ | ✅ Model | ⬜ |
| CAN, cluster, gearbox | ✅ | ✅ Model | ⬜ |
| Auxiliaries, protection, diagnosis, OBD | ✅ | ✅ Model | ⬜ |
| MS45.2 Tuner | ✅ | ✅ Demo backend tested on Windows | ✅ Connection, live values |

**Model** means the firmware runs on a PC against a simulated engine. **Emulator** means the finished machine code runs in an emulated PowerPC processor.

<details>
<summary><b>Run time in the emulator (Version 29 reference)</b></summary>

| Case | 3000 rpm | 7000 rpm |
|---|:---:|:---:|
| 6 cylinders, 60-2, basic setup | 100 % | 100 % |
| 6 cylinders, 60-2, many functions at once | 100 % | 100 % |
| plus production functions and diagnosis | 100 % | 100 % |
| 4 cylinders, 36-1, many functions at once | 100 % | 99.6 % |
| 8 and 12 cylinders, experimental | 100 % | 100 % |
| Knock control and octane factor active | 100 % | 100 % |

Share of correctly placed sparks, without loss of sync. Memory timings are assumed and not yet measured on the ECU. With many functions at once, the slow controllers run at only 50 to 81 % of their rate at 7000 rpm.

</details>

**Still open**

- Measure the levels of the ignition and injection outputs, the crank edge and some pin assignments
- Check e-throttle, VANOS, lambda and knock with real components
- Check saving from the tuner and restarting on the ECU
- Tune all starting values on the engine

## Try it

**Without an ECU – start with the demo:** Download [Windows package v0.33.0](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1), unpack all of it and double-click `Tuner_Demo_starten.bat`. The tuner then runs against a simulated engine. The Windows demo backend passed automated testing; the ECU connection has been tested on the bench.

**On the bench,** only with a spare ECU and a K-Line adapter (program version 0044570LO02S):

1. Get the [flasher](flasher/README.en.md) and `MS45.2_standalone_V33.bin` from the [release files](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1).
2. Double-click the flasher and choose **2**. It first backs up the whole ECU (about 5 minutes); keep those files.
3. In the tuner, go through the assistant (**F4**) and then the checklist (**F3**).
4. To go back to BMW, double-click the flasher and choose **3**; it finds the backup by itself. A BDM adapter as a fallback is recommended.

> [!CAUTION]
> Do not connect any ignition coils before the levels have been measured with an oscilloscope. With the wrong polarity they are permanently energised.

In detail, with test plan and target values: [guide](docs/en/Guide.html) (download it and open it in your browser).

## Two paths

| [BMW M54](docs/en/BMW.md) | [Your own engine](docs/en/Frei.md) |
|---|---|
| 325i and 330i with MS45.1 | 1 to 6 cylinders, 8 and 12 experimental, car or motorcycle |
| Enter the starting values yourself, tunes for M54B25 and M54B30 are not included | Tuner calculates cautious values for the first start |
| VANOS, e-throttle, cluster and gearbox via CAN | Assign trigger, outputs, sensors and switches freely |

## How it is built

<p align="center"><img src="assets/aufbau-en.svg" alt="Structure: sensors and switches feed the MS45.2 firmware, which controls ignition, injection and auxiliaries; CAN to the vehicle, K-Line to the tuner" width="100%"></p>

## Roadmap

- [x] Own engine core, drivers and start without the BMW program
- [x] MS45.1 functions rebuilt with own methods
- [x] Sport functions, rev-match and free engine selection
- [x] Tuner with assistant, checklist and demo, in German and English
- [ ] Bench: spare ECU with trigger wheel and oscilloscope, without coils and injectors
- [ ] First engine run
- [ ] Tuning on the engine
- [ ] Gearbox and CAN in the vehicle

## Contributing

| Folder | Contents |
|---|---|
| [Windows package v0.33.0](https://github.com/DanielF1978/MS45.2/releases/tag/v0.33.1) | Tuner for Windows, ready to run, brings its own Python |
| [Flasher](flasher/README.en.md) | installs MS45.2 via K-Line and restores BMW |
| [`docs/`](docs/) | [Guide (German)](docs/Anleitung.html), [features](#features), [hardware](docs/en/Hardware.md), [comparison](docs/en/Vergleich.md) |
| [`firmware/`](firmware/) | Source code of the firmware (C) and the tuner (Python) |
| [`tests/`](tests/) | Checks against model and emulator |

```sh
sh firmware/absichern.sh      # build everything, check sizes, version and limits
sh tests/alle_tests.sh        # all tests, or only some: sh tests/alle_tests.sh can klopf
```

It is built on Linux or WSL with `gcc`, `clang`, `lld`, `llvm` and Python 3, plus `unicorn` for the emulator.

If you want to keep and extend the BMW program, see the sister project [MS45X](https://github.com/DanielF1978/MS45X).

---

## Coffee fund

If this project helps you, you can chip in for a coffee: [paypal.me/DanielF1978](https://paypal.me/DanielF1978). This is entirely voluntary. You get nothing in return and no donation receipt.

## License

[PolyForm Noncommercial 1.0.0](LICENSE): private and other noncommercial use is allowed, commercial use is not. Third-party parts: [LIZENZEN_DRITTER.md](LIZENZEN_DRITTER.md) (German).

<sub>BMW programs, dumps, maps and tunes derived from them are not included. How the ECU hardware is driven was found by analysing a unit, the code itself was written from scratch. This project is not affiliated with BMW, Siemens or Bosch. All trademarks belong to their owners.</sub>
