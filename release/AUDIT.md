# Windows package audit / Paketprüfung

## Original v29 package (private archive)
- Filename: MS45.2_Tuner_Windows.zip
- SHA-256: 24297163a747d1a84ab88b86e601ecfaa91b9274b76c855dfa56e84e00e5ccc7
- Git blob: d520ee8b5d88dd6aaff6db19985c925b42965095 (matches repository)
- Size: 13,488,841 bytes; 1,558 archive entries; CRC test passed. No absolute archive paths or parent traversal found.
- 26 bundled project files match the GitHub source blobs byte for byte. README_EN.txt differs because it was amended after the old ZIP; the two DLLs are not checked into source, so binary/source equivalence cannot be established.
- Windows x64 PE DLL headers and imports inspected: both custom DLLs import KERNEL32.dll and msvcrt.dll. Neither has a PE signature directory. They were not executed.
- Python distribution includes python/LICENSE.txt. pip 26.3.1 includes its metadata and vendor licenses. pySerial 3.5 appears only as the serial/ source directory: no dist-info or complete BSD-3-Clause license file was found. See https://github.com/pyserial/pyserial/blob/master/LICENSE.txt. Retain the full license text and original wheel metadata in the next package.
- Project LICENSE, HAFTUNG.md and LIZENZEN_DRITTER.md present.
- No obvious automotive dump/definition file extensions among project files. A search for the maintainer's known private email fingerprint, including UTF-16LE, found no hits inside the archive; no email addresses in project text. This is a limited static scan, not proof of legal provenance or absence of all personal data or malware.
- Windows runtime acceptance and real ECU validation are not performed.

## Candidate v30
Native GCC host libraries compiled. Lambda/knock regression and explicit firmware+tuner configuration-boundary test passed. The source branch excludes the old Windows zip and disables the HTML builder's embedded firmware until a new full build. Firmware/Windows binary rebuild, full PowerPC emulator regression, exact dependency/license audit and Windows acceptance remain required. No public release yet.

DE: Das Originalpaket ist byteidentisch mit dem bisherigen GitHub-Archiv. Es fehlt die vollständige pySerial-Lizenzdatei. Der neue Paketierungsablauf übernimmt die kompletten Wheel-Metadaten und den unveränderten Lizenztext aus dem offiziellen Upstream-Tag v3.5. Keine Ausführung unter Windows und keine juristische oder Malware-Freigabe. Die neue Kandidatenversion 30 darf erst nach vollständigem Build, Tests und Paketprüfung veröffentlicht werden.

## Packaging correction
The full v30 firmware build and all 42 regression groups passed in Actions run 53000187116; packaging then stopped at the license-presence gate. Independently downloaded pySerial 3.5 wheel matches its pinned PyPI SHA-256 but does not contain a full license file. The exact upstream license at https://github.com/pyserial/pyserial/blob/v3.5/LICENSE.txt is now vendored verbatim (Git blob 8920d4ee89b8e7ad5ea54eb91d48e33473c3a9a1; SHA-256 f91cb9813de6a5b142b8f7f2dede630b5134160aedaeaf55f4d6a7e2593ca3f3) and verified before bundling. Preflight ran successfully with the exact pinned Python tar archive and pySerial wheel. No firmware or test behavior changed. The new package and Windows execution still require a successful pipeline run.
