"""Ersatz fuer das echte Steuergeraet: tuner.py gegen das eigene Modell statt gegen ein Kabel.
Zum Ansehen und Ausprobieren der Oberflaeche ohne Steuergeraet, auch ohne K-Line-Adapter.
Unter Windows (auch in tuner.exe) werden die mitgelieferten, fertig gebauten Bibliotheken aus
winbuild/ benutzt (siehe winbuild/README.txt) - kein Compiler noetig. Unter Linux/WSL (Quellbaum)
baut dieses Modul libfw.so/libengine.so beim ersten Lauf selbst, mit demselben gcc, der schon fuer
die eigene Firmware noetig ist. Author: DanielF1978"""
import ctypes as C, os, subprocess, sys, threading, time
import nativelib

HIER = os.path.dirname(os.path.abspath(__file__))
HW = os.path.join(HIER, 'hw')
D = C.c_double


def _bauen(pfad, quelle, extra=''):
    name = os.path.splitext(os.path.basename(pfad))[0]
    try:
        nativelib.find(name)
        return                                          # schon da (Quellbaum) oder mitgeliefert (winbuild/, tuner.exe)
    except FileNotFoundError:
        pass
    if sys.platform == 'win32' or getattr(sys, 'frozen', False):
        raise RuntimeError('%s fehlt und wird unter Windows nicht selbst gebaut (siehe winbuild/README.txt).' % name)
    print('baue %s ...' % pfad)
    cmd = 'gcc -O2 -shared -fPIC %s %s -lm -o %s' % (quelle, extra, os.path.basename(pfad))
    r = subprocess.run(cmd, shell=True, cwd=os.path.dirname(pfad))
    if r.returncode or not os.path.exists(pfad):
        raise RuntimeError('Bauen fehlgeschlagen: %s\n(braucht einen C-Compiler, z. B. gcc)' % cmd)


# Muss vor "import cal, tune" in tuner.py geschehen - cal.py laedt firmware/libengine.so schon beim
# Importieren. tuner.py importiert demo_sim deshalb vor cal/tune, wenn --demo angegeben ist.
_bauen(os.path.join(HIER, 'libengine.so'), 'engine.c')
_bauen(os.path.join(HW, 'libfw.so'),
       '../engine.c tpu.c fw.c adc.c io.c out.c func.c etc.c lambda.c knock.c kline.c '
       'can.c save.c ksp.c protect.c nk.c gpo.c serie.c fahr.c diag.c obd.c bus.c saugrohr.c revmatch.c model.c', '-DSIMULATE -DFEAT_KSP=1 -DFEAT_BMW_DIAG=1')


class SimEcu:
    """Verhaelt sich wie tune.Ecu, aber gegen das Modell. Laeuft eine einfache, sich langsam
    aendernde Leerlaufsituation nach, damit sich in der Oberflaeche etwas tut; fuers Ansehen der
    Bedienung und zum Ausprobieren von Autotune reicht das, keine echten Messwerte."""
    def __init__(self, rpm=900, cfg=None):
        sys.path.insert(0, HIER); sys.path.insert(0, HW)
        import sim, test_hw as T
        self._sim, self._T, self.L = sim, T, T.L
        L = self.L
        L.sim_reset.argtypes = [C.POINTER(D), C.POINTER(D), C.c_int, D, D, C.c_int]
        L.sim_begin.argtypes = [C.c_void_p]; L.sim_go.argtypes = [D]; L.sim_time.restype = D
        if cfg is None:
            cfg = sim.config(); cfg.ase_ms = 0          # mitgegebene Konfiguration unveraendert lassen
        self.cfg = cfg
        self._t = (D * 1)(0.0); self._r = (D * 1)(rpm)
        L.sim_reset(self._t, self._r, 1, 0.0, 0.0, 1)
        T.apply(cfg, 15, 45)
        L.sim_begin(C.byref(cfg))
        L.sim_go(1500.0)
        self.buf = b''
        self._t0 = time.monotonic(); self._an = None; self._alter = 0
        self._lock = threading.Lock()                  # nur ein Aufrufer gleichzeitig im Modell

    def warten(self, s):
        with self._lock: self.L.sim_go(s * 1000)

    def stehen(self, an):
        """Motor des Modells ab- oder wieder anstellen: eine ganze Konfiguration laesst sich nur im Stand laden."""
        with self._lock:
            if an: self._lauf = self._r[0]; self._r[0] = 0.0
            else: self._r[0] = self._lauf
            self.L.sim_go(1500.0)

    def uhr(self):
        """Sekunden im Modell. Wartezeiten zaehlen danach, sonst gilt ein langsamer Rechner als stummes Steuergeraet."""
        with self._lock: return self.L.sim_time() / 1e6

    # --- wie serial.Serial, siehe tune.Ecu.__init__ ---
    def reset_input_buffer(self):
        with self._lock:
            self._hole(); self.buf = b''

    def write(self, d):
        with self._lock:
            a = (C.c_uint8 * len(d))(*d); self.L.sim_sci_send(a, len(d))

    def _hole(self):
        a = (C.c_uint8 * 4096)(); n = self.L.sim_sci_recv(a); self.buf += bytes(a[:n])

    def read(self, n):
        """Jedes Mal etwas Zeit vergehen lassen, dabei die Drehzahl im Leerlauf leicht schwanken
        lassen (wie ein Fuss, der locker auf dem Pedal liegt), nur fuers Ansehen der Oberflaeche."""
        with self._lock:
            zeit = time.monotonic() - self._t0
            tps = 15 + (3 if int(zeit) % 8 < 4 else -3)
            self._alter += 1
            if tps != self._an or self._alter > 50:         # das Umrechnen der Fuehler dauert laenger als das Modell selbst
                self._T.apply(self.cfg, tps, 45); self._an, self._alter = tps, 0
            self.L.sim_go(5.0)
            self._hole()
            r, self.buf = self.buf[:n], self.buf[n:]
            return r
