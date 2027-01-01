"""Simulierter 4-Zylinder mit 36-1-Rad; prueft engine.c. Aufruf: python3 sim.py"""
import ctypes as C, math, random
import hfm_kennlinien
import os, nativelib; L=nativelib.load('libengine')
NT,NC,TPMS=12,8,2500
u8,u16,i16,u32=C.c_uint8,C.c_uint16,C.c_int16,C.c_uint32
class Curve(C.Structure): _fields_=[('x',i16*NC),('y',i16*NC)]
class K4(C.Structure): _fields_=[('x',i16*4),('y',i16*4)]
class Kf(C.Structure): _fields_=[('rpm',u16*8),('load',u8*8),('v',(u8*8)*8)]
class Ntc(C.Structure): _fields_=[('x',i16*16),('y',i16*16)]
class Map(C.Structure): _fields_=[('rpm',u16*NT),('load',u16*NT),('v',(u8*NT)*NT)]
ZN,ZL=20,16
class ZMap(C.Structure): _fields_=[('rpm',u16*ZN),('load',u16*ZL),('v',(C.c_int8*ZN)*ZL)]   # v in 0,5 Grad
class CanF(C.Structure): _fields_=[('id',u16),('id_ext',u16),('bus',u8),('dir',u8),('dlc',u8),('flags',u8),('ms',u16)]
class CanS(C.Structure): _fields_=[('frame',u8),('pos',u8),('fmt',u8),('chan',u8),('mul',i16),('div',i16),('ofs',i16)]
SW_OFF,SW_CLUTCH,SW_BRAKE,SW_BRAKE_TEST,SW_AN1,SW_AN2,SW_CAN,SW_ON,SW_MFL,SW_PIN=range(10)
class Aux(C.Structure): _fields_=[('out',C.c_uint8),('inv',C.c_uint8),('mode',C.c_uint8),('sw',C.c_uint8),('rpm_on',C.c_uint16),('rpm_off',C.c_uint16),('hyst',C.c_uint16),('tps_min',C.c_uint8),('clt_min',C.c_int8)]
class Sw(C.Structure): _fields_=[('src',u8),('inv',u8),('arg',u8),('frei',u8)]
class Gpo(C.Structure): _fields_=[('out',C.c_uint8),('flags',C.c_uint8),('var1',C.c_uint8),('var2',C.c_uint8),('dvar',C.c_uint8),('duty',C.c_uint8),
 ('val1',C.c_int16),('hys1',C.c_int16),('val2',C.c_int16),('hys2',C.c_int16),('freq',C.c_uint16),('on_ds',C.c_uint8),('off_ds',C.c_uint8),('max_ds',C.c_uint8),('res',C.c_uint8),
 ('adv',C.c_int16),('fuel',C.c_int16),('dx',C.c_int16*4),('dy',C.c_uint8*4)]
