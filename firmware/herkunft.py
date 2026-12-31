"""Einordnung der Einstellungen fuer die Oberflaeche.
Gilt nur, solange ein Feld noch den gelieferten Wert hat; das prueft die Oberflaeche. Author: DanielF1978
  mess  vor dem ersten Start am Geraet messen
  proj  Anschluss oder Ausstattung, legst du fest
  vor   Vorschlagswert, keine Seriendaten"""

LISTE = {
    'mess': 'fq_ch crank_rising inj_invert ign_invert etc_dir_inv etc_brake_inv etc_on idle_out idle_out2',
    'proj': 'ncyl zyl_paar cyl_tdc teeth missing load_mode sm_on sm_ruhe lam_fuel idle_mode wf_on tq_on canf cans can_on can_rate vin aus_tank_ch '
            'aus_tank_min inj_flow cam_on cam_ch cam_rising lam_on lam_src lam_bank2 fix_on fix_adv sys_fix hfm_ncyl gpo tacho_ppr knk_sensor',
}
WIE = {
    'knk_win_a': 'Mittel über Zylinder und Last',
    'knk_win_l': 'Mittel über Zylinder und Last',
    'air_ref_mg': 'aus dem Hubraum gerechnet',
    'gear_rpm': 'Schätzwerte, je Gang am Fahrzeug messen',
    'gear_tol': 'Vorschlag zu den geschätzten Übersetzungen',
    'fq_ppkm': 'Impulse je Kilometer am Fahrzeug prüfen',
    'fq_ch': 'Eingang des Raddrehzahlsignals, Steckerpin noch nicht bestätigt',
    'adv_clt': 'gesetzt, nur Rücknahme bei Überhitzung',
    'etc_on': 'bleibt aus, bis die Endstufe gemessen ist',
    'idle_out': 'Pinfolge des Stellers noch offen',
    'idle_out2': 'Pinfolge des Stellers noch offen',
    'lam_min_clt': 'vorsichtig hoch gewählt',
}
_VON = {n: k for k, v in LISTE.items() for n in v.split()}


def von(name):
    """(Herkunft, Zusatz)"""
    k = _VON.get(name)
    if not k:
        k = 'proj' if name.startswith(('ch_', 'sw_')) or name.endswith('_out') else 'vor'
    return k, WIE.get(name, '')
