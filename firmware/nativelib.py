"""Findet und laedt die eigenen nativen Bibliotheken (libengine, libfw), egal ob aus dem
Quellbaum (Linux/WSL, .so, ggf. selbst mit gcc gebaut), aus `winbuild/` (vorgebaute .dll fuer
Windows, siehe winbuild/README.txt) oder aus einem PyInstaller-Programm (tuner.exe) heraus.
Author: DanielF1978"""
import os, sys, ctypes as C

def _dirs():
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    if getattr(sys, '_MEIPASS', None):
        out.append(sys._MEIPASS)
    out += [here, os.path.join(here, 'hw'), os.path.join(here, 'winbuild'), os.getcwd()]
    return out

def find(name):
    """name ohne Endung, z. B. 'libengine' oder 'libfw'."""
    ext = '.dll' if sys.platform == 'win32' else '.so'
    for d in _dirs():
        p = os.path.join(d, name + ext)
        if os.path.exists(p):
            return p
    raise FileNotFoundError('%s%s nicht gefunden (gesucht in: %s)' % (name, ext, ', '.join(_dirs())))

def load(name):
    return C.CDLL(find(name))
