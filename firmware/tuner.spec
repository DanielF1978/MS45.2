# PyInstaller-Spezifikation fuer die Tuning-Oberflaeche als eigenstaendiges Windows-Programm.
# Einmalig unter Windows bauen (siehe winbuild/README.txt): pyinstaller tuner.spec
a = Analysis(
    ['tuner.py'],
    pathex=['hw'],
    binaries=[('winbuild/libengine.dll', '.'), ('winbuild/libfw.dll', '.')],
    datas=[("ui.html", "."), ("englisch.json", ".")],
    hiddenimports=['params', 'params_help', 'erklaerung', 'grenzen', 'herkunft', 'cal', 'tune', 'sim', 'nativelib', 'demo_sim', 'hfm_kennlinien', 'candef', 'momente', 'gpo', 'test_hw'],
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='tuner', console=True, onefile=True,
)
