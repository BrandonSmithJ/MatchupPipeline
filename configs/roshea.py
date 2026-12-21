from subprocess import getoutput
from pathlib import Path 
import os
import sys
username = getoutput('whoami') 

#===============***** This is for f001 - av3 - Matchup processing
proc = "MSI" # "EMIT"
test_bool    = False
REMARCO_bool = False
COLOMBIA_bool= False

if proc == "OLI":
	datasets = ['PC_1_Sylvia'] #['PC_1_Ben_Aeronet_lucinda'] #['PC_1_Akash_OLI_matchups_V4'] #['PC_1_Ben_Aeronet'] #['PC_1_WATERHYPERNETS'] #['PC_1_Ben_LST_Inland'] #['PC_1_Ben_Aeronet'] # ['PC_1_Ben_Aeronet_subset'] #['PC_1_Ben_LST_Inland'] #['PC_1_Ben_Aeronet_subset'] #['PC_1_Ben_LST_Full'] #['PC_1_Ben_LST_Inland'] #['PC_1_OLI_2024_05_ERIE'] #['PC_1_Ben_LST_Full'] #['PC_1_Ben_Aeronet'] # ['PC_1_Ben_Aeronet'] #['PC_1_Akash_OLI_matchups_V3'] #['PC_1_Ben_Aeronet'] #['PC_1_Ben_LST_Full'] #['PC_1_Akash_OLI_matchups_V3'] #['PC_1_Akash_OLI_matchups_V2_failures'] #['PC_1_Logan_Zebro']#['PC_1_David_Coulter_2'] #['PC_1_Akash_OLI_matchups'] #['PC_1_OCI_4_OLI']#['PC_1_David_Coulter']#['PC_1_OLI_Boston_N07_timeseries']#["PC_1_OCI_4_OLI"]#['PC_1_Ocean_Optics']#['PC_1_OLI_202405'] # _Boston_matchups_10_26_23'] #['OLI_MSI_matchups_CB_SF']# ['OLI_test_image_Boston_matchups_10_26_23'] #['OLI_MSI_matchups_CB_SF'] #OLI_MSI_matchups_Lake_Erie
	sensors  = ['OLI'] # 'MOD','VI'

if proc == "MSI":
	datasets = ['PC_1_REMARCO_tiles'] #['PC_1_Sylvia'] #['PC_1_MAJO_French_WI'] #['PC_1_REMARCO_tiles'] #['PC_1_Akash_MSI_matchups_V4'] #['PC_1_Eve'] #['PC_1_Andrea'] #['PC_1_Mueller'] #['PC_1_Kiffney_insitu'] #['PC_1_will_glint'] #['PC_1_CyanoSCape_KR'] #['PC_1_MSI_2024_05_CB'] #['PC_1_Akash_MSI_matchups_V4'] #['PC_1_test_MSI'] #['PC_1_SSEA'] #['PC_1_Will_glint'] #['PC_1_CyanoSCape_ZK'] #['PC_1_Akash_MSI_matchups_V2_failures'] #['PC_1_EROS_oyster'] #['PC_1_Joan_Full'] #['PC_1_Joan_COL'] #['PC_1_Joan_CUB'] #['PC_1_Joan_ELS'] #['PC_1_Joan_MEX'] #['PC_1_Joan_NIC'] #['PC_1_Joan_PER'] #['PC_1_Joan_URU']  #['PC_1_Joan_ARG'] #['PC_1_MS_SouthAfricanDams'] #`['PC_1_CyanoSCape_KR_EMIT'] #['PC_1_CyanoSCape_RV'] #['PC_1_CyanoSCape_ZK'] #['PC_1_MSI_Luka'] #['PC_1_MS_SouthAfricanDams'] #['PC_1_Marie'] #['PC_1_Kiffney']#['PC_1_MSI_AQV_test']  #['PC_1_MSI_Luka']  #['PC_1_MSI_AQV_test'] #['PC_1_Kiffney'] #['PC_1_Tong'] #['PC_1_MSI_Planet'] #['PC_1_Akash_MSI_matchups'] #['PC_1_MSI_Luka'] #['PC_1_Joan_Cabeza'] #['OLI_test_image_Damariscotta_1'] #['PC_1_MSI_Luka'] #['PC_1_David_Coulter'] #['PC_1_OLI_Boston_N07_timeseries']#['PC_1_OLI_MSI_CB']#["PC_1_OLI_202405_10172020"] #["PC_1_OCI_4_MSI"] #["PC_2_DA_matchups"] #['PC_1_Ocean_Optics']#['OLI_test_image_Erie_stations']#['PC_1_MSI_202405'] #['OLI_test_image_Erie_stations']#['OLI_test_image_Quabbin_reservoir_timeseries'] #['CONUS_2023'] #['OLI_test_image_Quabbin_reservoir_timeseries'] #['OLI_test_image_Oyster_farm']#['MSI_test_image_chla_tss_matchups'] # ['MSI_test_image_Honga_TS_1']
	sensors  = ['MSI']