class Cfg(C.Structure): _fields_=[('tooth0_btdc',i16),('load_mode',u8),('fix_on',u8),('fix_adv',i16),('req_fuel_us',u16),('inj_angle',i16),
 ('rev_limit',u16),('rev_hyst',u16),('crank_rpm',u16),('crank_adv',i16),('dwell_min_us',u16),('dwell_max_us',u16),
 ('dfco_rpm',u16),('dfco_tps',u8),('tpsdot_thr',u8),('ae_us_per_pct',u16),('ase_ms',u16),
 ('dwell_vbat',Curve),('dead_vbat',Curve),('wue_kf',Kf),('ase_clt',Curve),('crank_kf',Kf),('adv_clt',Curve),
 ('ve',Map),('adv',ZMap),
 ('teeth',u8),('missing',u8),('crank_rising',u8),('inj_invert',u8),('ign_invert',u8),
 ('ch_clt',u8),('ch_iat',u8),('ch_tps',u8),('ch_map',u8),('ch_vbat',u8),('tps_adc0',u16),('tps_adc100',u16),
 ('map_kpa0',i16),('map_kpa1023',i16),('vbat_mv1023',u16),('clt_ntc',Ntc),('iat_ntc',Ntc),
 ('ncyl',u8),('cyl_tdc',u16*6),('ch_inj',u8*6),('ch_ign',u8*6),('ch_kl15',u8),('fp_out',u8),('fp_pwm',u8),('fp_freq_hz',u16),('fp_prime_ms',u16),('fp_duty',Curve),
 ('boost_out',u8),('boost_tps_min',u8),('boost_duty_max',u8),('boost_freq_hz',u16),('boost_cut_kpa',u16),('boost_kp',u8),('boost_ki',u8),
 ('boost_target',Curve),('boost_base',Curve),('idle_out',u8),('idle_out2',u8),('idle_mode',u8),('idle_freq_hz',u16),('idle_duty',Curve),('idle_target',Curve),('idle_kp',u8),('idle_ki',u8),('idle_tps',u8),('idle_min',u8),('idle_max',u8),('fan_out',u8),('fan_mode',u8),('fan_on_c',i16),('fan_off_c',i16),('fan_freq_hz',u16),('fan_duty',Curve),('fan_fail',u8),('shift_out',u8),('shift_rpm',u16),
 ('etc_on',u8),('etc_dir_inv',u8),('etc_brake_inv',u8),('etc_max_duty',u8),('etc_hold_duty',u8),('etc_idle_pct',u8),('etc_max_tps',u8),
 ('ch_tps2',u8),('ch_pps1',u8),('ch_pps2',u8),('tps2_adc0',u16),('tps2_adc100',u16),('pps1_adc0',u16),('pps1_adc100',u16),('pps2_adc0',u16),('pps2_adc100',u16),
 ('etc_limp_rpm',u16),('etc_pedal',Curve),('etc_p',Curve),('etc_i',Curve),('etc_d',Curve),
 ('lam_on',u8),('lam_ctl',u8),('ch_lam',u8*2),('ch_ri',u8*2),('lam_heat_out',u8*2),('lam_bank2',u8),('lam_ri_ofs',u16),('lam_ri_target',u16),('lam_ri_ready',u16),
 ('lam_pre_s',u8),('lam_limit_pct',u8),('lam_ki',u8),('lam_min_clt',i16),('lam_map',Kf),('lam_curve',Ntc),
 ('knk_on',u8),('knk_win_inv',u8),('ch_knk',u8),('knk_sensor',u8*6),('knk_freq',u8),('knk_gain',Curve),('knk_int',Curve),('knk_thr',Curve),
 ('knk_start',i16),('knk_len',i16),('knk_min_rpm',u16),('knk_min_clt',i16),('knk_min_load',u8),('knk_min_level',u8),
 ('knk_step',u8),('knk_max',u8),('knk_recover',u8),('knk_fail',u8),
 ('cam_on',u8),('cam_rising',u8),('cam_ch',u8),('cam_angle',u16),('cam_win',u16),('inj_seq_angle',u16),
 ('vvt_out',u8*2),('vvt_ch',u8*2),('vvt_rising',u8*2),('vvt_learn',u8),('vvt_dir',C.c_int8*2),('vvt_freq_hz',u16),
 ('vvt_ref',u16*2),('vvt_range',u16*2),('vvt_hold',Curve),('vvt_kp',u8),('vvt_ki',u8),('vvt_min',u8),('vvt_max',u8),
 ('vvt_rpm_min',u16),('vvt_clt_min',i16),('vvt_map_in',Map),('vvt_map_ex',Map),
 ('ch_hfm',u8),('hfm_ncyl',u8),('hfm_raw_min',u16),('hfm_raw_max',u16),('hfm_limp_rpm',u16),('air_ref_mg',u16),
 ('hfm_curve',u16*256),('hfm_corr',Map),('hfm_fb',Map),
 ('can_on',u8*2),('can_rate',u8*2),('canf',CanF*16),('cans',CanS*72),
 ('ch_sw',u8*2),('rev_cut',u8),('rev_window',u16),('sw_lc',Sw),('sw_pit',Sw),('sw_fs',Sw),
 ('lc_cut',u8),('lc_tps_min',u8),('lc_vss_max',u8),('lc_enrich',u8),('lc_rpm',u16),('lc_window',u16),('lc_arm_rpm',u16),('lc_max_ms',u16),('lc_adv',i16),
 ('fs_cut',u8),('fs_tps_min',u8),('fs_rpm_min',u16),('fs_drop',u16),('fs_window',u16),('fs_max_ms',u16),('fs_adv',i16),
 ('pit_cut',u8),('pit_vss',u8),('pit_rpm',u16),('pit_window',u16),
 ('sw_map',Sw),('sw_tc',Sw),('sw_als',Sw),('gear_rpm',u16*6),('gear_tol',u8),('boost_gear',u8*7),('map2_boost',u8),('map2_rev',u16),('adv2',ZMap),
 ('tc_on',u8),('tc_front',u8),('tc_slip',u8),('tc_vss_min',u8),('tc_ret',u8),('tc_ret_max',u8),('tc_cut',u8),('tc_cut_max',u8),
 ('ff_src',u8),('ff_sub',u8),('ff_adc0',u16),('ff_adc100',u16),('ff_boost',u8),('ff_fac',Curve),('ff_crank',Curve),('ff_wue',Curve),('ff_adv',Curve),
 ('als_tps',u8),('als_cut',u8),('als_enrich',u8),('als_air',u8),('als_rpm_min',u16),('als_rpm_max',u16),('als_max_ms',u16),('als_pause_ms',u16),
 ('als_adv',i16),('als_clt_min',i16),('als_clt_max',i16),('als_egt_max',u16),
 ('th_out',u8),('th_gain',u8),('th_max',u8),('th_fail',u8),('th_target',Curve),('aux',Aux*3),('sw_aux',Sw),
 ('wf_on',u8),('wf_x',Curve),('wf_tau',Curve),
 ('iat_adv',Curve),('lean_on',u8),('lean_load',u8),('lean_delta',u8),('lean_ms10',u8),('lean_rpm',u16),('oilp_src',u8),('oilt_src',u8),('ch_oilp',u8),('ch_oilt',u8),
 ('oilp_kpa0',u16),('oilp_kpa1023',u16),('oilp_min',Curve),('oilp_act',u8),('baro_on',u8),('oilt_max',i16),('prot_rpm',u16),('warn_out',u8),
 ('inj_flow',u16),('stoich',u16),('fuel_dens',u16),('disp_ccm',u16),('inj_ref_kpa',u16),('sys_kpa',u16),('sys_fix',u8),('lam_fuel',u8),
 ('tq_on',u8),('tq_req',u8),('tq_cut',u8),('tq_max_nm',u16),('tq_ret_max',u16),('tq_max_ms',u16),('tq_rpm_min',u16),('tq_eff',Curve),('tq_map',Map),
 ('nk_on',u8),('nk_ctl',u8),('ch_nk',u8*2),('nk_heat_out',u8*2),('nk_pre_s',u8),('nk_limit',u8),('nk_heat_mv',u16),('nk_target_mv',u16),
 ('tq_up_on',u8),('tq_up_pedal',u8),('tq_up_max_ms',u16),('tq_up_pause_ms',u16),('tq_up_rpm_min',u16),('tq_up_rpm_max',u16),('tq_up_tps',Curve),('tq_eta',Map),('tq_mbt',Map),('tq_loss',Map),('tq_loss_t',Curve),('tq_lam',Curve),('gpo',Gpo*6),('tacho_out',C.c_uint8),('tacho_ppr',C.c_uint8),
 ('sw_neu',Sw*7),('tev_out',u8),('tev_hz',u8),('tev_max',u8),('tev_auf_s',u8),('tev_zu_s',u8),('tev_clt',C.c_int8),('tev_kf',Kf),
 ('sl_pumpe',u8),('sl_ventil',u8),('sl_last',u8),('sl_fett',u8),('sl_clt_min',C.c_int8),('sl_clt_max',C.c_int8),('sl_rpm',u16),('sl_zeit',K4),
 ('kh_s',u8),('kh_zw',u8),('kh_last',u8),('kh_n10',u8),('kh_clt_min',C.c_int8),('kh_clt_max',C.c_int8),('ac_out',u8),('ac_gas',u8),
 ('ac_n10',u8),('ac_luft',u8),('ac_luefter',u8),('ac_clt',u8),('ac_rpm_min',u16),('ac_rpm_max',u16),('eb_out',u8),('eb_ein',u8),
 ('kk_out',u8),('kk_inv',u8),('kk_clt',u8),('nl_s',u8),('nl_clt',u8),('st_on',u8),('st_kuppl',u8),('st_max_s',u8),
 ('st_pause_s',u8),('wfs_on',u8),('st_rpm',u16),('ll_ub_v10',u8),('ll_ub_n10',u8),('ll_fahr_n10',u8),('ll_zw_p',u8),('ll_zw_max',u8),
 ('ll_res',u8),('ll_res_luft',u8),('ll_dash',u8),('ll_dash_ds',u8),('ll_lern',u8),('ll_step',u8*4),('ll_step_n',u8),('gra_on',u8),
 ('gra_vmin',u8),('gra_vmax',u8),('gra_kp',u8),('gra_ki',u8),('gra_max',u8),('vmax',u8),('rev_gang',u8*7),('rev_kalt',K4),
 ('mf_on',u8),('mf_kp',u8),('mf_ki',u8),('mf_max',u8),('mf_pedal',Kf),('mf_dk',Kf),('mon_on',u8),('mon_tol',u8),
 ('mon_ds',u8),('la_on',u8),('la_max',u8),('la_last',u8),('la_clt',C.c_int8),('kal_on',u8),('kal_max',u8),('dk_lern',u8),
 ('aus_on',u8),('aus_rate',u8),('aus_cut',u8),('aus_thr',K4),('kat_on',u8),('kat_stim',u8),('kat_mv',u16),('diag',u16),
 ('wd_s10',u8),('wd_clt',u8),('mil_out',u8),('obd_on',u8),('mil_maske',u32*2),('bt_on',u8),('bt_tau_s',u8),('bt_fett',u8),
 ('bt_max',u16),('bt_kf',Kf),('ar_p',u8),('ar_max',u8),('ls_ret',u8),('ls_ms10',u8),('schub_ms10',u8),('schub_fett',u8),
 ('schub_fett_ds',u8),('schub_clt',C.c_int8),('mz_n',u8),('mz_rpm',u16),('zyl_ti',C.c_int8*6),('zyl_zw',C.c_int8*6),('last2',u8),('last2_mix',K4),
 ('ve2',Map),('lam_src',u8),('lam_v0',u16),('lam_v5',u16),('fq_use',u8),('fq_ch',u8),('fq_ppkm',u16),('ch_kaus',u8),
 ('ch_ecu',u8),('vvt_mehr',u8),('ecu_ntc',K4),('led_kalt',K4),('led_n',K4),
 ('baro_kl',K4),('bsd_ug',K4),('ch_baro',u8),('bsd_on',u8),('bsd_lr',u8),('mfl_on',u8),('ol_on',u8),
 ('sm_on',u8),('sm_abgl',u8),('sm_vol',u16),('sm_isa',u16),('sm_area',Curve),('swe_on',u8),('swe_n',u8),('sm_ruhe',u8),('ve_ruhe',Map),('ll_cs_n10',u8),('ll_cs_s',u8),('ll_cs_vss',u8),('aus_tank_ch',u8),('aus_tank_min',u8),('vin',u8*17),('lt_on',u8),('lt_amp',u8),('lt_ds',u8),('tev_iat',C.c_int8),
 ('rm_nmax',u16),('rm_on',u8),('rm_trig',u8),('rm_gaenge',u8),('rm_zu',u8),('rm_tipp',u8),('rm_t_tipp',u8),('rm_t_kuppl',u8),('rm_t_max',u8),('rm_t_bremse',u8),('rm_t_pruef',u8),('rm_t_nach',u8),('rm_t_vor',u8),('rm_n_pruef',u8),('rm_vmin',u8),('rm_vmax',u8),('rm_nmin',u8),('rm_clt',C.c_int8),('rm_band',u8),('rm_ueber',u8),('rm_nm',u8),('rm_halt',u8),('rm_reserve',u8),('zyl_paar',u8),('tq_up_nm',u8),
 ('knk_kf',u8),('knk_win',u8),('knk_thr_kf',Kf),('knk_zyl',C.c_int8*6),('knk_win_a',Curve),('knk_win_l',Curve),('knk_dyn_last',u8),('knk_dyn_tps',u8),('knk_dyn_ms10',u8),('knk_dyn_thr',u8),('knk_nachf',u8),('kal_zyl',u8),('ron_on',u8),('ron_start',u8),('ron_last',u8),('ron_s',u8),
 ('knk_gp',u8),('knk_gp_n',u8),('knk_gp_dyn',u8),('gst_on',u8),('knk_dyn_n',Curve),('knk_dyn_l',K4),('knk_dyn_z',K4),('gst_gas',K4),('gst_druck',K4),('gst_zw',Kf),('gst_iat98',K4),('gst_iat91',K4),('gst_v',K4),('gst_dly',K4),('gst_act',K4),('gst_wait',K4),('gst_inc',K4),('sw_ron',Sw),('ron_tank_l',u8),('ron_tank_ds',u8),('gear_rpm78',u16*2),('boost_gear78',u8*2),('rev_gang78',u8*2),('tq_adv_on',u8),('tq_adv_kf',Kf),('tq_up_lim',Curve)]
