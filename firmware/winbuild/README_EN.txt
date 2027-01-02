MS45.2 Tuner, ready to run on Windows, no Python required
=========================================================

Extract the whole ZIP. Tunes for specific engines are not included, the assistant (F4)
calculates cautious starting values.

- Tuner_Demo_starten.bat  try the interface without an ECU (calculated engine)
- Tuner_starten.bat       with the ECU and a K-line cable. The COM port is listed in
                          Device Manager under "Ports (COM & LPT)"

The interface opens in the default browser. Keep the .bat window open.

Language: German if Windows is set to German, otherwise English. Switch at any time with
DE/EN at the top right or in the assistant. Your choice also applies at the next start.
Saved files work in both languages.

Levels: Beginner, Pro, Expert (top right). Higher levels show more settings.
Dot next to each setting: origin of the value, see the Help menu.
Set up engine: assistant with F4. It asks for the basic configuration in 7 steps, shows
all changes and does not switch any output on.
Own engine: enter the data without a template, the tuner calculates cautious starting
values. They are not ready to drive. Engines saved with "Store" are in your user folder
under MS45X_Motoren and are then offered as templates.
Files and stored engines from versions 25 to 27 can still be loaded.
Maps: engine speed is on the horizontal axis. Transpose tables copied to Excel from
version 25 before pasting them.
8 and 12 cylinders: selectable in the assistant, experimental.
Automatic transmission: CAN templates in the "ECU" menu, "Transmission on CAN".
Knock control: background level, peaks and learned values are in the "ECU" menu,
"Knock values". The learned octane factor can be reset there as well.
Rev-Match: measure the ratio per gear in the "ECU" menu first, only then switch it on.
Before the first start: checklist with F3.

- Tuner and ECU firmware must come from the same package. If the version differs, the
  tuner says so and changes nothing.
- A new program in the ECU erases the stored state. Save it as a file first (Ctrl+S).
- "Start-up values" (polarity, wiring, sensors, functions on/off) are collected and only
  written with "Apply start-up values". Ignition on, engine off. Learned values and the
  fault memory are cleared.
- If your VIN is in the configuration, it is also in every saved file.

Please start the demo first. A Windows runtime test still needs confirmation; the ECU connection has only been tested on a bench, without an engine. The package is unsigned. Verify its origin and integrity before execution; do not bypass security warnings for an untrusted download.

Included: Python 3.12.16 (astral-sh/python-build-standalone), pyserial, plus
winbuild\libfw.dll and libengine.dll (built for Windows under Linux).