if proc == "OLCI":
        datasets = ['PC_1_DA_imagery'] #['PC_1_WATERHYPERNETS_Coarse'] #['PC_1_Aeronet'] #['PC_1_Chintan_matchups'] # ["PC_1_CyanoSCape_full"] #["PC_1_COLOMBIA_MAJO"] #['PC_2_OLCI_test_image']   #['PC_1_Chintan_matchups'] #['PC_1_Joan_Full'] #['PC_2_OLCI_test_image'] #["PC_2_DA_matchups"] #['PC_1_Chintan_matchups'] #['PC_1_Akash_P2']#['PC_1_Aeronet'] #['PC_1_Chintan_matchups'] #['PC_1_Akash_AG'] #['PC_1_Akash_P2'] #['PC_1_OLCI_test_image'] #['PC_1_Akash_AG']#['PC_1_OLCI_test_image'] #["PC_1_Ocean_Optics"]#['PC_1_OLI_Boston_N07_timeseries'] #["PC_1_OLI_MSI_CB"] #["PC_1_DA_imagery_subset"] #["PC_2_DA_matchups"] #["PC_1_Ocean_Optics"]
        sensors  = ["OLCI"]

if proc == "MOD":
        datasets = ["PC_1_Arun_CB_Full"] #['PC_1_Ocean_Optics_MV'] #["PC_1_Arun_CB_Full"]#['PC_1_Joan_Full'] #['SaltonSea_1999_2025'] #['GSL_1999_2025'] #['MonoLake_1999_2025'] #['MODIS_VIIRS_test_image'] #['MonoLake_1999_2025'] #['MODIS_VIIRS_test_image'] #['terminal_lakes']#['OLI_test_image_Erie_stations'] #['CONUS_2023'] #['OLI_test_image_Quabbin_reservoir_timeseries'] #['OLI_test_image_Oyster_farm']#['MSI_test_image_chla_tss_matchups'] # ['MSI_test_image_Honga_TS_1']
        sensors  = ['MOD']

if proc == "VI":
        datasets = ['PC_1_Ocean_Optics_MV'] #['MonoLake_1999_2025'] #['PC_1_Joan_Full'] #['SaltonSea_1999_2025'] #['GSL_1999_2025'] #['MODIS_VIIRS_test_image'] #['terminal_lakes'] #['SaltonSea_1999_2022']
        sensors  = ['VI']

if proc == "OCI":
    datasets =  ['PC_1_MAJO_French_WI'] #["PC_1_Akash_PACE_01302026"] #['PC_1_Aeronet_PVST'] #['PC_1_Akash_EMIT_OCI'] #['PC_1_WATERHYPERNETS_Coarse'] #['PC_1_Erie_PACE_OEL'] #['PC_1_Chintan_matchups']#['PC_1_Aeronet_PVST'] #['PC_1_Chintan_matchups'] #['MonoLake_1999_2025'] #['SaltonSea_1999_2025'] #['GSL_1999_2025'] #['MonoLake_1999_2025'] #['PC_1_Aeronet'] #['PC_1_NASAPVST_Rrs'] # ['PC_1_Chintan_matchups'] # ['PC_1_Aeronet'] #[f'PC_1_test_{proc}'] #['PC_1_OCI_2']#['PC_1_Chintan_matchups']  #['PC_1_OCI_total'] #['PC_1_Chintan_matchups'] #['PC_1_Aeronet_Jane'] #['PC_1_OCI'] #['PC_1_Chintan_matchups'] # ['PC_1_OCI'] #['PC_1_Aeronet'] # ['PC_1_Chintan_matchups']#['PC_1_OCI']#'PC_1_OCI_2']
    sensors  = ['OCI']