class Sens(C.Structure): _fields_=[('map_kpa',u16),('vbat_mv',u16),('clt_c',i16),('iat_c',i16),('tps_pct',u8),('pedal_pct',u8),('etc_fault',u8),('hfm_fail',u8),('maf_mg',u16),('load_pct',u16),('sw',u16),('vss_ok',u8),('map_fail',u8),('vss',u16),
 ('gear_can',u8),('eth_ok',u8),('eth',u8),('whl_ok',u8),('egt_ok',u8),('egt',i16),('whl',u16*4),('tq_ok',u8),('tq_val',i16),('tq_up_ok',u8),('tq_up_val',i16),('tq_air_ok',u8),('tq_air_val',i16)]
class Chan(C.Structure): _fields_=[('state',u8),('t_on',u32),('t_off',u32),('target',u32)]
class Eng(C.Structure): _fields_=[('cfg',C.c_void_p),('sync',u8),('idx',u8),('limit',u8),('dfco',u8),('ocut',u8),('rej',u8),('wasgap',u8),('early',u8),('t_prev',u32),
 ('tang',u16),('present',u8),('missing',u8),('slow_per',u32),('edges',u16),
 ('t_last',u32),('per',u32),('angle',u32),('sync_losses',u32),('noise',u32),('run_ms',u32),('t_gap',u32),('rev_ticks',u32),('rpm',u16),('pw_us',u16),
 ('dwell_us',u16),('dead_us',u16),('duty',u8),('adv',i16),('tps_old',u8),('tps_ms',u8),('ae_us',u16),('ae_ms',u16),('fuel_pump',u8),
 ('ncyl',u8),('zyl',u8),('retard',i16*6),('trim',i16*6),('ign',Chan*6),('inj',Chan*6),
 ('rev',u8),('cam_ok',u8),('cam_age',u8),('seq',u8),('seq_ok',u8),('iseq',u8*6),('last_ang',u16),('cam_edge',u16),('cam_count',u16),('win_early',u16),('win_late',u16),('scut',u16),('fcut',u8),('fsum',u16),('lfsr',u16),('cuts',u16),('lim',u8),('hard',u8),('lc_on',u8),('fs_on',u8),('sw_old',u16),
 ('lc_ms',u16),('fs_ms',u16),('fs_lim',u16),
 ('gear',u8),('gear_new',u8),('gear_ms',u8),('eth',u8),('eth_seen',u8),('eth_ramp',u16),('eth_bonus',u8),('eth_tick',u8),('boost_pct',u8),
 ('map2',u8),('als_on',u8),('ron',u8),('gst',u8),('tc_slip',i16),('als_ms',u16),('als_wait',u16),
 ('wf_valid',u8),('wf_pct',i16),('wf_film',u32),('wf_ang',u32),('prot',u8),('prot_cut',u8),('baro',u8),('prot_rpm',u16),
 ('req_us',u16),('tq_nm',u16),('tq_ret',u16),('tq_ms',u16),('tq_pct',u8),('lam_ofs',C.c_int8*2),('tqi_nm',u16),('tql_nm',u16),('tqo_nm',C.c_int16),('oil_c',i16),('oil_ok',u8),('tq_d0_10',u8),('tq_lf',u8),('gp_adv',i16),('gp_fuel',C.c_int8),('blip',u8),('blip_lock',u8),('blip_ms',u16),('blip_wait',u16),('rm_dk',u8),('offen',u16),
 ('sf_adv',i16),('sf_fuel',u16),('lam_soll',i16),('rev_kap',u16),('zw',C.c_int8*6),('zaus',u8),('sperre',u8),('lam_halt',u8),('schub_ms',u16),('mz',u8*6),('segz',u8),('seg_n',u8),('segmask',u32*4),('seg_t',u32),('seg_dt',u32),('seg_ang',u16)]
def curve(pts):
    pts=list(pts)+[pts[-1]]*(NC-len(pts))
    return Curve((i16*NC)(*[p[0] for p in pts]),(i16*NC)(*[p[1] for p in pts]))
