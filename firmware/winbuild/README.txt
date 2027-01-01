**Fertiges Buendel ohne jedes eigene Python unter Windows**: `make_bundle.sh` (unter Linux/WSL
ausfuehren) baut ein vollstaendiges tuner-windows.zip mit eigener, kleiner Python-Umgebung
(vom oeffentlichen Projekt astral-sh/python-build-standalone), pyserial, allen eigenen Dateien
und den beiden .dll aus diesem Ordner - einfach entpacken und Tuner_Demo_starten.bat /
Tuner_starten.bat doppelklicken, kein Python auf dem Zielrechner noetig. Fuer den Release-Kandidaten gibt es noch kein fertiges ZIP. Siehe release/README.md.

`build_exe.bat` (siehe unten) ist der andere Weg: ein einzelnes `tuner.exe`, braucht aber
einmalig Python auf dem Rechner, der es baut.

libengine.dll und libfw.dll (im fertigen Buendel enthalten) sind vorgebaute Windows-Bibliotheken fuer
tuner.py --demo bzw. tuner.exe. Sie werden gebraucht, weil die Simulation und die
Kalibrier-Struktur in C geschrieben sind (engine.c, hw/*.c) und sonst ein C-Compiler
noetig waere. Gebaut am 01.01.2027 mit dem quer kompilierenden gcc-mingw-w64 unter Linux
(x86_64-w64-mingw32-gcc), aus genau demselben Quellcode wie die *.so-Dateien unter
Linux/WSL. **Nicht auf echtem Windows ausgefuehrt/geprueft**.

Falls diese Dateien fehlen oder nicht zur eigenen Windows-Version passen, selbst neu bauen:
1. MSYS2 installieren (https://www.msys2.org/), darin "pacman -S mingw-w64-x86_64-gcc"
2. In der MSYS2-MinGW64-Konsole, im Ordner firmware/:
   gcc -O2 -shared engine.c -o winbuild/libengine.dll -lm
   gcc -O2 -DSIMULATE -DFEAT_KSP=1 -DFEAT_BMW_DIAG=1 -shared -fPIC engine.c hw/tpu.c hw/fw.c hw/adc.c hw/io.c hw/out.c hw/func.c hw/etc.c hw/lambda.c hw/knock.c hw/kline.c hw/can.c hw/save.c hw/ksp.c hw/protect.c hw/nk.c hw/gpo.c hw/serie.c hw/fahr.c hw/diag.c hw/obd.c hw/bus.c hw/saugrohr.c hw/revmatch.c hw/model.c -lm -o winbuild/libfw.dll
   (Aufruf vom Ordner firmware/ aus)

Die eigentliche Firmware (fuers Steuergeraet) baut weiterhin nur mit clang/ld.lld fuer
PowerPC (siehe flash/standalone_build.sh) - das hier betrifft ausschliesslich die
Tuning-Oberflaeche auf dem PC, nicht die Firmware selbst.