if proc == "EMIT":
    datasets = ['PC_1_Maria_3'] #['PC_1_Akash_EMIT_OCI'] #['PC_1_AeronetFlagged'] #['PC_1_Aeronet'] #['PC_1_WATERHYPERNETS'] #['PC_1_AERONET_emsubset'] #['PC_1_EMIT_Sun_Glint'] #['PC_1_Aeronet'] #['PC_1_CyanoSCape_TW_EMIT'] #['PC_1_EMIT_SA_11_08'] #['PC_1_EMIT_Sun_Glint'] #['PC_1_EMIT_SA'] #PC_1_OCI_4
    sensors  = ['EMIT']

if test_bool:     datasets = [f'PC_1_test_{proc}']
if REMARCO_bool:  datasets = ['PC_1_REMARCO']
if COLOMBIA_bool: datasets = ["PC_1_COLOMBIA_MAJO"]

#===================================
#         Path Definitions
#===================================
tiles = {'OLI' : {'IRL' : '016040', 'GB': '024029','CB':'014034'},
        'MSI' : {'CB'  : 'T18SUG', '20201017': ''},}

# AC processors' paths 
l2gen_path             = '/run/cephfs/m2cross_scratch/f003/skabir/Aquaverse/matchup_deployment_SLURM/atm_corr/ac_processors/SeaDAS/SeaDAS_V2022_3/ocssw'
if 'OCI' in sensors : l2gen_path             = '/tis/m2cross/scratch/f003/roshea/atm_corr/seadas_V2025_1/ocssw' #'/tis/m2cross/scratch/f003/roshea/atm_corr/seadas/ocssw'
if 'OLI' in sensors or 'MSI' in sensors: l2gen_path = "/tis/m2cross/scratch/f003/roshea/atm_corr/seadas_V2026_3/ocssw"

#if 'MOD' in sensors: l2gen_path = '/data/roshea/SCRATCH/AC/ocssw'

acolite_path           = '/tis/m2cross/scratch/f003/roshea/atm_corr/acolite/source_code/acolite-20231023.0/acolite' #'/run/cephfs/m2cross_scratch/f003/skabir/Aquaverse/matchup_deployment_SLURM/atm_corr/ac_processors/acolite/acolite-20221114.0/acolite' 
if 'OCI' in sensors: acolite_path = '/tis/m2cross/scratch/f003/roshea/atm_corr/acolite/source_code/acolite-20251013.0/acolite'
if 'OLI' in sensors or 'MSI' in sensors: acolite_path = '/tis/m2cross/scratch/f003/roshea/atm_corr/acolite/source_code/acolite-20260421.0/acolite'


polymer_path           = '/run/cephfs/m2cross_scratch/f003/roshea/atm_corr/polymer-v4.17beta2/polymer'
if 'OCI' in sensors: polymer_path = '/run/cephfs/m2cross_scratch/f003/roshea/atm_corr/polymer_V4_17/polymer'

ocsmart_path           = '/tis/m2cross/scratch/f003/roshea/atm_corr/OC-SMART_Python_Linux_v2.2/'

isofit_path            = str(Path(__file__).resolve().parent.parent.joinpath('AC').joinpath('L2_processing').joinpath('isofit'))
aquaverse_path         = str(Path(__file__).resolve().parent.parent.joinpath('AC').joinpath('L2_processing').joinpath('aquaverse'))

stream_backend_path    = '/tis/m2cross/scratch/f002/wwainwr1/stream/backend'
stream_env_path        = '/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate' #'/tis/m2cross/scratch/f002/wwainwr1/venv/bin/activate'

#scratch_path   = Path(f'/data/{username}').joinpath('SCRATCH')
scratch_path           = Path(f'/tis/m2cross/scratch/f003/roshea/matchup_pipeline_dev_test/{username}/SCRATCH') 
insitu_path            = scratch_path.joinpath('Insitu') 
output_path            = scratch_path.joinpath('Gathered')
output_path_local      = scratch_path.joinpath('Gathered')

