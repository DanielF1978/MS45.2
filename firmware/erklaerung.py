"""Erklaerungen der Oberflaeche je Feld, eine Zeile je Feld: feld|Text. Fehlt ein Feld, gilt der Kommentar aus engine.h
(params_help.py) mit Umlauten. Author: DanielF1978"""
import re

TEXT = """
ncyl|Anzahl der Zylinder, 1 bis 6. Bei 8 und 12 Zylindern steht hier die Zahl der Ausgänge, also 4 oder 6.
zyl_paar|Experimentell. Je zwei Zylinder, die 360° versetzt zünden, teilen sich einen Zünd- und einen Einspritzausgang. Die Zylinderzahl zählt dann Ausgänge: 4 für einen Achtzylinder, 6 für einen Zwölfzylinder. Am einfachsten über den Assistenten einrichten.
disp_ccm|Gesamter Hubraum. Wird nur gebraucht, wenn die Einspritzzeit aus dem Düsendurchfluss gerechnet wird.
load_mode|Woraus das Steuergerät die Luftmenge bestimmt. M54 mit Luftmassenmesser: HFM. Das Saugrohrmodell arbeitet nur mit HFM.
cyl_tdc|Oberer Totpunkt jedes Zylinders, gezählt ab Zylinder 1. Beim M54 mit Zündfolge 1-5-3-6-2-4 richtig vorbelegt.
ch_inj|Ausgang der Einspritzventile je Zylinder. Für den BMW-Kabelbaum richtig vorbelegt.
ch_ign|Ausgang der Zündspulen je Zylinder. Für den BMW-Kabelbaum richtig vorbelegt.
inj_invert|Polung der Einspritzausgänge. „nein“ heißt: Ausgang high = Ventil offen. Falsch herum stehen die Ventile dauernd offen und fluten den Motor. Vor dem ersten Start am Oszilloskop messen.
ign_invert|Polung der Zündausgänge. „nein“ heißt: Ausgang high = Spule lädt. Falsch herum stehen die Spulen dauernd unter Strom und brennen durch. Erst am Oszilloskop messen, dann Spulen anschließen.
teeth|Zahnteilungen des Geberrads einschließlich der fehlenden Zähne. M54: 60.
missing|Fehlende Zähne in der Lücke. M54: 2.
tooth0_btdc|Kurbelwinkel vom ersten Zahn nach der Lücke bis zum oberen Totpunkt von Zylinder 1. Mit festem Zündwinkel und Zündlichtpistole prüfen: Zeigt die Pistole mehr Frühzündung als eingestellt, ist der Wert zu klein.
crank_rising|Flanke des Kurbelsensors, die ausgewertet wird. Falsch gewählt stimmt der Zündzeitpunkt nicht oder wandert mit der Drehzahl.
fix_on|Hält den Zündwinkel fest, um ihn mit der Zündlichtpistole zu prüfen. Danach wieder ausschalten.
fix_adv|Zündwinkel, der bei „Fester Zündwinkel“ gilt.
cam_on|Signal der Nockenwelle auswerten. Nötig für sequentielle Einspritzung und für die VANOS. Aus: jede Kurbelumdrehung wird gezündet und die halbe Menge eingespritzt.
cam_rising|Flanke des Nockenwellengebers, die ausgewertet wird.
cam_ch|Eingang des Nockenwellengebers. Die Serie benutzt 10 (Einlass) und 12 (Auslass).
cam_angle|Kurbelwinkel, bei dem die Nockenflanke in Ruhelage erwartet wird.
cam_win|So weit darf die Flanke vom erwarteten Winkel abweichen.
inj_seq_angle|Einspritzbeginn nach dem Zünd-OT, wenn mit Nockensignal sequentiell eingespritzt wird.
ch_clt|Eingang des Kühlwasserfühlers.
clt_ntc|Rechnet das Fühlersignal in die Wassertemperatur um. Vorgabe: NTC 2,5 kΩ bei 20 °C nach Bosch-Tabelle mit angenommenem Vorwiderstand. Am eigenen Gerät nachmessen, bei kaltem Motor mit der Umgebungstemperatur vergleichen.
ch_iat|Eingang des Ansaugluftfühlers.
iat_ntc|Rechnet das Fühlersignal in die Ansauglufttemperatur um. Vorgabe: NTC 2,5 kΩ bei 20 °C nach Bosch-Tabelle mit angenommenem Vorwiderstand. Am eigenen Gerät nachmessen.
ch_tps|Eingang des Drosselklappenpotis 1.
tps_adc0|Rohwert bei geschlossener Drosselklappe. Mit dem Messwert „Klappenpoti 1“ vergleichen.
tps_adc100|Rohwert bei ganz offener Drosselklappe. Mit dem Messwert „Klappenpoti 1“ vergleichen.
ch_map|Eingang des Saugrohrdrucksensors. Der M54 hat ab Werk keinen.
map_kpa0|Druck, den der Sensor bei 0 V meldet.
map_kpa1023|Druck, den der Sensor bei 5 V meldet.
ch_vbat|Eingang der Batteriespannung.
vbat_mv1023|Batteriespannung bei vollem Rohwert. Anpassen, bis der Messwert zum Multimeter passt.
ch_kl15|Eingang für Zündung ein (Klemme 15).
ch_hfm|Eingang des Luftmassenmessers.
air_ref_mg|Luftmasse je Zylinder und Arbeitsspiel bei 100 % Füllung. Bezugswert für alle Lastachsen: M54B25 495 mg, M54B30 591 mg.
hfm_curve|Rechnet das Signal des Luftmassenmessers in kg/h um. M54B25 und M54B30 haben verschiedene Kennlinien. Nur bei stehendem Motor änderbar.
hfm_corr|Korrigiert die gemessene Luftmasse. 100 % = keine Korrektur.
hfm_fb|Füllung über Drosselklappe und Drehzahl, wenn der Luftmassenmesser ausfällt.
hfm_ncyl|Zylinder, die durch diesen Luftmassenmesser atmen. 0 = alle.
hfm_raw_min|Liegt das Signal darunter, gilt der Luftmassenmesser als defekt.
hfm_raw_max|Liegt das Signal darüber, gilt der Luftmassenmesser als defekt.
hfm_limp_rpm|So hoch darf der Motor drehen, solange der Luftmassenmesser defekt ist.
sm_on|Rechnet die Luft im Zylinder statt nur die Luft am Luftmassenmesser. Bei Gasstößen füllt der Luftmassenmesser zuerst das Saugrohr, ohne Modell stimmt die Menge dann kurz nicht. „führt die Füllung“ ist der vorgesehene Betrieb, der Luftmassenmesser gleicht im Dauerzustand ab.
sm_ruhe|Benutzt zusätzlich das Füllungskennfeld für die Ruhelage der Nockenwellen. Überblendet wird nach der gemessenen Nockenstellung. Aus: es gilt immer das Kennfeld der Sollstellung.
ve_ruhe|Füllung, wenn die Nockenwellen in Ruhelage stehen: VANOS aus, noch nicht eingerichtet, kaltes Öl oder Ausfall. Solange Nockengeber und VANOS nicht eingerichtet sind, gilt nur dieses Kennfeld. Oben im Fenster steht, welches gerade wirkt.
ve|Füllung des Zylinders. Mit Luftmassenmesser und Saugrohrmodell gilt dieses Kennfeld für die Sollstellung der VANOS, die Achse ist der Saugrohrdruck. Mit MAP oder Alpha-N ist es das einzige Füllungskennfeld. Oben im Fenster steht, ob es gerade wirkt.
sm_vol|Luftvolumen zwischen Drosselklappe und Einlassventilen. 9 l sind geschätzt. Zu klein: beim Gasgeben kurz zu fett, zu groß: kurz zu mager.
sm_abgl|Wie stark der Luftmassenmesser das Modell im Dauerzustand nachzieht. 0 = gar nicht.
sm_area|Wirksamer Querschnitt der Drosselklappe über der Öffnung.
sm_isa|Wirksamer Querschnitt des ganz offenen Leerlaufstellers.
baro_on|Menge nach dem Umgebungsdruck anpassen. Wirkt auf die Einspritzung nur bei Alpha-N, beim Saugrohrmodell auf den Druck vor der Klappe.
ch_baro|Eingang des Umgebungsdrucksensors. Gleicher Kanal wie der Wasserfühler = kein Sensor.
ch_kaus|Eingang des Fühlers am Kühleraustritt.
ch_ecu|Eingang des Temperaturfühlers im Steuergerät.
fq_use|Was am Frequenzeingang hängt: Ethanolsensor oder Geschwindigkeitssignal.
fq_ch|Eingang für das Frequenzsignal: 10 oder 12, ab Version 25 auch 22 für das Raddrehzahlsignal des E46. Darf nicht zugleich Nockeneingang sein.
fq_ppkm|Impulse je gefahrenem Kilometer, nur für das Geschwindigkeitssignal.
ch_sw|Zwei freie Analogeingänge für Schalter.
lam_map|Gewünschtes Gemisch über Drehzahl und Last. 1,000 = stöchiometrisch, kleiner = fetter.
lam_fuel|Rechnet den Lambda-Sollwert in die Einspritzmenge ein. Aus: das Kennfeld ist nur Sollwert für Regler und Autotune.
inj_flow|Durchfluss je Düse beim Prüfdruck. 0 = es gilt die Einspritzzeit bei 100 % VE direkt.
req_fuel_us|Einspritzzeit je Arbeitsspiel bei 100 % Füllung. Gilt, solange der Düsendurchfluss 0 ist. Andere Düsen: im Verhältnis der Durchflüsse umrechnen.
inj_ref_kpa|Druck, bei dem der Düsendurchfluss gemessen ist.
sys_kpa|Kraftstoffdruck im Fahrzeug.
sys_fix|Am Saugrohr: der Druck an der Düse bleibt gleich. Fester Leistendruck: das Steuergerät rechnet den Saugrohrdruck heraus.
stoich|Luft-Kraftstoff-Verhältnis bei Lambda 1. Benzin etwa 14,7, E5 etwa 14,4, E85 etwa 9,8.
fuel_dens|Dichte des Kraftstoffs, Benzin etwa 745 g/l.
dead_vbat|Zeit, die die Düse zum Öffnen braucht. Wird zur Einspritzzeit addiert. Wirkt vor allem im Leerlauf.
inj_angle|Einspritzbeginn nach OT ohne Nockensignal.
crank_rpm|Darunter gelten Zündwinkel und Einspritzzeit für das Anlassen.
crank_kf|Einspritzzeit beim Anlassen. Kalter Motor braucht viel mehr. Springt er kalt nicht an, hier in kleinen Schritten ändern.
wue_kf|Mehrmenge, bis der Motor warm ist. 100 % = keine Mehrmenge.
ase_clt|Zusätzliche Menge direkt nach dem Start, klingt über die eingestellte Dauer ab.
ase_ms|So lange klingt die Nachstartanreicherung ab.
tpsdot_thr|So schnell muss das Gas geöffnet werden, damit die einfache Beschleunigungsanreicherung einsetzt. Wirkt nur bei ausgeschaltetem Wandfilm-Modell.
ae_us_per_pct|Zusätzliche Einspritzzeit je Prozent Gasänderung. Wirkt nur bei ausgeschaltetem Wandfilm-Modell.
dfco_rpm|Oberhalb dieser Drehzahl wird bei losgelassenem Gas nicht eingespritzt.
dfco_tps|Bis zu dieser Klappenöffnung gilt das Gas als losgelassen.
wf_on|Berücksichtigt den Kraftstoff, der sich an der Saugrohrwand niederschlägt. Ersetzt die einfache Beschleunigungsanreicherung.
wf_x|Anteil der Einspritzmenge, der an der Wand landet. Kalt mehr als warm.
wf_tau|Zeit, in der der Wandfilm verdampft.
schub_ms10|Wartezeit, bevor im Schub die Einspritzung abschaltet.
schub_fett|Mehrmenge beim Wiedereinsetzen nach dem Schub.
schub_fett_ds|So lange wirkt die Mehrmenge nach dem Schub.
schub_clt|Schubabschaltung erst ab dieser Wassertemperatur.
zyl_ti|Menge je Zylinder feinabgleichen, z. B. nach dem Kerzenbild.
last2|Zweites Signal für die Last, gemischt mit dem ersten oder als Ersatz bei Ausfall.
last2_mix|Anteil der zweiten Lastquelle über der Drehzahl.
ve2|Füllungskennfeld für die zweite Lastquelle.
adv|Zündwinkel vor OT über Drehzahl und Last, ausgelegt auf 91 Oktan. Größer = früher. Zu früh führt zum Klopfen und kann den Motor zerstören. Die Klopfregelung ist im Auslieferungsstand aus.
adv2|Zweites Zündkennfeld, ausgelegt auf 98 Oktan. Gilt, wenn die Kennfeldumschaltung über einen Schalter aktiv ist. Mit eingeschaltetem Oktanfaktor ist es das Kennfeld für 100 %, der Schalter ändert dann nur noch Ladedruck und Drehzahlgrenze.
adv_clt|Ändert den Zündwinkel nach Wassertemperatur. Im Auslieferungsstand nur Rücknahme bei Überhitzung.
iat_adv|Nimmt bei heißer Ansaugluft Zündung zurück. Nur Werte bis 0 erlaubt.
zyl_zw|Zündwinkel je Zylinder feinabgleichen. Plus = früher.
mz_n|Zusätzliche Funken je Zündung bei niedriger Drehzahl.
mz_rpm|Bis zu dieser Drehzahl werden Zusatzfunken gezündet.
dwell_vbat|Ladezeit der Zündspule über der Batteriespannung. Zu lang überhitzt die Spule, zu kurz gibt schwache Funken.
dwell_min_us|Kürzeste erlaubte Ladezeit.
dwell_max_us|Längste erlaubte Ladezeit, schützt die Spulen.
crank_adv|Fester Zündwinkel beim Anlassen.
idle_mode|Gesteuert: der Steller folgt nur der Vorsteuerung. Geregelt: er regelt auf die Solldrehzahl.
idle_target|Gewünschte Leerlaufdrehzahl über der Wassertemperatur.
idle_duty|Grundöffnung des Leerlaufstellers über der Wassertemperatur.
idle_out|Ausgang des Leerlaufstellers. Bleibt „–“, bis die Pinfolge des Stellers am Gerät geklärt ist.
idle_out2|Ausgang der zweiten Spule bei Stellern mit zwei Spulen.
idle_freq_hz|Taktfrequenz des Leerlaufstellers.
idle_kp|Sofortige Reaktion auf Abweichungen. Zu groß: die Drehzahl schwingt.
idle_ki|Langsames Nachregeln. Zu groß: die Drehzahl sägt.
idle_tps|Der Leerlaufregler arbeitet nur bis zu dieser Klappenöffnung.
idle_min|Weiter schließt der Regler den Steller nicht.
idle_max|Weiter öffnet der Regler den Steller nicht.
ll_ub_v10|Fällt die Batteriespannung zwei Sekunden unter diesen Wert, wird der Leerlauf angehoben.
ll_ub_n10|Anhebung des Leerlaufs bei schwacher Batterie. 0 = aus.
ll_fahr_n10|Anhebung des Leerlaufs bei eingelegter Fahrstufe im Stand (Automatik). 0 = aus.
ll_cs_n10|Mindestdrehzahl bei getretener Kupplung im Stand und beim Anrollen, damit der Motor beim Anfahren nicht absackt. 0 = aus. Braucht den Kupplungsschalter.
ll_cs_s|Erst so lange nach dem Start ist die Anfahrhilfe erlaubt.
ll_cs_vss|Bis zu dieser Geschwindigkeit wirkt die Anfahrhilfe. Sie schaltet 6 km/h darüber ab.
ll_zw_p|Der Leerlauf wird zusätzlich schnell über die Zündung geregelt: Winkel je 100 1/min Abweichung.
ll_zw_max|Größter Eingriff der Zündung in den Leerlauf.
ll_res|Zündung im Leerlauf absichtlich später, damit sie bei Last nachlegen kann.
ll_res_luft|Zusätzliche Luft als Ausgleich für die Momentenreserve.
ll_dash|Zusätzliche Luft beim Schließen des Gases, damit die Drehzahl nicht durchfällt.
ll_dash_ds|So schnell wird die zusätzliche Luft wieder abgebaut.
ll_lern|Merkt sich dauerhaft, wie weit der Steller im Leerlauf offen sein muss.
ll_step|Vier Ausgänge für einen Leerlaufsteller mit Schrittmotor.
ll_step_n|Gesamter Weg des Schrittmotors, halbe Schrittzahl.
rev_limit|Höchste Drehzahl. Darüber werden Kraftstoff oder Funken abgeschaltet.
rev_hyst|So weit muss die Drehzahl fallen, bis der Motor wieder läuft.
rev_cut|Was am Begrenzer abgeschaltet wird. Mit Katalysator nur Kraftstoff: ausgelassene Funken bringen unverbrannten Kraftstoff in den Katalysator.
rev_window|Unterhalb der Grenze fallen schon einzelne Funken aus, dadurch wird der Begrenzer weicher. 0 = hart.
rev_kalt|Niedrigere Drehzahlgrenze, solange der Motor kalt ist.
rev_gang|Eigene Drehzahlgrenze je Gang. 0 = keine.
rev_gang78|Eigene Drehzahlgrenze im 7. und 8. Gang. 0 = keine.
vmax|Höchstgeschwindigkeit. 0 = keine. Braucht ein Geschwindigkeitssignal.
fp_out|Ausgang des Kraftstoffpumpenrelais.
fp_pwm|Ein/aus für das Serienrelais, PWM für eine geregelte Pumpe.
fp_freq_hz|Taktfrequenz der geregelten Pumpe.
fp_prime_ms|So lange läuft die Pumpe nach Zündung ein, um Druck aufzubauen.
fp_duty|Leistung der geregelten Pumpe über dem Saugrohrdruck. 100 = dauernd ein.
fan_out|Ausgang des Elektrolüfters. „–“ heißt: das Steuergerät schaltet keinen Lüfter ein, den Motor dann nicht unbeaufsichtigt warmlaufen lassen.
fan_mode|Relais schaltet nur ein und aus, PWM regelt die Lüfterdrehzahl.
fan_on_c|Lüfter ein ab dieser Wassertemperatur.
fan_off_c|Lüfter aus unter dieser Wassertemperatur.
fan_freq_hz|Taktfrequenz des Lüfters. Serienlüfter erwarten oft eine niedrige Frequenz.
fan_duty|Lüfterleistung über der Wassertemperatur, nur bei PWM.
fan_fail|Lüfterleistung, wenn der Wasserfühler defekt ist.
th_out|Ausgang der Heizung im Kennfeldthermostat.
th_target|Gewünschte Wassertemperatur über der Last.
th_gain|Heizleistung je Grad Abweichung.
th_max|Größte Heizleistung.
th_fail|Heizleistung bei defektem Wasserfühler. Hoch = Thermostat öffnet, Motor bleibt kühl.
shift_out|Ausgang der Schaltlampe.
shift_rpm|Ab dieser Drehzahl leuchtet die Schaltlampe.
tacho_out|Ausgang für einen Drehzahlmesser mit Impulseingang.
tacho_ppr|Impulse je Kurbelumdrehung. Sechszylinder üblich: 3.
aux|Drei Ausgänge, die nach Drehzahl, Gas und Temperatur schalten. Der erste ist für das Schaltsaugrohr (bei BMW „DISA“) mit den Schaltdrehzahlen der Serie vorbelegt, der Ausgang selbst ist noch aus.
sw_aux|Schalter, der die freien Ausgänge erzwingt.
gpo|Frei programmierbare Ausgänge mit zwei Bedingungen, Verzögerung und Kennlinie. Können auch Zündung und Menge verändern.
etc_on|Elektronische Drosselklappe. Der M54 hat keinen Gaszug und braucht sie zum Fahren. Bleibt auf „Gaszug“ (aus), bis Endwerte, Motorrichtung und Bremssignal der Endstufe am Gerät geprüft sind.
etc_pedal|Wie weit die Klappe bei welcher Pedalstellung öffnet. Bei 0 % Pedal muss 0 stehen.
ch_tps2|Eingang des zweiten Klappenpotis.
tps2_adc0|Rohwert von Klappenpoti 2 bei geschlossener Klappe.
tps2_adc100|Rohwert von Klappenpoti 2 bei ganz offener Klappe. Kleiner als der Wert bei geschlossener Klappe ist richtig, das Signal läuft gegenläufig.
ch_pps1|Eingang von Pedalgeber 1.
ch_pps2|Eingang von Pedalgeber 2.
pps1_adc0|Rohwert von Pedalgeber 1 bei losgelassenem Pedal.
pps1_adc100|Rohwert von Pedalgeber 1 bei Vollgas.
pps2_adc0|Rohwert von Pedalgeber 2 bei losgelassenem Pedal.
pps2_adc100|Rohwert von Pedalgeber 2 bei Vollgas.
etc_idle_pct|So weit öffnet die Klappe für den Leerlauf. 0 = die Leerlaufluft kommt vom Leerlaufsteller.
etc_max_tps|Weiter öffnet die Klappe nie.
etc_limp_rpm|Drehzahlgrenze, wenn das E-Gas einen Fehler hat.
etc_p|Klappenregler: Kraft nach der Abweichung.
etc_i|Klappenregler: Nachregeln bleibender Abweichungen.
etc_d|Klappenregler: Dämpfung schneller Bewegungen.
etc_max_duty|Größte Ansteuerung des Klappenmotors.
etc_hold_duty|Dauerhaft erlaubte Ansteuerung, schützt Motor und Endstufe.
etc_dir_inv|Drehrichtung des Klappenmotors. Vor dem Einschalten am ausgebauten oder stehenden Motor prüfen.
etc_brake_inv|Polung des Bremslichtschalters. Bei getretener Bremse und Gas nimmt das E-Gas die Klappe zurück. Vor dem Einschalten am Messwert prüfen.
rm_on|Gibt beim Runterschalten bei getretener Kupplung Gas, bis die Drehzahl zum kleineren Gang passt. Arbeitet nur mit E-Gas und Schaltgetriebe. Zuerst „nur mitlesen“ wählen und prüfen, ob Gang und Zieldrehzahl stimmen. „Nur mitlesen“ geht auch, solange E-Gas aus ist oder das Tempo über CAN kommt. Die Drosselklappe öffnet höchstens 40 %.
rm_trig|Bremse: Kupplung und Bremse getreten, Gaspedal los. Antippen: bei getretener Kupplung kurz Gas geben. Von 2 nach 1 geht nur das Antippen.
rm_gaenge|Bei welchen Schaltungen der Gasstoß erlaubt ist. Das Ziel gilt immer für den nächstkleineren Gang, auch wenn du einen Gang überspringst.
rm_nm|Moment zusätzlich zur Reibung, solange die Drehzahl noch deutlich unter dem Ziel liegt. Klein anfangen. Mehr hilft, wenn du schnell kuppelst.
rm_halt|Moment zusätzlich zur Reibung, wenn das Ziel fast erreicht ist.
rm_reserve|So viel mehr Moment lässt die Überwachung während des Gasstoßes zu.
rm_nmax|Höher wird die Drehzahl nie angehoben. Das Ziel bleibt außerdem immer 300 1/min unter der Drehzahlgrenze.
rm_nmin|Darunter löst Rev-Match nicht aus.
rm_vmin|Darunter löst Rev-Match nicht aus, ein laufender Gasstoß endet.
rm_vmax|Darüber löst Rev-Match nicht aus.
rm_clt|Bei kälterem Motor bleibt Rev-Match gesperrt.
rm_zu|Bis zu dieser Pedalstellung gilt der Fuß als vom Gas.
rm_tipp|Ab hier zählt das Antippen. Während des Gasstoßes bricht mehr Pedal ihn ab.
rm_t_tipp|Dauert das Antippen länger, zählt es als normales Gasgeben.
rm_t_kuppl|Nur so lange nach dem Treten der Kupplung kann ausgelöst werden.
rm_t_bremse|So lange nach dem Kuppeln wartet das Auslösen durch die Bremse.
rm_t_max|Spätestens dann endet der Gasstoß.
rm_t_vor|Drehzahl und Ziel werden so weit vorausgerechnet, damit die Drehzahl nicht überschwingt.
rm_t_nach|So lange bleibt die Freigabe an die Überwachung nach dem Gasstoß bestehen, ohne Zuschlag.
rm_t_pruef|Ist die Drehzahl bis dahin nicht gestiegen, trennt die Kupplung nicht oder ihr Schalter hängt. Dann bricht der Gasstoß ab. Bricht er bei gesunder Kupplung ab, etwa von 3 nach 2, 0,5 s einstellen.
rm_n_pruef|Um so viel muss die Drehzahl bis zur Kupplungsprüfung gestiegen sein.
rm_band|So weit unter dem Ziel wechselt der Zuschlag vom Hochdrehen zum Halten.
rm_ueber|So weit über dem Ziel wird kein Zuschlag mehr gegeben.
dk_lern|Prüft beim Einschalten der Zündung Nullpunkt und Rückstellfeder der Klappe.
lam_on|Breitbandsonden vor dem Katalysator auswerten.
lam_ctl|Gemisch nach den Sonden nachregeln. Erst einschalten, wenn die Sonden plausible Werte zeigen.
lam_src|Woher das Lambdasignal kommt. CJ120: die Breitbandsonde Bosch LSU 4.2 des M54 am Baustein der MS45.1. CJ125: dieselbe Sonde am nachgerüsteten Baustein, zum Beispiel in einer MS45.0. Die Auswahl muss zum bestückten Baustein passen, sonst bleibt die Sonde aus. Eine LSU 4.9 passt an beide nicht. Regler: ein eigenes Gerät mit Breitbandsonde, das 0 bis 5 V ausgibt.
lam_v0|Lambda, das der externe Regler bei 0 V meint.
lam_v5|Lambda, das der externe Regler bei 5 V meint.
lam_limit_pct|Um so viel darf der Regler die Menge höchstens ändern.
lam_ki|Geschwindigkeit der Lambdaregelung.
lam_min_clt|Geregelt wird erst ab dieser Wassertemperatur.
lam_pre_s|Nach dem Start wird die Sonde so lange nur mit 2 V geheizt. Das schützt die Keramik vor Kondenswasser.
ch_lam|Eingänge der Sondensignale.
ch_ri|Eingänge für den Innenwiderstand der Sonden.
lam_heat_out|Ausgänge der Sondenheizungen.
lam_bank2|Welche Zylinder zu Bank 2 gehören, ein Bit je Zylinder.
lam_ri_ofs|Nullpunkt der Widerstandsmessung.
lam_ri_target|Innenwiderstand, auf den die Heizung regelt. Bestimmt die Sondentemperatur.
lam_ri_ready|Unter diesem Innenwiderstand gilt die Sonde als betriebsbereit.
la_on|Lernt dauerhafte Gemischabweichungen je Bank und gleicht sie aus. Braucht die Lambdaregelung.
la_max|Größte gelernte Korrektur.
la_last|Darunter wird die Abweichung als Leerlaufanteil gelernt, darüber als Teillastanteil.
la_clt|Gelernt wird erst ab dieser Wassertemperatur.
nk_on|Sprungsonden hinter dem Katalysator auswerten.
nk_ctl|Verschiebt den Sollwert der Vorkatregelung leicht nach der Nachkatsonde.
ch_nk|Eingänge der Nachkatsonden.
nk_heat_out|Heizungsausgänge der Nachkatsonden.
nk_pre_s|Vorheizzeit der Nachkatsonden.
nk_limit|Größte Verschiebung des Vorkat-Sollwerts.
nk_heat_mv|Mittlere Heizspannung der Nachkatsonden.
nk_target_mv|Sollspannung der Nachkatsonde.
knk_on|Erkennt Klopfen und nimmt am betroffenen Zylinder Zündung zurück. Im Auslieferungsstand aus, weil sie am Motor geprüft werden muss.
knk_gain|Verstärkung des Klopfsignals über der Drehzahl, Code des Klopfbausteins.
knk_int|Integrationszeit über der Drehzahl, Code des Klopfbausteins.
knk_thr|Ab diesem Vielfachen des Grundpegels gilt es als Klopfen. Kleiner = empfindlicher.
knk_kf|Kennlinie: eine Schwelle je Drehzahl. Kennfeld: Schwelle über Drehzahl und Last, wie in der Serie.
knk_thr_kf|Ab diesem Vielfachen des Grundpegels gilt es als Klopfen. Kleiner = empfindlicher. Unter 110 % lehnt das Steuergerät ab. Spitzenwerte je Zylinder zeigt Gerät, Klopfwerte.
knk_zyl|Verschiebt die Schwelle eines Zylinders. Negativ = empfindlicher, für Zylinder, die der Sensor schlecht hört. Ohne Nockengeber gilt der größere Wert der beiden Zylinder im selben Fenster.
knk_gp|Wie Serie: Der Grundpegel steht bei den ersten zwei Klopfern in Folge still, ab dem dritten folgt er voll. Wird der Motor schlagartig lauter, fängt sich die Erkennung so nach wenigen Fenstern. Klopft ein Zylinder in jedem Arbeitsspiel, meldet sie nur die ersten Klopfer. Einfach: Verfahren der Version 27 mit den beiden Auslösern „Schneller Lastwechsel“ und „Schneller Gaswechsel“.
knk_gp_n|So schnell folgt der Grundpegel dem Geräusch. Größer = schneller. Nur beim Verfahren „wie Serie“.
knk_gp_dyn|Dasselbe während eines schnellen Wechsels.
knk_nachf|Nur beim einfachen Verfahren. So schnell folgt der Grundpegel einem Fenster, das als Klopfen gilt. 0 = gar nicht: wird der Motor schlagartig lauter, meldet die Erkennung dann dauernd Klopfen. 2 ist ein vorsichtiger Wert.
knk_step|Um so viel wird die Zündung je erkanntem Klopfen zurückgenommen.
knk_max|Weiter wird die Zündung nicht zurückgenommen.
knk_recover|Nach so vielen ruhigen Fenstern kommt die Zündung um 0,1° zurück.
knk_fail|Rücknahme an allen Zylindern, wenn die Klopfsensorik ausfällt.
knk_min_rpm|Klopfregelung erst ab dieser Drehzahl.
knk_min_clt|Klopfregelung erst ab dieser Wassertemperatur.
knk_min_load|Klopfregelung erst ab dieser Last.
knk_min_level|Kleinster Pegel, den ein funktionierender Sensor liefern muss.
knk_start|Beginn des Messfensters nach OT.
knk_len|Länge des Messfensters.
knk_win|Feste Werte: ein Messfenster für alle Drehzahlen. Über der Drehzahl: Beginn und Länge aus den beiden Kennlinien.
knk_win_a|Beginn des Messfensters nach OT.
knk_win_l|Länge des Messfensters, 10° bis 70°. Das Ende wird auf 90° nach OT begrenzt.
knk_dyn_last|Weicht die Last so weit von ihrem Mittel ab, gilt das als schneller Wechsel. 0 = aus.
knk_dyn_tps|Dasselbe für die Drosselklappe. 0 = aus.
knk_dyn_ms10|So lange nach dem schnellen Wechsel gilt der Zuschlag. Der Grundpegel folgt in dieser Zeit viermal so schnell.
knk_dyn_n|Nur beim Verfahren „wie Serie“. Ändert sich die Drehzahl schneller, gilt das als schneller Wechsel, solange es andauert. 0 = aus.
knk_dyn_l|Nur beim Verfahren „wie Serie“. Steigt die Last von einer Zündung zur nächsten um so viel, beginnt ein schneller Wechsel. 0 = aus. Beim M54B25 ist dieser Auslöser in der Serie abgeschaltet.
knk_dyn_z|So viele Zündungen lang gilt der schnelle Wechsel nach dem Lastanstieg.
gst_on|Nimmt die Zündung kurz zurück, sobald das Gas schnell geöffnet wird, also bevor der Klopfsensor etwas hören kann. Wirkt nur bei eingeschalteter Klopfregelung. Die Rücknahme ist Kennfeld × Anteil Ansaugluft × Anteil Geschwindigkeit.
gst_zw|Rücknahme vor den beiden Anteilen. Der größte Wert während der Verzögerung gilt.
gst_gas|Öffnet die Drosselklappe schneller, löst das die Rücknahme aus. 0 = aus.
gst_druck|Steigt der Druck im Saugrohr schneller, löst das die Rücknahme aus. 0 = aus. Mit Saugrohrmodell zählt der gerechnete Druck.
gst_iat98|Anteil bei Oktanfaktor 100 %. Heiße Ansaugluft klopft eher, deshalb steigt er mit der Temperatur.
gst_iat91|Anteil bei Oktanfaktor 0 %. Dazwischen wird gemittelt.
gst_v|Anteil über der Geschwindigkeit. Ohne Geschwindigkeitssignal gilt der erste Wert.
gst_dly|So viele Zündungen nach dem Auslösen beginnt die Rücknahme.
gst_act|So viele Zündungen lang gilt die volle Rücknahme.
gst_inc|Um so viel kommt die Zündung danach je Zündung zurück.
gst_wait|So viele Zündungen lang löst ein weiterer Gasstoß nicht aus.
knk_dyn_thr|Kommt während des schnellen Wechsels zur Schwelle dazu. 255 = Klopfen in dieser Zeit gar nicht werten.
knk_sensor|Welcher der beiden Sensoren zu welchem Zylinder gehört.
ch_knk|Eingang des Klopfsignals.
knk_win_inv|Polung des Fenstersignals zum Klopfbaustein.
kal_on|Merkt sich dauernde Rücknahme je Betriebspunkt und nimmt sie vorab heraus. Fein lernt an 8 Drehzahlen × 6 Lasten und zusätzlich je Zylinder.
kal_max|Größte gelernte Rücknahme je Betriebspunkt.
kal_zyl|Größte gelernte Rücknahme eines einzelnen Zylinders, nur bei feiner Adaption.
ron_on|Mischt das Zündkennfeld (0 %, wenig Oktan) mit Zündkennfeld 2 (100 %, viel Oktan). Gelernt: Klopfen senkt den Faktor, ruhiger Lauf unter Last hebt ihn. Ist die Klopfregelung aus oder der Sensor defekt, gilt beim gelernten Faktor 0 %.
ron_start|Fester Faktor, oder Anfangswert, solange noch nichts gelernt ist. 100 % = 98 Oktan, wie in der Serie. Vorsicht bei „fest“: Der Wert gilt dann auch ohne Klopfregelung. Mit weniger als 98 Oktan im Tank vorher senken.
ron_last|Nur ab dieser Last zählt klopffreier Lauf als Beleg für besseren Kraftstoff.
ron_s|So viele klopffreie Sekunden unter Last heben den Faktor um 1 %.
ron_tank_l|Nach dem Tanken gilt der gelernte Faktor nicht mehr, er beginnt wieder beim Startwert. Verglichen wird nur im Stand, auch über Zündung aus hinweg. Bei laufendem Motor muss der Inhalt um das Dreifache steigen. Braucht den Tankinhalt über CAN („Tankinhalt: CAN-Wert“). 0 = aus.
ron_tank_ds|So lange muss die Tankanzeige ruhig stehen, bevor verglichen wird.
sw_ron|Betätigen vergisst den gelernten Oktanfaktor, zum Beispiel nach dem Tanken. Die Klopfadaption bleibt.
vvt_map_in|Gewünschte Verstellung der Einlassnockenwelle ab Ruhelage.
vvt_map_ex|Gewünschte Verstellung der Auslassnockenwelle ab Ruhelage.
vvt_out|Ausgänge der VANOS-Ventile. Solange hier „–“ steht, bleiben die Nockenwellen in Ruhelage und es gilt nur das Kennfeld „VE Ruhelage“.
vvt_ch|Eingänge der Nockenwellengeber für die Lageregelung, 10 oder 12. 0 = aus.
vvt_rising|Flanke der Nockengeber, die ausgewertet wird.
vvt_learn|Misst die Ruhelage nach jedem Start neu ein.
vvt_dir|In welche Richtung sich die Flanke bei bestromtem Ventil bewegt.
vvt_freq_hz|Taktfrequenz der VANOS-Ventile.
vvt_ref|Winkel der Nockenflanke in Ruhelage.
vvt_range|Größter Verstellweg je Welle.
vvt_hold|Ansteuerung, bei der die Welle stehen bleibt, in Prozent bei 13,5 V.
vvt_kp|Reaktion auf Lageabweichung. Zu groß: die Welle schwingt.
vvt_ki|Nachregeln bleibender Abweichungen.
vvt_min|Kleinste Ansteuerung beim Regeln.
vvt_max|Größte Ansteuerung beim Regeln.
vvt_rpm_min|Verstellt wird erst ab dieser Drehzahl.
vvt_clt_min|Verstellt wird erst ab dieser Wassertemperatur.
vvt_mehr|Geberrad mit mehreren Zähnen: weitere Flanken ignorieren statt als Fehler werten.
boost_out|Ausgang des Ladedruck-Taktventils. „–“ = keine Regelung.
boost_target|Gewünschter Ladedruck (absolut) über der Drehzahl.
boost_base|Grundansteuerung des Taktventils über der Drehzahl.
boost_kp|Reaktion auf Druckabweichung.
boost_ki|Nachregeln bleibender Druckabweichung.
boost_tps_min|Geregelt wird erst ab dieser Klappenöffnung.
boost_duty_max|Größte Ansteuerung des Taktventils.
boost_freq_hz|Taktfrequenz des Taktventils.
boost_cut_kpa|Ab diesem Druck (absolut) wird der Kraftstoff abgeschaltet. Pflicht, sobald die Ladedruckregelung einen Ausgang hat.
sw_lc|Schalter, der Launch Control freigibt.
sw_fs|Schalter für Schalten unter Vollgas, meist der Kupplungsschalter.
sw_pit|Schalter für den Pit Limiter.
sw_map|Schalter, der auf Zündkennfeld 2, zweite Drehzahlgrenze und zweiten Ladedruck umschaltet.
sw_tc|Schalter, der die Traktionskontrolle abschaltet.
sw_als|Schalter, der Anti-Lag freigibt.
lc_rpm|Drehzahl, die beim Start gehalten wird.
lc_window|Bereich darunter, in dem schon einzelne Funken oder Einspritzungen ausfallen.
lc_arm_rpm|Der Schalter muss unter dieser Drehzahl betätigt werden.
lc_tps_min|Aktiv ab dieser Klappenöffnung.
lc_vss_max|Aktiv nur bis zu dieser Geschwindigkeit.
lc_enrich|Mehrmenge während Launch Control.
lc_max_ms|Danach schaltet Launch Control ab.
lc_adv|Größter Zündwinkel während Launch Control. Spätere Zündung baut Ladedruck auf, heizt aber den Auslass.
lc_cut|Was bei Launch Control abgeschaltet wird.
fs_cut|Was beim Schalten unter Vollgas abgeschaltet wird.
fs_tps_min|Aktiv ab dieser Klappenöffnung.
fs_rpm_min|Aktiv ab dieser Drehzahl.
fs_drop|Die Drehzahl wird so weit unter der Schaltdrehzahl begrenzt.
fs_window|Bereich darunter mit weichem Eingriff.
fs_max_ms|Danach endet der Eingriff.
fs_adv|Zündwinkel während des Schaltens.
pit_rpm|Drehzahlgrenze des Pit Limiters.
pit_vss|Geschwindigkeitsgrenze des Pit Limiters. 0 = nur Drehzahl.
pit_window|Bereich darunter mit weichem Eingriff.
pit_cut|Was der Pit Limiter abschaltet.
map2_boost|Ladedruck bei Kennfeld 2 in Prozent des Überdrucks.
map2_rev|Drehzahlgrenze bei Kennfeld 2. 0 = normale Grenze.
gear_rpm|Motordrehzahl je km/h für jeden Gang. Damit erkennt das Steuergerät den Gang, auch für Rev-Match. Bei jedem Fahrzeug anders, am besten messen. 0 = Gang unbenutzt.
gear_rpm78|Motordrehzahl je km/h im 7. und 8. Gang. Nur für die Erkennung aus der Drehzahl, bei CAN-Gang nicht nötig. 0 = Gang unbenutzt.
gear_tol|Zulässige Abweichung bei der Gangerkennung.
tc_on|Begrenzt durchdrehende Räder. Braucht die Raddrehzahlen vom CAN.
tc_front|Welche Achse angetrieben ist.
tc_slip|Erst über diesem Schlupf wird eingegriffen.
tc_vss_min|Aktiv ab dieser Geschwindigkeit.
tc_ret|Zündrücknahme je Prozent Schlupf.
tc_ret_max|Größte Zündrücknahme.
tc_cut|Anteil ausgelassener Funken je Prozent Schlupf.
tc_cut_max|Größter Anteil ausgelassener Funken.
als_tps|Anti-Lag arbeitet nur bis zu dieser Klappenöffnung. Es belastet Turbolader und Auslass stark.
als_cut|Anteil ausgelassener Funken.
als_enrich|Mehrmenge während Anti-Lag.
als_air|Zusätzliche Luft über den Leerlaufsteller.
als_adv|Später Zündwinkel während Anti-Lag.
als_rpm_min|Aktiv ab dieser Drehzahl.
als_rpm_max|Aktiv bis zu dieser Drehzahl.
als_max_ms|Danach schaltet Anti-Lag ab.
als_pause_ms|Pflichtpause bis zum nächsten Mal.
als_clt_min|Aktiv ab dieser Wassertemperatur.
als_clt_max|Aktiv bis zu dieser Wassertemperatur.
als_egt_max|Aktiv bis zu dieser Abgastemperatur. 0 = auch ohne Abgastemperatur erlaubt.
ff_src|Woher der Ethanolgehalt kommt.
ff_fac|Kraftstoffmenge über dem Ethanolgehalt. E85 braucht etwa 40 bis 45 % mehr.
ff_adv|Zusätzliche Frühzündung bei reinem Ethanol, anteilig für Mischungen.
ff_crank|Mehrmenge beim Anlassen bei reinem Ethanol.
ff_wue|Mehrmenge im Warmlauf bei reinem Ethanol.
ff_boost|Ladedruck bei reinem Ethanol in Prozent.
ff_sub|Ethanolgehalt, der bei Sensorausfall angenommen wird.
ff_adc0|Rohwert des Analogsensors bei 0 % Ethanol.
ff_adc100|Rohwert des Analogsensors bei 100 % Ethanol.
lean_on|Schaltet bei zu magerem Gemisch unter Last in den Schutzbetrieb. Braucht Breitbandsonden.
lean_load|Überwacht wird ab dieser Last.
lean_delta|So viel magerer als der Sollwert ist erlaubt.
lean_ms10|So lange muss es zu mager sein, bis eingegriffen wird.
lean_rpm|Überwacht wird ab dieser Drehzahl.
oilp_src|Woher der Öldruck kommt.
oilp_min|Mindestöldruck über der Drehzahl.
oilp_act|Was bei zu wenig Öldruck passiert.
ch_oilp|Eingang des Öldruckgebers.
oilp_kpa0|Druck, den der Geber bei 0 V meldet.
oilp_kpa1023|Druck, den der Geber bei 5 V meldet.
oilt_src|Woher die Öltemperatur kommt.
ch_oilt|Eingang des Öltemperaturgebers.
oilt_max|Darüber gilt der Schutzbetrieb. 0 = aus.
prot_rpm|Drehzahlgrenze, solange der Schutzbetrieb aktiv ist.
warn_out|Ausgang der Warnlampe.
bt_on|Rechnet die Abgastemperatur und fettet an, bevor sie zu hoch wird.
bt_kf|Abgastemperatur im Dauerbetrieb über Drehzahl und Last. Vorschlagswerte.
bt_max|Ab dieser gerechneten Temperatur wird angefettet.
bt_tau_s|So träge folgt die gerechnete Temperatur.
bt_fett|Anfettung je 10 Grad Überschreitung.
mon_on|Vergleicht das gerechnete mit dem erlaubten Moment. Läuft im selben Prozessor und ersetzt das Sicherheitskonzept der Serie nicht.
mon_tol|Zulässige Überschreitung.
mon_ds|So lange darf die Überschreitung dauern.
tq_on|Schätzt das Motormoment, für Getriebe, Momentenanforderung und Anzeige.
tq_req|Wie ein Getriebe weniger Moment anfordert.
tq_cut|Was passiert, wenn spätere Zündung nicht reicht. Einspritzung ausblenden geht nur sequentiell, sonst fallen Funken aus.
tq_max_nm|Moment, das 100 % entspricht.
tq_ret_max|Größte Zündrücknahme bei einer Anforderung.
tq_adv_on|Begrenzt die Zündrücknahme zusätzlich je Drehzahl und Last.
tq_adv_kf|Später als dieser Winkel wird beim Momenteneingriff nicht gezündet.
tq_max_ms|Längste Dauer einer Anforderung.
tq_rpm_min|Anforderungen gelten erst ab dieser Drehzahl.
mf_on|Das Pedal fordert ein Moment statt einer Klappenstellung. Braucht E-Gas und Momentenschätzung.
mf_kp|Sofortige Reaktion auf Momentenabweichung.
mf_ki|Nachregeln bleibender Momentenabweichung.
mf_max|Größtes anforderbares Moment.
tq_up_on|Gibt beim Zurückschalten kurz Gas, wenn das Getriebe es anfordert. Braucht E-Gas. BMW-Getriebe fordern ein Moment an, das VW DSG eine Zieldrehzahl. Die Getriebevorlage stellt das richtig ein.
tq_up_nm|Mehr Moment gibt das Zwischengas nie. 0 heißt keine Grenze, beim VW DSG dann 50 Nm. Die Getriebevorlage setzt 50 Nm, das ist bei BMW der Seriengrenzwert bis 2000 1/min.
tq_up_pedal|Nur bis zu dieser Pedalstellung.
tq_up_max_ms|Längste Dauer.
tq_up_pause_ms|Pause bis zum nächsten Zwischengas.
tq_up_rpm_min|Aktiv ab dieser Drehzahl.
tq_up_rpm_max|Aktiv bis zu dieser Drehzahl.
can_on|Schaltet die beiden CAN-Busse ein.
can_rate|Geschwindigkeit der Busse. BMW-Antriebs-CAN: 500.
canf|Botschaften, die gesendet oder empfangen werden: Kennung, Bus, Abstand. Zu jeder Botschaft gehören Einträge unter „Signale“.
cans|Welcher Wert an welcher Stelle einer Botschaft steht. frame = Zeile unter „Botschaften“, chan = Größe. Empfangene Werte ohne eigene Größe auf aux1 bis aux3 legen.
tev_out|Ausgang des Tankentlüftungsventils.
tev_kf|Öffnung des Ventils über Drehzahl und Last.
tev_hz|Taktfrequenz des Ventils.
tev_max|Größte Öffnung des Ventils.
tev_auf_s|So lange wird gespült, danach pausiert die Spülung für die Gemischadaption.
tev_zu_s|Dauer der Pause.
tev_iat|Gespült wird erst ab dieser Ansauglufttemperatur. −40 = keine Grenze.
lt_on|Prüft einmal je Fahrt, ob die Stecker der beiden Vorkatsonden vertauscht sind: eine Bank wird kurz etwas fetter, die andere um denselben Betrag magerer gestellt. Antworten die Sonden über Kreuz, wird Fehler P0040 gesetzt. Greift im Betrieb kurz ins Gemisch ein, deshalb ab Werk aus. Braucht beide Breitbandsonden.
lt_amp|Um so viel wird eine Bank fetter und die andere magerer. Größer = eindeutiger, aber eher spürbar.
lt_ds|Dauer einer Halbperiode. Der Test läuft über drei Perioden, also sechs mal diese Zeit.
lam_curve|Rechnet das Signal der Breitbandsonde LSU 4.2 (Baustein CJ120 oder CJ125) in Lambda um. Vorgabe aus den Bosch-Datenblättern gerechnet, mit einer unabhängigen Anzeige vergleichen.
knk_freq|Frequenz, auf die der Klopffilter hört, als Code des Klopfbausteins. 42 entspricht 7,27 kHz.
boost_gear|Ladedruck je Gang in Prozent des Überdrucks. Die erste Spalte gilt, solange der Gang unbekannt ist.
boost_gear78|Ladedruck im 7. und 8. Gang in Prozent des Überdrucks.
tq_eff|Wie viel Moment übrig bleibt, wenn später als optimal gezündet wird.
tq_map|Moment bei Grundzündwinkel in Prozent des Bezugsmoments. Nur bei Momentenschätzung „Kennfeld“.
tq_up_lim|Zusätzliche Grenze für das Zwischengas je Drehzahl. 250 Nm heißt ohne Wirkung. Die 8HP-Vorlage trägt die Serienwerte von BMW ein.
tq_up_tps|Wie weit die Klappe für das angeforderte Moment öffnet.
tq_eta|Anteil der Kraftstoffenergie, der bei optimaler Zündung am Kolben ankommt. Nur für die Momentenschätzung.
tq_mbt|Zündwinkel mit dem größten Moment. Nur für die Momentenschätzung, der Motor zündet nach dem Zündkennfeld.
tq_loss|Reibung und Ladungswechsel bei warmem Motor.
tq_loss_t|Zusätzliche Reibung bei kaltem Öl.
tq_lam|Moment über dem Gemisch, 100 % bei Lambda 1.
sl_zeit|So lange läuft die Sekundärluft, abhängig von der Wassertemperatur beim Start.
mf_pedal|Welches Moment die Pedalstellung bei welcher Drehzahl fordert.
mf_dk|Wie weit die Klappe für ein gewünschtes Moment öffnen muss. Ausgangswert, der Regler gleicht den Rest aus.
ecu_ntc|Rechnet das Fühlersignal in die Steuergerätetemperatur um.
baro_kl|Rechnet das Signal des Umgebungsdrucksensors in kPa um.
tev_clt|Gespült wird erst ab dieser Wassertemperatur.
sl_pumpe|Ausgang des Relais der Sekundärluftpumpe.
sl_ventil|Ausgang des Sekundärluftventils.
sl_last|Nur bis zu dieser Last.
sl_fett|Mehrmenge, solange Sekundärluft eingeblasen wird.
sl_clt_min|Nur ab dieser Wassertemperatur beim Start.
sl_clt_max|Nur bis zu dieser Wassertemperatur beim Start.
sl_rpm|Nur bis zu dieser Drehzahl.
kh_s|So lange wird der Katalysator nach dem Kaltstart mit später Zündung geheizt. 0 = aus.
kh_zw|Um so viel später wird dabei gezündet.
kh_last|Nur bis zu dieser Last.
kh_n10|Höherer Leerlauf während des Katheizens.
kh_clt_min|Nur ab dieser Wassertemperatur beim Start.
kh_clt_max|Nur bis zu dieser Wassertemperatur beim Start.
ac_out|Ausgang der Magnetkupplung des Klimakompressors.
ac_gas|Ab dieser Gasstellung wird der Kompressor abgeschaltet.
ac_n10|Höherer Leerlauf bei laufendem Kompressor.
ac_luft|Zusätzliche Luft bei laufendem Kompressor.
ac_luefter|Mindestleistung des Lüfters bei laufendem Kompressor.
ac_clt|Über dieser Wassertemperatur wird der Kompressor abgeschaltet.
ac_rpm_min|Kompressor erst ab dieser Drehzahl.
ac_rpm_max|Kompressor nur bis zu dieser Drehzahl.
eb_out|Ausgang des Lüfters im Steuergerätekasten.
eb_ein|Lüfter ein ab dieser Steuergerätetemperatur.
kk_out|Ausgang der Kühlerluftklappe.
kk_inv|Polung der Kühlerluftklappe.
kk_clt|Ab dieser Wassertemperatur öffnet die Klappe.
nl_s|So lange darf der Lüfter nach Zündung aus weiterlaufen.
nl_clt|Nachlauf nur über dieser Wassertemperatur.
st_on|Das Steuergerät schaltet den Anlasser: solange betätigt oder selbsttätig, bis der Motor läuft.
st_kuppl|Anlasser nur mit getretener Kupplung.
st_max_s|Längste Betätigung des Anlassers.
st_pause_s|Pause bis zum nächsten Versuch.
st_rpm|Ab dieser Drehzahl gilt der Motor als gestartet.
wfs_on|Eigene Wegfahrsperre über einen Freigabeschalter. Die EWS der Serie ist nicht nachgebaut.
sw_neu|Schalter für Klima, Start, Wegfahrsperre und Tempomat, in der Reihenfolge der Zeilen: Klimawunsch, Startwunsch, Freigabe Wegfahrsperre, Tempomat setzen/+, −, Wiederaufnahme, Hauptschalter.
gra_on|Tempomat. Braucht E-Gas und ein Geschwindigkeitssignal.
gra_vmin|Tempomat erst ab dieser Geschwindigkeit.
gra_vmax|Tempomat nur bis zu dieser Geschwindigkeit.
gra_kp|Reaktion auf Geschwindigkeitsabweichung.
gra_ki|Nachregeln bleibender Abweichung.
gra_max|Weiter öffnet der Tempomat die Klappe nicht.
led_kalt|Wie viele Warmlauf-LEDs im M3-Kombi bei welcher Öltemperatur leuchten.
led_n|Wie viele LEDs im M3-Kombi bei welcher Drehzahl leuchten.
bsd_on|Steuert die Lichtmaschine über die BSD-Leitung.
bsd_ug|Sollspannung der Lichtmaschine über der Ansauglufttemperatur.
bsd_lr|Wie weich die Lichtmaschine Last aufnimmt.
mfl_on|Tempomattasten am Lenkrad auswerten.
ol_on|Ölstandsgeber auswerten, je nach Polung.
aus_on|Erkennt Zündaussetzer an der Laufunruhe der Kurbelwelle. Ohne Nockensignal lässt sich der Zylinder nicht eindeutig zuordnen.
aus_rate|Ab diesem Anteil an Aussetzern wird ein Fehler gesetzt.
aus_cut|Schaltet einen dauernd aussetzenden Zylinder bis Zündung aus ab, das schützt den Katalysator.
aus_thr|Laufunruhe, ab der eine Zündung als Aussetzer zählt.
aus_tank_ch|CAN-Wert mit dem Tankinhalt. Er dient zwei Funktionen: dem Zurücksetzen des Oktanfaktors nach dem Tanken und der Aussetzererkennung, die bei fast leerem Tank pausiert. In den mitgelieferten Motorkonfigurationen ist das E46-Kombi vorbereitet (Botschaft 0x613, Byte 2, Liter auf aux1), es fehlt nur „CAN-Bus ein“.
aus_tank_min|Ein fast leerer Tank lässt den Motor aussetzen, das ist kein Defekt. Unter diesem Tankinhalt pausiert die Aussetzererkennung, 0 = nie. Einheit wie der CAN-Wert, z. B. Liter.
swe_on|Schläge von schlechter Straße sehen für die Aussetzererkennung wie Aussetzer aus. Diese Funktion erkennt sie am Muster und sperrt die Aussetzererkennung für mindestens 500 Zündungen. Wirkt nur zusammen mit der Aussetzererkennung.
swe_n|So viele auffällig schnelle Zündungen je 100 gelten als Schlechtweg. Kleiner = sperrt früher.
kat_on|Prüft den Katalysator über die Nachkatsonden.
kat_stim|Gemischwechsel, der für die Prüfung aufgeprägt wird.
kat_mv|Schwankt die Nachkatsonde stärker, gilt der Katalysator als verbraucht.
diag|Welche Plausibilitätsprüfungen laufen, ein Bit je Prüfung.
wd_s10|Nach dieser Fahrzeit muss der Motor warm sein, sonst gilt das Thermostat als defekt.
wd_clt|Temperatur, die bis dahin erreicht sein muss.
mil_out|Ausgang der Motorkontrollleuchte.
obd_on|Antwortet auf übliche OBD-Lesegeräte über die K-Line, auch mit der Fahrgestellnummer.
mil_maske|Welche Fehler die Motorkontrollleuchte einschalten, ein Bit je Fehlernummer.
vin|Deine 17-stellige Fahrgestellnummer für OBD-Lesegeräte (Dienst 09). Leer = das Steuergerät antwortet nicht auf diese Abfrage. Wirkt nur mit eingeschalteten OBD-Diensten. Steht danach in jeder gespeicherten Datei, vor dem Weitergeben löschen.
ar_p|Dämpft Ruckeln im Antrieb über die Zündung.
ar_max|Größter Eingriff des Antiruckelns.
ls_ret|Spätere Zündung beim Gasgeben, damit der Antrieb weich anlegt.
ls_ms10|So lange wirkt die Lastschlagdämpfung.
"""
ERKL = dict(z.split('|', 1) for z in TEXT.strip().split('\n'))


def umlaute(s):
    """Kommentare aus engine.h sind ohne Umlaute geschrieben."""
    s = re.sub(r'(?i)gr(oe)ss', lambda m: m.group(0)[:2] + 'öß', s)
    s = s.replace('ausserhalb', 'außerhalb').replace('schliess', 'schließ')
    s = re.sub(r'(?<![AEae])ae(?!ro)', 'ä', s); s = re.sub(r'oe(?!ff)', 'ö', s)
    s = re.sub(r'(?<![aeqAEQ])ue(?!ll\b)', 'ü', s)
    return s.replace('Ae', 'Ä').replace('Oe', 'Ö').replace('Ue', 'Ü').replace('Grad C', '°C')


def text(name, kommentar):
    return ERKL.get(name) or umlaute(kommentar)