ZRPM=(500,700,900,1200,1500,1800,2100,2500,2900,3200,3600,4000,4400,4700,5100,5400,5700,6000,6600,7200)
ZLAST=(10,15,20,25,30,40,50,60,70,80,90,100,120,140,160,200)
def mkzw(f,rpm=ZRPM,load=ZLAST):
    """Zuendkennfeld aus f(Drehzahl, Last) in Grad."""
    m=ZMap((u16*ZN)(*rpm),(u16*ZL)(*load))
    for i,l in enumerate(load):
        for j,r in enumerate(rpm): m.v[i][j]=max(-60,min(120,math.floor(f(r,l)*2+.5)))
    return m
def mkmap(f,typ=Map):
    if typ is ZMap: return mkzw(f)
    rpm=[500,800,1200,1800,2500,3200,4000,4700,5400,6000,6600,7200]; load=[20,30,40,50,60,70,80,90,100,120,160,200]
    m=typ((u16*NT)(*rpm),(u16*NT)(*load))
    for i,l in enumerate(load):
        for j,r in enumerate(rpm): m.v[i][j]=int(f(r,l))
    return m
def ntc(x,y): return Ntc((i16*16)(*x),(i16*16)(*[int(v*0.75-48+.5) for v in y]))
# Fuehlerkennlinien: gerechnet, NICHT aus dem Seriengeraet. NTC 2,5 kOhm bei 20 Grad nach der oeffentlichen Bosch-Tabelle
# (Datenblatt "Temperature Sensor NTC"), dazu ein ANGENOMMENER Vorwiderstand nach 5 V im Steuergeraet. Am eigenen Geraet nachmessen!
NTC_BOSCH=((-40,45313),(-30,26114),(-20,15462),(-10,9397),(0,5896),(10,3792),(20,2500),(30,1707),(40,1175),(50,834),(60,596),(70,436),(80,323),(90,243),(100,187),(110,144),(120,113),(130,89),
           (140,71),(150,58))              # ab 140 Grad mit dem B-Wert der Tabelle verlaengert
def fuehler(r_vor,temp):
    """16 Punkte (Wandlerwert, Grad) aus Tabelle und Vorwiderstand in Ohm"""
    r=dict(NTC_BOSCH); p=sorted((int(1023*r[t]/(r[t]+r_vor)+.5),t) for t in temp)
    return Ntc((i16*16)(*[a for a,_ in p]),(i16*16)(*[t for _,t in p]))
CLT_NTC=fuehler(1000,(-40,-20,-10,0,10,20,30,40,50,60,70,80,90,110,130,150))
IAT_NTC=fuehler(2200,(-40,-30,-20,-10,0,10,20,30,40,50,60,70,80,90,100,120))
OUT={n:i for i,n in enumerate('NONE X4_10 X4_3 X3_6 X3_7 X4_4 X3_21 ISA_A ISA_B VANOS0 VANOS1 X2_1 X2_2 X2_6 X2_12 X3_40 X3_39 X4_18 X4_19 X4_2 X4_20 X4_30 X4_29 X4_21 X3_12 X4_17'.split())}
M54_FOLGE=(1,5,3,6,2,4)             # Zylinder an TPU-Kanal 0..5 im M54-Kabelbaum
KNK_RPM=(1000,1500,2000,3000,4000,5000,6000,7000); KNK_LAST=(30,40,50,60,75,90,120,160)
def klopf_vorgabe(c):
    """Felder der Klopfregelung ab Version 27 neutral vorbelegen: Kennfeld und Fensterlinien sagen dasselbe wie knk_thr,
    knk_start und knk_len und sind ausgeschaltet. Auch fuer Konfigurationen aus aelteren Versionen (tuner.py)."""
    x=list(c.knk_thr.x); y=list(c.knk_thr.y); p=[(x[0],y[0])]
    for q in zip(x[1:],y[1:]):
        if q[0]>p[-1][0]: p.append(q)
    c.knk_kf=c.knk_win=0
    c.knk_thr_kf=mkkf(lambda r,l: max(55,min(255,math.ceil(interp(p,r)/2))),load=KNK_LAST,rpm=KNK_RPM)
    c.knk_zyl[:]=[0]*6
    c.knk_win_a=curve([(r,c.knk_start) for r in KNK_RPM]); c.knk_win_l=curve([(r,c.knk_len) for r in KNK_RPM])
    c.knk_dyn_last=c.knk_dyn_tps=0; c.knk_dyn_ms10,c.knk_dyn_thr=30,60; c.knk_nachf=0
    c.kal_zyl=30; c.ron_on=0; c.ron_start=0; c.ron_last=70; c.ron_s=10
    serie_vorgabe(c)
def tq_vorgabe(c):
    """Spaetester Zuendwinkel beim Momenteneingriff ab Version 31: ausgeschaltet, Vorschlag -8 Grad."""
    c.tq_adv_on=0; c.tq_adv_kf=mkkf(lambda r,l:(-8+16)*4)

# Seriengrenze des Zwischengas-Moments (BMW MS45.1, ip_tq_max_tq_gs_inc): (1/min, Nm)
ZG_SERIE=((1000,50),(2000,50),(3000,40),(4000,30),(5000,20),(6000,10))
def zg_vorgabe(c):
    """Grenze nach Drehzahl ab Version 32: ohne Wirkung (250 Nm)."""
    c.tq_up_lim=curve([(n,250) for n,_ in ZG_SERIE])

def gang_vorgabe(c):
    """Gang 7/8 ab Version 30: Ladedruck und Drehzahlgrenze wie der 6. Gang, keine Erkennung aus der Drehzahl."""
    c.gear_rpm78[:]=(0,0); c.boost_gear78[:]=(c.boost_gear[6],)*2; c.rev_gang78[:]=(c.rev_gang[6],)*2

def serie_vorgabe(c):
    """Felder ab Version 28 neutral vorbelegen: erweiterte Klopfverfahren aus, dahinter Vorschlagswerte."""
    N=(1000,2000,3500,5000)
    c.knk_gp=c.gst_on=0; c.knk_gp_n,c.knk_gp_dyn=16,60
    c.knk_dyn_n=curve([(r,0) for r in KNK_RPM]); c.knk_dyn_l=k4(*[(r,0) for r in N]); c.knk_dyn_z=k4((1000,6),(2000,9),(3500,12),(5000,15))
    c.gst_gas=k4(*[(r,250) for r in N]); c.gst_druck=k4(*[(r,400) for r in N])
    c.gst_zw=mkkf(lambda r,l: 60,load=KNK_LAST,rpm=KNK_RPM)
    c.gst_iat98=k4((20,0),(40,20),(60,30),(80,40)); c.gst_iat91=k4((20,40),(40,60),(60,80),(80,100)); c.gst_v=k4((0,60),(30,50),(80,40),(200,30))
    c.gst_dly=k4(*[(r,3) for r in N]); c.gst_act=k4(*[(r,15) for r in N]); c.gst_wait=k4(*[(r,12) for r in N]); c.gst_inc=k4(*[(r,100) for r in N])
    c.sw_ron=Sw(); c.ron_tank_l,c.ron_tank_ds=0,30
def klopf_platzhalter(c):
    """Vorschlagswerte. Wirken erst mit eingeschalteter Klopfregelung."""
    c.knk_nachf=2; c.knk_dyn_last,c.knk_dyn_tps,c.knk_dyn_ms10,c.knk_dyn_thr=15,20,30,60