proj_path='/tis/m2cross/scratch/f004/roshea/Seadas_versions/Seadas_V2022_3/ocssw/opt/share/proj'
os.environ['PROJ_LIB'] = proj_path
#===================================
#    Processing Parameters
#===================================
local_processing       = True
test_pipeline_celery   = False
job_deploy_delay       = 30
#===================================
#    Data Search Parameters
#===================================  

max_cloud_cover        = 100 #Max cloud cover for downloading/processing. Only works for Sentinel 2 and OLI
search_day_window      = None
search_minute_window   = None
search_year_range      = None
timeseries_or_matchups = 'timeseries'
scene_id               = '' # will only process scenes with this substring if set
max_processing_scenes  = 150
download_via_aquaverse = False
filter_unprocessed_imagery = False
#===================================
# Atmospheric Correction Parameters
#===================================
ac_timeout             = 800 # number of minutes an AC processor can run before being terminated
ac_methods             = ['l2gen'] # Atmospheric Correction methods to apply
apply_bounding_box     = True
aquaverse_prod_level   = 3
save_L2R               = True
#===================================
#    Data Extraction Parameters
#===================================
extract_window         = 1 # pixels to extract around the center pixel (e.g. 1 -> 3x3 window)
exclude_window         = 0 # pixels to exclude around center
#===================================
#    Plotting Parameters
#===================================
fix_projection_Rrs     = False
plot_products          = True
plot_Rrs               = False
save_nc                = False
save_nc_object_storage = False
save_tif               = False
#===================================
#    Data Cleanup Parameters
#===================================
remove_L2_tile         = False
overwrite              = False
remove_scene_folder    = False
remove_L1_tile         = False

#===================================
#    Atmospheric correction arguments
#===================================
extra_cmd              = {}
AQV_l2gen_requirements = {'l2prod' :['glint_coef','no2_frac','no2_strat','no2_tropo','ozone','pressure', 'water_vapor','humidity','windspeed','scattang','solz', 'senz', 'sola', 'sena', 'relaz', 'Rrs_nnn', 'rhos_nnn', 'rhot_nnn','latitude', 'longitude', 'l2_flags'],'maskcloud' : False, 'maskhilt' : False, 'maskstlight' : False}#,'glint_coef','Lt_nnn','Lr_nnn','elev'

Rrs_l2gen_requirements = {'l2prod' :['Rrs_nnn', 'latitude', 'longitude', 'l2_flags',],'maskcloud' : False, 'maskhilt' : False, 'maskstlight' : False}


acolite_planet_requirements = {"l2w_mask_negative_wave_range" : [505,720],"map_l2w": False,"l2w_mask" : True,"l2w_mask_water_parameters" : False,"l2w_mask_negative_rhow" : False,"l2w_mask_high_toa" :True,"l2w_mask_smooth" : False,"l2w_mask_smooth_sigma" : 1,"l1r_delete_netcdf" : True,"l2w_parameters" : ["Rrs_*"],"min_tgas_rho" : 0.0,"nechad_range" : 625}

Mazatlan_acolite_requirements = {"s2_target_res":10,"dsf_aot_estimate":"tiled","dsf_residual_glint_correction":True,"glint_mask_rhos_threshold":0.09,"ancillary_data":True,"ancillary_type":"GMAO_MERRA2_MET","l2w_mask_smooth":False,"l2w_mask_water_parameters":True,"l2w_mask_threshold" : 0.055,"l2w_mask_negative_rhow":True} 

