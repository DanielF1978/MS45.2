# Release preparation / Release-Vorbereitung

**Source revision 33 — pre-release only. Installation, restore and tuner connection tried on one bench ECU; engine control never run on an engine or vehicle.** Version 29 binaries are deliberately not included in this branch; the HTML image builder is a disabled source template until a successful PowerPC build. The official v29 screenshots and metrics describe the prior revision. No engine/controller hardware validation.

1. Linux/WSL prerequisites: GCC, Clang, LLD, LLVM, MinGW-w64 x86_64 GCC, Python 3 and Unicorn.
2. Obtain the upstream Windows x86_64 CPython runtime archive (python-build-standalone) and pyserial 3.5 wheel from their official sources. Independently check the official checksums. Inspect the licenses of the exact selected versions.
3. Run `sh release/build.sh /path/runtime.tar.gz EXPECTED_SHA256 /path/pyserial-3.5.whl EXPECTED_SHA256`. The command runs the original full firmware build and test suite, rebuilds Windows DLLs, retains dependency metadata and the verified upstream license text, writes versioned artifacts and SHA256SUMS.txt. Never publishes anything. Set `PREFLIGHT_ONLY=1` to validate and stage the exact dependencies and license without compiling or producing a package. Dependency and license preflight executes before the long regression suite.
4. Review archive content for proprietary material, personally identifying information, and redistribution obligations. Complete [Windows acceptance](WINDOWS_TEST.md).
5. Only then create a fresh private repository from a reviewed working tree without its old Git history. Check commit author/committer addresses, repository files and archive contents. After approval, create GitHub draft prerelease `v0.33.0` with the exact tested assets, notes, checksums and hardware-test limitation. Publication is a separate step.

DE: Die Windows-Pakete und der PowerPC-Code wurden in dieser Umgebung nicht gebaut. Die Ergebnisse vorhandener Version-29-Binärdateien dürfen nicht auf Version 30 übertragen werden. Die lokale Linux-Modellprüfung ersetzt weder die Windows-Abnahme noch die Hardwarevalidierung.
