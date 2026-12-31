# Configure a different engine

A used MS45.1 is the hardware basis. Model/emulator tests only. Use the F4 assistant for seven steps and calculated initial values; no reflashing is needed for configuration.

## 1. Engine setup (applied after restart)
| Setting | Options |
|---|---|
| Cylinders | 1–6, dedicated outputs |
| 8 and 12 | Experimental wasted spark / batch, two cylinders per output |
| Trigger wheel | Teeth and gap configurable; tested patterns: 12-1, 24-1, 36-1, 36-2, 60-2 in simulation |
| Cam sensor | Optional; wasted spark without it |
| Outputs | Assign by cylinder and auxiliary |

## 2. Load and fuel
- HFM, MAP (speed density) or alpha-N; switch or blend by rpm.
- Lambda via factory controller, external wideband, narrowband or CAN.
- Frequency input for ethanol or speed sensor.
- Calculate fuel from injector flow, displacement, fuel properties and target lambda.
- Ignition 20 × 16, VE 12 × 12, wall film correction and flex fuel.

## 3. Calibration
- PC tuner via K-Line: maps, curves, live values and target-lambda autotune. ECU connection not yet tested.
- Save configuration to flash or file. Back up external flash, MPC and EEPROM before installation.

## 4. Extend
- Configurable CAN: 16 messages, 72 signals with scaling, counters and checksums.
- Displacement-based torque model; boost by gear; second ignition map and shift light.
- Six programmable outputs with conditions and PWM, tachometer signal.
- Switched outputs for exhaust flap or variable intake.
- 14 switch functions via pin, analogue input or CAN.
- PWM idle valve, stepper or e-throttle; fuel and ignition trim by cylinder.

## Check first
Direct ignition drivers may not suit smart coils. Use high-impedance injectors; paired loads for 8/12 cylinders are unverified. One throttle H-bridge only. Check crank sensor type and verify the pinout with measurements.