#===================================
#    Location specific overrides
#===================================
# if  'MERIS_test_image' in datasets[0] or 'MOD_VI_test_image' in datasets[0]: 
    # overwrite           = True
    # ac_methods          = ['polymer']  #['l2gen','acolite','aquaverse','polymer']

    # remove_scene_folder = True 
    # remove_L1_tile      = True
    # fix_projection_Rrs  = False
    # search_day_window   = 0 
    # plot_products       = False
    # extract_window      = 1 #3x3

    # extra_cmd = {'l2gen': {'MOD' : {'aer_opt' : '-2','aer_wave_short' : '869','aer_wave_long'  : '2130','l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},
                            # 'VI' : {'aer_opt' : '-2','aer_wave_short' : '868','aer_wave_long'  : '2258','l2prod' : [ 'Rrs_nnn', 'rhos_nnn','Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},
                         # 'MERIS' : {'aer_opt' : '-2','aer_wave_short' : '779','aer_wave_long'  :  '865','l2prod' : [ 'Rrs_nnn', 'rhos_nnn','Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},

                            # },
                  # 'acolite': {},
                  # 'polymer': {},}
    # timeseries_or_matchups = 'matchups'
if 'CONUS' in datasets[0]:
    overwrite              = False# what does it overwrite - everything - yes, even pikle file
    ac_methods             =['aquaverse'] #'l2gen','acolite','polymer','aquaverse'
    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = True
    remove_L1_tile         = True
    fix_projection_Rrs     = False
    plot_products          = False # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    
    apply_bounding_box     = True # what is this - process only a portion of the image
    search_day_window      = 200 #3000 #0 if timeseries_or_matchups == 'matchups' else 3000# looks like it is searching for one day range
    max_cloud_cover        = 20 #5
    aquaverse_prod_level   = 0
    local_processing       = False  #deploy to SLURM nodes
    filter_unprocessed_imagery = False

if  'OLI_test_image' in datasets[0]  or 'MSI_test_image' in datasets[0] or 'PC_1'  in datasets[0] : 
    overwrite              = False# what does it overwrite - everything - yes, even pikle file
    ac_methods             = ['l2gen'] #['isofit'] #['aquaverse',] #,'l2gen'] #,'acolite']#,'l2gen'] #['l2gen','acolite','polymer'] #['l2gen','acolite','polymer'] #['l2gen','acolite','polymer']#,'polymer'] #['l2gen', 'acolite', 'polymer']#,'polymer','acolite'] #'acolite']#['aquaverse'] #,'acolite','l2gen','polymer'] #['aquaverse','acolite','l2gen','polymer']  #'l2gen','acolite','polymer','aquaverse'

    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = False
    remove_L1_tile         = False
    fix_projection_Rrs     = False
    plot_products          = False # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    apply_bounding_box     = False#False # what is this - process only a portion of the image
    search_day_window      = 2000 
    max_cloud_cover        = 100 #50#5
    aquaverse_prod_level   = 3
    local_processing       = False  #deploy to SLURM nodes
    #No2, O3, surface pressure, WV, Humidity, Sensor and solar geometry. 
    
    extra_cmd              = {'l2gen': {'OLCI': AQV_l2gen_requirements,
                                        'OLI' : AQV_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},
                                        'MSI' : AQV_l2gen_requirements, #Rrs_l2gen_requirements,#AQV_l2gen_requirements, #Rrs_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'latitude', 'longitude', 'l2_flags',],'maskcloud' : False, 'maskhilt' : False, 'maskstlight' : False},
                                        'OCI' : AQV_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'rhot_nnn', 'solz', 'senz', 'sola', 'sena', 'relaz', 'humidity', 'water_vapor', 'latitude', 'longitude', 'l2_flags',]},
                                        },
                            #'acolite' : {'MSI': acolite_planet_requirements,},
                            'acolite' : {'OCI': {'dsf_tile_dimensions':[250,250]},
                                         'OLI':{},},
                              #'acolite' : {'MSI': Mazatlan_acolite_requirements,}, #{'s2_target_res':10}},
                                        },
#extra_cmd              = {'l2gen': {'OLI' : {'gain':[1.00,1.00,1.00,1.00,1.00,1.00,1.00],'filter_opt':0},
    #                                    'MSI' : {'gain':[1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0],'filter_opt':0}}}
    save_nc                = False #if plot_products == True and 'aquaverse' not in ac_methods else False #if 'aquaverse' in ac_methods else True
    save_tif               = False #if 'aquaverse' in ac_methods else True
    filter_unprocessed_imagery = False
    #scene_id = 'S2A_MSIL1C_20240418T161831_N0510_R040_T17TLG_20240418T201305'
    #scene_id = 'S2A_MSIL1C_20201017T155251_N0500_R054_T18SUH_20230310T060014'
    #scene_id = "19TCH"#"LC09_L1TP_012030_20220722_20230406_02_T1"
    #extra_cmd.keys()
    save_L2R=False #save acolite L2 as output, for true color imagery
    job_deploy_delay= 10