def zylinder(c,order,abstand=None,bmw_pins=False):
    """Traegt Zylinderzahl, OT-Lagen und Kanaele ein. order = Zuendfolge ab Zyl 1, abstand =
    Zuendabstaende in Grad KW bis zum jeweils naechsten (Summe 720), ohne Angabe gleichmaessig.
    bmw_pins: Motorzylinder N haengt am selben Pin wie beim M54.
    Ab 8 Zylindern Doppelbelegung (zyl_paar): dann zaehlen ncyl und cyl_tdc Ausgaenge."""
    n=len(order); abstand=abstand or [720/n]*n
    assert sorted(order)==list(range(1,n+1)) and order[0]==1 and len(abstand)==n and round(sum(abstand))==720
    c.zyl_paar=0
    if n>6:                                  # 8, 10, 12: Stelle i und i+n/2 der Zuendfolge teilen sich Ausgang i
        h=n//2; assert n<=12 and n==2*h and not bmw_pins and all(abs(a-b)<.01 for a,b in zip(abstand[:h],abstand[h:]))
        t=0
        for i in range(h): c.cyl_tdc[i]=int(round(t*10)); t+=abstand[i]
        c.ncyl=h; c.zyl_paar=1; c.ch_inj[:]=c.ch_ign[:]=range(6); c.lam_bank2=0; return c
    t=0
    for z,a in zip(order,abstand): c.cyl_tdc[z-1]=int(round(t*10))%7200; t+=a
    c.ncyl=n
    for z in range(6):
        ch=M54_FOLGE.index(z+1) if bmw_pins else z
        c.ch_inj[z]=ch; c.ch_ign[z]=ch
    return c
def k4(*p): return K4((i16*4)(*[a for a,_ in p]),(i16*4)(*[b for _,b in p]))
def mkkf(f,load=(5,15,25,40,55,70,85,100),rpm=(700,1200,2000,2800,3600,4500,5500,6500)):
    m=Kf((u16*8)(*rpm),(u8*8)(*load))
    for i,l in enumerate(load):
        for j,r in enumerate(rpm): m.v[i][j]=max(0,min(255,int(f(r,l)+.5)))
    return m
def interp(punkte,x):
    if x<=punkte[0][0]: return punkte[0][1]
    for (x0,y0),(x1,y1) in zip(punkte,punkte[1:]):
        if x<=x1: return int(y0+(y1-y0)*(x-x0)/(x1-x0))
    return punkte[-1][1]
def lam_konstant(c,pm):
    """Ganzes Lambda-Sollkennfeld auf einen Wert (Lambda * 1000)."""
    for i in range(8):
        for j in range(8): c.lam_map.v[i][j]=(pm+2)//5