if  'PC_2'  in datasets[0] :
    overwrite              = False# what does it overwrite - everything - yes, even pikle file
    ac_methods             = ['l2gen'] #['polymer']#['l2gen']#,'polymer','l2gen']#,'aquaverse','acolite','polymer'] #['aquaverse'] #'l2gen','acolite','polymer','aquaverse'
    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = False
    remove_L1_tile         = False
    fix_projection_Rrs     = False
    plot_products          = False # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    apply_bounding_box     = False#False # what is this - process only a portion of the image
    search_day_window      = 3000#3000 #3000 #3000 #0 if timeseries_or_matchups == 'matchups' else 3000# looks like it is searching for one day range
    max_cloud_cover        = 100#50#5
    aquaverse_prod_level   = 3
    local_processing       = True  #deploy to SLURM nodes
    #extra_cmd              = {'l2gen': {'OLI' : {'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},
    #                                    'MSI' : {'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},}},
#extra_cmd              = {'l2gen': {'OLI' : {'gain':[1.00,1.00,1.00,1.00,1.00,1.00,1.00],'filter_opt':0},
    #                                    'MSI' : {'gain':[1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0],'filter_opt':0}}}
    save_nc                = False #if 'aquaverse' in ac_methods else True
    save_tif               = False #if 'aquaverse' in ac_methods else True
    filter_unprocessed_imagery = False


if   True  and ('MODIS' in datasets[0] or 'VIIRS' in datasets[0] or 'GSL' in datasets[0] or 'SaltonSea_' in datasets[0] or 'MonoLake' in datasets[0] or 'PyramidLake' in datasets[0] or 'terminal_lakes' in datasets[0]):
    overwrite              = False# what does it overwrite - everything - yes, even pikle file
    ac_methods             =['l2gen'] #'l2gen','acolite','polymer','aquaverse'
    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = False
    remove_L1_tile         = False
    fix_projection_Rrs     = False
    plot_products          = True # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    apply_bounding_box     = True # what is this - process only a portion of the image
    search_day_window      = 4650 #0#9000 #9000#3000 #0 if timeseries_or_matchups == 'matchups' else 3000# looks like it is searching for one day range
    max_cloud_cover        = 100#5
    aquaverse_prod_level   = 0
    local_processing       = False  #deploy to SLURM nodes
    save_nc                = True #True 05/29/26
    save_tif               = True
    extra_cmd              = {'l2gen': {'OLCI': AQV_l2gen_requirements,
                                        'OLI' : AQV_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'Rrs_unc_vvv','latitude', 'longitude', 'l2_flags','chlor_a',]},
                                        'MSI' : AQV_l2gen_requirements, #Rrs_l2gen_requirements,#AQV_l2gen_requirements, #Rrs_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'latitude', 'longitude', 'l2_flags',],'maskcloud' : False, 'maskhilt' : False, 'maskstlight' : False},
                                        'OCI' : AQV_l2gen_requirements, #{'l2prod' : [ 'Rrs_nnn', 'rhos_nnn', 'rhot_nnn', 'solz', 'senz', 'sola', 'sena', 'relaz', 'humidity', 'water_vapor', 'latitude', 'longitude', 'l2_flags',]},
                                        },
                            #'acolite' : {'MSI': acolite_planet_requirements,},
                              'acolite' : {'OCI': {'dsf_tile_dimensions':[250,250]},
                                           'OLI':{},},
                            #'acolite' : {'MSI': Mazatlan_acolite_requirements,}, #{'s2_target_res':10}},
                            },

    #scene_id               = "2021099184000"
    job_deploy_delay       = 10 #3 #2

if 'Urias' in datasets[0]:
    remove_scene_folder    = False
    remove_L1_tile         = False
    search_day_window      = 10
    plot_products          = True

if 'OLI_MSI_matchups' in datasets[0]:
    overwrite              = True# what does it overwrite - everything - yes, even pikle file
    ac_methods             = ['aquaverse'] #['aquaverse'] #'l2gen','acolite','polymer','aquaverse'
    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = False
    remove_L1_tile         = False
    fix_projection_Rrs     = False
    plot_products          = True # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    apply_bounding_box     = False # what is this - process only a portion of the image
    search_day_window      = 40 #3000 #0 if timeseries_or_matchups == 'matchups' else 3000# looks like it is searching for one day range
    max_cloud_cover        = 20#5
    aquaverse_prod_level   = 3
    local_processing       = False  #deploy to SLURM nodes
    #extra_cmd              = {'l2gen': {'OLI' : {'gain':[1.00,1.00,1.00,1.00,1.00,1.00,1.00],'filter_opt':0},
    #                                    'MSI' : {'gain':[1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0],'filter_opt':0}}}
    save_nc                = False if 'aquaverse' in ac_methods else True
    save_tif               = False if 'aquaverse' in ac_methods else True
    filter_unprocessed_imagery = False

if  'OLI_test_image_Oyster_farm' in datasets[0] or 'MSI_20210706' in datasets[0]:
    overwrite              = True # what does it overwrite - everything - yes, even pikle file
    ac_methods             =['aquaverse'] #'l2gen','acolite','polymer','aquaverse'
    download_via_aquaverse = False
    timeseries_or_matchups = 'timeseries' #'matchups' # matchups was not working - key error scene id
    remove_scene_folder    = True
    remove_L1_tile         = True
    fix_projection_Rrs     = False
    plot_products          = False # for which AC processor it works
    plot_Rrs               = False
    extract_window         = 1 #3x3
    apply_bounding_box     = True # what is this - process only a portion of the image
    search_day_window      = 0 #0 if timeseries_or_matchups == 'matchups' else 3000# looks like it is searching for one day range
    max_cloud_cover        = 100
    aquaverse_prod_level   = 3
    local_processing       = True  #deploy to SLURM nodes
    #extra_cmd              = {'l2gen': {'OLI' : {'gain':[1.00,1.00,1.00,1.00,1.00,1.00,1.00],'filter_opt':0},
    #                                    'MSI' : {'gain':[1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0],'filter_opt':0}}}

    filter_unprocessed_imagery = False
    #scene_id = '17SQC'
    scene_id = "19TCH"#"LC09_L1TP_012030_20220722_20230406_02_T1"
    #extra_cmd.keys()



#Checks
if 'ctest' in datasets[0]:
    test_pipeline_celery=True

if search_day_window is None  and search_year_range is None and search_minute_window is None:
    search_day_window=0

#if 'aquaverse' not in ac_methods and download_via_aquaverse == True: assert(0)

if plot_Rrs and apply_bounding_box:
    print("Cannot compare aquaverse and apply bounding box")
    assert(0)

if not save_nc: print("Will not save AQV products for timeseries")
if not save_nc and plot_products: print("Will not save AQV downstream products")
if 'polymer' in ac_methods and apply_bounding_box: print("Polymer bounding box functionality is still in progress (especially for OLCI)")
print("Plot products set to: ",plot_products)

if 'OLI' in sensors: 
    print("OLI download rate is limited, we download asynch now")
    job_deploy_delay = 10
if 'OLCI' in sensors:
    print("OLCI download rate is limited (via Copernicus), forcing 40 seconds between downloads")
    job_deploy_delay = 40
if ('AERONET' in datasets[0] or 'Ben_LST' in datasets[0] or 'Ben_Aeronet' in datasets[0]  or 'PC_1_Akash_'  in datasets[0] or 'WATERHYPERNETS'  in datasets[0]) and ('MSI' in sensors or 'OLI' in sensors):
    print('Excluding inner 3x3')
    exclude_window  = 1 #3x3
    extract_window  = 2 ##5x5

if 'aquaverse' in ac_methods and 'OLI' not in sensors and 'MSI' not in sensors: assert(0)

if 'aquaverse' in ac_methods and 'MSI' in sensors: print('MSI Images before ~June 15 2017 will not successfully process with Aquaverse')