def config(teeth=36,missing=1):
    c=Cfg(tooth0_btdc=1000,load_mode=0,fix_on=0,fix_adv=100,req_fuel_us=16200,inj_angle=900,rev_limit=6800,rev_hyst=200,crank_rpm=400,
          crank_adv=80,dwell_min_us=1000,dwell_max_us=6000,dfco_rpm=1600,dfco_tps=2,tpsdot_thr=5,ae_us_per_pct=60,ase_ms=10000,
          teeth=teeth,missing=missing,crank_rising=1,inj_invert=0,ign_invert=0,
          # Wandlerkanaele der MS45.1 (+0x80 = QADC_B); MAP = Nachruesteingang SHFM
          ch_clt=59,ch_iat=48,ch_tps=2,ch_map=0x80+58,ch_vbat=0x80+52,
          tps_adc0=100,tps_adc100=900,map_kpa0=10,map_kpa1023=260,vbat_mv1023=28706,   # MAP/TPS Platzhalter
          clt_ntc=CLT_NTC,iat_ntc=IAT_NTC,
          ch_kl15=0x80+55,fp_out=OUT['X4_10'],fp_pwm=0,fp_freq_hz=20,fp_prime_ms=3000,
          ncyl=4,ch_inj=(u8*6)(0,1,2,3,4,5),ch_ign=(u8*6)(0,1,2,3,4,5),
          boost_out=0,boost_tps_min=60,boost_duty_max=90,boost_freq_hz=30,boost_cut_kpa=0,boost_kp=5,boost_ki=8,
          idle_out=0,idle_out2=0,idle_freq_hz=100,fan_out=0,idle_mode=0,idle_kp=20,idle_ki=20,idle_tps=2,idle_min=10,idle_max=80,fan_mode=0,fan_freq_hz=10,fan_fail=90,fan_on_c=95,fan_off_c=90,shift_out=0,shift_rpm=6200)
    c.boost_target=curve([(1000,100),(2500,140),(3500,160),(7000,160)])   # Platzhalter
    c.boost_base=curve([(1000,0),(2500,30),(4000,40),(7000,45)])          # Platzhalter
    c.idle_target=curve([(-30,1400),(0,1200),(40,1000),(80,850)])       # Platzhalter
    c.fan_duty=curve([(90,30),(100,60),(110,90)])                        # Platzhalter
    c.idle_duty=curve([(-30,60),(0,50),(40,40),(80,30)])                  # Platzhalter
    zylinder(c,(1,3,4,2))
    # E-Gas, ab Werk aus. Kanaele der MS45.1: Klappe B AN2, Pedal A AN3 / B AN0. Endwerte sind Platzhalter.
    c.etc_on=0; c.etc_max_duty=100; c.etc_hold_duty=42; c.etc_idle_pct=15; c.etc_max_tps=100
    c.ch_tps2=0x80+2; c.ch_pps1=3; c.ch_pps2=0x80+0
    c.tps2_adc0,c.tps2_adc100=920,120; c.pps1_adc0,c.pps1_adc100=150,900; c.pps2_adc0,c.pps2_adc100=75,450
    c.etc_limp_rpm=2000
    # Breitband, ab Werk aus. Alles nach Bosch-Datenblaettern gerechnet, nicht aus dem Seriengeraet:
    # CJ125: Ua = 1,5 V + Ip * 61,9 Ohm * 17, Ur = 5 V / 17 + 15,5 * Messstrom * Ri. LSU 4.2: Innenwiderstand 80 Ohm, Ip ueber Lambda.
    c.ch_lam[:]=(54,57); c.ch_ri[:]=(0x80+57,55); c.lam_heat_out[:]=(OUT['X2_1'],OUT['X2_2']); c.lam_bank2=0x38
    c.lam_ri_ofs,c.lam_ri_target,c.lam_ri_ready=241,80,160
    c.lam_pre_s,c.lam_limit_pct,c.lam_ki,c.lam_min_clt=30,15,5,60
    c.lam_map=mkkf(lambda r,l: (interp(((30,1000),(60,1000),(80,950),(100,880),(150,820),(200,780)),l)+2)//5,load=(30,60,70,80,90,100,150,200),rpm=(500,1200,2000,2800,3600,4500,5500,6500))
    lsu=((.70,-1.85),(.80,-1.08),(.85,-.76),(.90,-.47),(1.009,0.),(1.18,.34),(1.43,.68),(1.70,.95),(2.42,1.40))   # Lambda, Ip in mA
    pumpstrom=lambda l: next(b+(d-b)*(l-a)/(g-a) for (a,b),(g,d) in zip(lsu,lsu[1:]) if l<=g)
    punkte=(.76,.80,.85,.90,.95,.98,1.009,1.05,1.10,1.18,1.27,1.35,1.43,1.55,1.70,2.0)
    c.lam_curve=Ntc((i16*16)(*[max(0,int((1.5+pumpstrom(l)*.0619*17)*1023/5+.5)) for l in punkte]),(i16*16)(*[int(l*1024+.5) for l in punkte]))
    # Klopfen, ab Werk aus. Frequenz, Verstaerkung, Schwelle sind Platzhalter.
    c.ch_knk=50; c.knk_sensor[:]=(0,0,0,1,1,1); c.knk_freq=42
    c.knk_gain=curve([(1500,34),(7000,34)]); c.knk_int=curve([(1500,20),(4000,12),(7000,8)])
    c.knk_thr=curve([(1500,180),(7000,160)]); c.knk_start,c.knk_len=120,420
    c.knk_min_rpm,c.knk_min_clt,c.knk_min_load,c.knk_min_level=1500,60,40,20
    c.knk_step,c.knk_max,c.knk_recover,c.knk_fail=20,100,20,50
    klopf_vorgabe(c)
    c.cam_on,c.cam_rising,c.cam_ch,c.cam_angle,c.cam_win,c.inj_seq_angle=0,1,10,900,450,2200   # Winkel: Platzhalter
    # VANOS, ab Werk aus. Verstellbereich 40/25 Grad (allgemein veroeffentlichte Motordaten des M54), Richtung am Motor pruefen, Rest Platzhalter.
    c.vvt_out[:]=(0,0); c.vvt_ch[:]=(0,0); c.vvt_rising[:]=(1,1); c.vvt_learn=1; c.vvt_dir[:]=(-1,1); c.vvt_freq_hz=244
    c.vvt_ref[:]=(0xFFFF,0xFFFF); c.vvt_range[:]=(400,250)
    c.vvt_hold=curve([(-20,290),(0,300),(20,320),(40,340),(60,360),(80,380),(100,400),(120,420)])
    c.vvt_kp,c.vvt_ki,c.vvt_min,c.vvt_max,c.vvt_rpm_min,c.vvt_clt_min=10,5,12,93,700,20
    c.vvt_map_in=mkmap(lambda r,l: 0); c.vvt_map_ex=mkmap(lambda r,l: 0)         # Sollwerte selbst abstimmen
    # HFM: Kanal B AN56, Kennlinie Bosch 0 280 218 008 aus dem Datenblatt. air_ref_mg = Hubraum je Zylinder x 1,19 mg/cm3
    c.ch_hfm=0x80+56; c.hfm_ncyl=0; c.hfm_raw_min,c.hfm_raw_max,c.hfm_limp_rpm=40,1015,3000; c.air_ref_mg=595
    c.hfm_curve[:]=hfm_kennlinien.VORGABE
    c.hfm_corr=mkmap(lambda r,l: 100)
    c.hfm_fb=mkmap(lambda r,l: 100)
    c.hfm_fb.load[:]=(0,3,6,10,15,20,30,40,50,60,80,100)         # Achse: Drosselklappe in %
    for i,t in enumerate(c.hfm_fb.load):                           # Platzhalter
        for j in range(NT): c.hfm_fb.v[i][j]=min(100,20+2*t)
    # Sportfunktionen ab Werk aus (Schalter SW_OFF); Zahlen sind Vorschlaege
    c.ch_sw[:]=(c.ch_clt,c.ch_clt); c.rev_cut=3
    c.lc_cut,c.lc_tps_min,c.lc_vss_max,c.lc_rpm,c.lc_window,c.lc_arm_rpm,c.lc_max_ms,c.lc_adv=2,60,8,4000,300,2500,8000,0
    c.fs_cut,c.fs_tps_min,c.fs_rpm_min,c.fs_drop,c.fs_window,c.fs_max_ms,c.fs_adv=2,70,3500,500,200,500,0
    c.pit_cut,c.pit_rpm,c.pit_window=2,3500,300
    # Gang, Kennfeldumschaltung, TC, Flex, Anti-Lag: ab Werk ohne Wirkung; Zahlen sind Vorschlaege
    c.gear_tol=7; c.boost_gear[:]=(100,)*7; c.boost_gear78[:]=(100,)*2; c.map2_boost=100; c.adv2=c.adv
    c.tc_slip,c.tc_vss_min,c.tc_ret,c.tc_ret_max,c.tc_cut,c.tc_cut_max=10,10,10,150,5,80
    c.ff_sub,c.ff_adc0,c.ff_adc100,c.ff_boost=30,102,921,100
    c.ff_fac=curve([(0,100),(10,104),(20,109),(40,119),(60,132),(70,139),(85,152),(100,163)])
    c.ff_crank=curve([(-30,150),(-20,120),(-10,90),(0,65),(10,45),(20,30),(40,15),(80,0)])
    c.ff_wue=curve([(-30,30),(-20,25),(-10,20),(0,15),(10,12),(20,10),(40,5),(80,0)])
    c.ff_adv=curve([(20,0),(40,0),(60,0),(80,0),(100,0),(130,0),(160,0),(200,0)])
    c.als_tps,c.als_cut,c.als_enrich,c.als_air,c.als_adv=5,30,15,60,-150
    c.als_rpm_min,c.als_rpm_max,c.als_max_ms,c.als_pause_ms=2500,6500,5000,5000
    c.als_clt_min,c.als_clt_max,c.als_egt_max=70,105,900
    # E-Thermostat, freie Schaltausgaenge, Wandfilm: ab Werk aus
    c.th_gain,c.th_max,c.th_fail=10,100,100
    c.th_target=curve([(20,105),(40,105),(60,100),(80,90),(100,85),(200,85)])
    for a in c.aux: a.hyst=200; a.clt_min=-40
    c.wf_x=curve([(-30,55),(-10,48),(0,42),(20,35),(40,28),(60,22),(80,18),(110,15)])
    c.wf_tau=curve([(-30,200),(-10,150),(0,120),(20,80),(40,60),(60,40),(80,30),(110,25)])
    # Motorschutz: ab Werk aus; Zahlen sind Vorschlaege
    c.iat_adv=curve([(20,0),(40,0),(50,0),(60,0),(70,0),(80,0),(90,0),(100,0)])
    c.lean_load,c.lean_delta,c.lean_ms10,c.lean_rpm=80,12,50,2000
    # Einspritzberechnung: inj_flow 0 = req_fuel_us direkt
    c.inj_flow,c.stoich,c.fuel_dens,c.disp_ccm,c.inj_ref_kpa,c.sys_kpa=0,1440,745,1998,300,350
    # Moment und Nachkat ab Werk aus; Zahlen sind Vorschlaege
    c.tq_max_nm,c.tq_ret_max,c.tq_max_ms,c.tq_rpm_min=300,250,2000,1200
    tq_vorgabe(c)
    # Zwischengas ab Werk aus; vorsichtige Vorschlaege, am Fahrzeug abstimmen
    c.tq_up_nm=50
    zg_vorgabe(c)
    c.tq_up_pedal,c.tq_up_max_ms,c.tq_up_pause_ms,c.tq_up_rpm_min,c.tq_up_rpm_max=10,600,400,1200,6000
    c.tq_up_tps=curve([(0,0),(5,4),(10,6),(20,9),(30,12),(50,16),(70,20),(100,25)])
    c.tq_eff=curve([(0,100),(50,95),(100,87),(150,76),(200,63),(250,50),(300,40),(400,25)])
    c.tq_map=mkmap(lambda r,l: max(0,min(100,l*0.8)))
    import momente; momente.generisch_in(c, mkmap, curve)          # Momentenmodell (tq_on 2), allgemeine Werte
    c.ch_nk[:]=(56,51); c.nk_heat_out[:]=(OUT['X2_6'],OUT['X2_12'])
    c.nk_pre_s,c.nk_limit,c.nk_heat_mv,c.nk_target_mv=30,30,9000,650
    c.ch_oilt,c.ch_oilp=49,49; c.oilp_kpa0,c.oilp_kpa1023=0,1000
    c.oilp_min=curve([(500,60),(1000,80),(2000,150),(3000,200),(4000,250),(5000,300),(6000,330),(7000,350)])
    c.oilt_max,c.prot_rpm=135,3500
    # Serienfunktionen ab Werk aus (Ausgang bzw. Schalter 0); Zahlen sind Vorschlaege
    c.tev_hz,c.tev_max,c.tev_auf_s,c.tev_zu_s,c.tev_clt=30,80,60,20,60
    c.tev_kf=mkkf(lambda r,l: min(80,l*r/3500))
    c.sl_last,c.sl_fett,c.sl_clt_min,c.sl_clt_max,c.sl_rpm=60,25,-10,50,3500; c.sl_zeit=k4((-10,90),(10,80),(30,50),(50,20))
    c.kh_zw,c.kh_last,c.kh_n10,c.kh_clt_min,c.kh_clt_max=150,50,20,-10,50
    c.ac_gas,c.ac_n10,c.ac_luft,c.ac_luefter,c.ac_clt,c.ac_rpm_min,c.ac_rpm_max=90,5,4,40,115,500,6000
    c.eb_ein,c.kk_clt,c.nl_clt=50,85,100
    c.st_max_s,c.st_pause_s,c.st_rpm=10,3,650
    c.ll_ub_v10,c.ll_dash_ds=120,10
    c.gra_vmin,c.gra_vmax,c.gra_kp,c.gra_ki,c.gra_max=30,180,20,8,70
    c.rev_kalt=k4((-20,10000),(20,10000),(50,10000),(80,10000))
    c.mf_kp,c.mf_ki,c.mf_max,c.mon_tol,c.mon_ds=2,4,100,25,5
    c.mf_pedal=mkkf(lambda r,p: min(100,p*(1.35-0.35*r/6500)),load=(0,8,16,30,45,60,80,100))
    c.mf_dk=mkkf(lambda r,m: min(100,m*m/100*0.55+m*(0.12+0.33*r/6500)),load=(0,8,16,30,45,60,80,100))
    c.la_max,c.la_last,c.la_clt,c.kal_max=15,35,70,60
    c.ve_ruhe=c.ve; c.sm_vol=900; c.sm_abgl=8; c.swe_n=6; c.sm_isa=230
    c.ll_cs_n10=0; c.ll_cs_s=3; c.ll_cs_vss=10; c.lt_on=0; c.lt_amp=4; c.lt_ds=10; c.tev_iat=-40          # Anfahrhilfe ab Werk aus
    c.rm_nmax=5984; c.rm_on=0; c.rm_trig=3; c.rm_gaenge=126; c.rm_zu=31; c.rm_tipp=102          # Rev-Match ab Werk aus
    c.rm_t_tipp,c.rm_t_kuppl,c.rm_t_max,c.rm_t_bremse,c.rm_t_pruef,c.rm_t_nach,c.rm_t_vor=40,200,150,10,40,20,25
    c.rm_n_pruef,c.rm_vmin,c.rm_vmax,c.rm_nmin,c.rm_clt,c.rm_band,c.rm_ueber=12,30,250,80,60,192,160
    c.rm_nm,c.rm_halt,c.rm_reserve=40,5,10
    c.aus_tank_ch=0; c.aus_tank_min=0          # Aussetzersperre und OBD 09 ab Werk aus (vin bleibt 0)
    c.sm_area=curve([(0,3),(32,20),(64,60),(100,110),(200,270),(400,680),(700,1500),(1000,2500)])
    c.aus_rate=30; c.aus_thr=k4((700,60),(2000,35),(4000,20),(6000,14))
    c.kat_stim,c.kat_mv=20,300; c.wd_s10,c.wd_clt=90,70
    c.mil_maske[:]=(0xFFFFFFFF,0xFFFFFFFF)
    c.bt_tau_s,c.bt_fett,c.bt_max=8,10,930; c.bt_kf=mkkf(lambda r,l: (350+r*0.06+l*2.2)/4)
    c.ar_max,c.ls_ms10=40,25; c.schub_fett_ds,c.schub_clt=10,-40; c.mz_rpm=1000
    c.last2_mix=k4((0,0),(1000,0),(3000,0),(6000,0)); c.ve2=mkmap(lambda r,l: 45+35*math.exp(-((r-4200)/2600)**2)+0.1*l)
    c.lam_v0,c.lam_v5=680,1360; c.fq_ch,c.fq_ppkm=12,4000; c.ch_kaus,c.ch_ecu,c.ch_baro=0x3A,0xB2,0xB6    # Anschluesse der MS45.1: Kuehleraustritt A-AN58, Steuergeraet B-AN50, Umgebungsdruck B-AN54
    c.baro_kl=k4(*[(int((.009*p-.095)*1023+.5),p) for p in (20,50,80,110)]); c.bsd_ug=k4((-10,146),(20,142),(50,139),(80,136))   # Drucksensor: uebliche Kennlinie U = 5 V (0,009 p - 0,095), angenommen. Ladespannung: Vorschlag; c.bsd_lr=1
    ntc10=lambda t: 1e4*math.exp(3850*(1/(t+273.15)-1/298.15))
    c.ecu_ntc=k4(*[(int(1023*ntc10(t)/(ntc10(t)+1000)+.5),t) for t in (120,80,40,0)])   # angenommen: NTC 10 kOhm (B 3850) mit 1 kOhm
    c.led_kalt=k4((60,7),(70,5),(80,2),(85,0)); c.led_n=k4((5500,0),(5800,2),(6100,5),(6400,7))
    # CAN ab Werk aus, 500 kbit/s
    c.can_on[:]=(0,0); c.can_rate[:]=(1,1)
    c.etc_pedal=curve([(0,0),(10,5),(25,14),(40,26),(55,42),(70,62),(85,84),(100,100)])
    # Regler: eigene, symmetrische Vorschlagswerte, nur am Klappenmodell (hw/model.c) erprobt
    c.etc_p=curve([(-1000,-1000),(-150,-1000),(-25,-300),(-3,-80),(3,80),(25,300),(150,1000),(1000,1000)])
    c.etc_i=curve([(-25,-3),(-12,-9),(-6,-6),(-1,-1),(1,1),(6,6),(12,9),(25,3)])
    c.etc_d=curve([(-90,-900),(-40,-550),(-12,-260),(-1,-25),(1,25),(12,260),(40,550),(90,900)])
    c.fp_duty=curve([(30,100),(260,100)])          # Platzhalter: immer voll
    c.dwell_vbat=curve([(60,800),(80,550),(100,420),(120,340),(135,300),(150,260)])   # Platzhalter
    c.dead_vbat=curve([(60,3200),(80,2100),(100,1500),(120,1100),(135,900),(150,750)]) # Platzhalter
    c.wue_kf=mkkf(lambda l,t: interp(((-30,180),(-10,160),(10,140),(30,125),(50,112),(70,100)),t-50)-50,load=(20,40,60,80,100,120,130,150),rpm=(10,20,30,40,60,80,100,200))
    c.ase_clt=curve([(-30,60),(0,45),(20,35),(60,20),(90,15)])
    c.crank_kf=mkkf(lambda n,t: interp(((-30,2500),(-10,1600),(10,1000),(30,700),(60,500),(90,400)),t-50)/25,load=(20,30,40,50,60,80,110,140),rpm=(100,150,200,250,300,350,400,500))
    c.adv_clt=curve([(-30,40),(0,30),(40,10),(70,0),(105,0),(115,-50)])
    c.ve=mkmap(lambda r,l: 45+35*math.exp(-((r-4200)/2600)**2)+0.1*l)
    c.adv=mkmap(lambda r,l: max(6,min(38,10+r*0.005-max(0,l-60)*0.2)),ZMap)
    return c

def pendel(rpm,osc):  # Drehungleichfoermigkeit nimmt mit der Drehzahl ab (Annahme)
    return osc*min(1.0,(220/max(rpm,1))**1.5)
def run(profile, dur_ms, osc=0.0, noise=0.0, seed=1, drop=(), teeth=36, missing=1):
    random.seed(seed); c=config(teeth,missing); e=Eng(); N,M=teeth,missing; pitch=360/N; t0=c.tooth0_btdc/10; L.ec_init(C.byref(e),C.byref(c))
    now=1000; th=random.uniform(0,720); next_ms=now
    done={}; hw={k:None for k in ('ign0','ign1','inj0','inj1')}; pin={k:False for k in hw}; on_ang={}; on_t={}
    sparks=[]; injs=[]; maxdwell=0; synced_at=None; s=Sens(95,11000,20,20,3); rpm=0
    end=now+dur_ms*TPMS; STEP=10; nteeth=0
    def sync_hw():
        for i in range(2):
            for kind,arr in (('ign',e.ign),('inj',e.inj)):
                k=f'{kind}{i}'; ch=arr[i]; p=hw[k]
                if pin[k]:
                    if ch.state==2 and p and ch.t_on==p[0]: hw[k]=(p[0],ch.t_off)   # laufender Puls nachgefuehrt
                elif ch.state!=0 and ch.t_on!=done.get(k): hw[k]=(ch.t_on,ch.t_off)
                elif p and p[0]>now: hw[k]=None
    while now<end:
        t_ms=(now-1000)/TPMS; rpm,tps,mapk,vbat=profile(t_ms)
        w=rpm*360/60/(TPMS*1000)*(1+pendel(rpm,osc)*math.cos(math.radians(2*th)))   # Grad je Tick
        th0=th; th+=w*STEP; now+=STEP
        # Zahnflanken bei -t0 + k*Teilung, die letzten M je Umdrehung fehlen
        k0=math.floor((th0+t0)/pitch); k1=math.floor((th+t0)/pitch)
        if k1>k0 and k1%N<N-M and (k1 not in drop):
            tt=now-int((th-(-t0+pitch*k1))/w) if w>0 else now
            L.ec_tooth(C.byref(e),u32(tt)); nteeth+=1; sync_hw()
        if noise and w>0 and random.random()<noise*STEP*w/pitch:
            L.ec_tooth(C.byref(e),u32(now)); sync_hw()
        if now>=next_ms:
            next_ms+=TPMS; s.tps_pct=tps; s.map_kpa=mapk; s.vbat_mv=vbat
            L.ec_1ms(C.byref(e),C.byref(s),u32(now)); sync_hw()
        if e.sync==2 and synced_at is None: synced_at=t_ms
        for k,p in hw.items():
            if not p: continue
            if not pin[k] and p[0]<=now:
                pin[k]=True; on_t[k]=p[0]; on_ang[k]=th-w*(now-p[0])
            if pin[k] and p[1]<=now:
                pin[k]=False; done[k]=p[0]; ang=th-w*(now-p[1]); dur=(p[1]-on_t[k])/TPMS; hw[k]=None
                if k.startswith('ign'):
                    maxdwell=max(maxdwell,dur); sparks.append((t_ms,int(k[-1]),ang,dur,rpm,e.adv/10))
                else: injs.append((t_ms,int(k[-1]),on_ang[k],dur,rpm,e.pw_us/1000))
    return dict(sparks=sparks,injs=injs,maxdwell=maxdwell,synced=synced_at,e=e,pins=pin,teeth=nteeth,
                stuck=[k for k,v in pin.items() if v and now-on_t[k]>30*TPMS])

def err(sp):  # Winkelfehler Funke gegen Soll
    _,ch,ang,_,_,adv=sp
    return (ang-(ch*180-adv)+180)%360-180
def stat(res,a,b):
    sel=[x for x in res['sparks'] if a<=x[0]<b]
    if not sel: return 'keine Funken'
    ers=sorted(abs(err(x)) for x in sel)
    gaps={}
    for ch in (0,1):
        an=[x[2] for x in sel if x[1]==ch]
        for p,q in zip(an,an[1:]): n=round((q-p)/360); gaps[n]=gaps.get(n,0)+1
    return (f'{len(sel):4d} Funken, Winkelfehler median {ers[len(ers)//2]:.2f}, 99% {ers[int(len(ers)*.99)]:.2f}, max {ers[-1]:.2f} Grad; '
            f'Abstand in Umdrehungen {gaps}; Ladezeit {min(x[3] for x in sel):.2f}..{max(x[3] for x in sel):.2f} ms')
def lin(t,a,b,x,y): return x+(y-x)*(t-a)/(b-a)
def drive(t):
    if t<1500: return 220,3,95,10500
    if t<2000: return lin(t,1500,2000,220,900),3,35,13800
    if t<3000: return 900,3,35,13800
    if t<6000: return lin(t,3000,6000,900,6500),min(100,3+int((t-3000)/2)),95,13800
    if t<7000: return 6500,100,98,13800
    if t<7600: return 7100,100,98,13800
    if t<9000: return lin(t,7600,9000,6000,1200),0,25,13800
    return 1000,3,35,13800
if __name__=='__main__':
    r=run(drive,10000,osc=0.30)
    print('synchron nach %.0f ms, Verluste %d'%(r['synced'],r['e'].sync_losses))
    for n,a,b in (('Anlassen 220/min +-30%',0,1500),('Hochlaufen',1500,2000),('Leerlauf',2000,3000),('Beschleunigen',3000,6000),
                  ('6500 konstant',6000,7000),('7100 (Begrenzer)',7050,7600),('Schub',7700,9000)):
        print(f'{n:24s}',stat(r,a,b))
        ij=[x for x in r['injs'] if a<=x[0]<b]
        print(' '*24, f'{len(ij)} Einspritzungen' + (f', {min(x[3] for x in ij):.2f}..{max(x[3] for x in ij):.2f} ms' if ij else ''))
    print('max. Ladezeit %.2f ms, Ausgaenge am Ende high: %s'%(r['maxdwell'],[k for k,v in r['pins'].items() if v]))
