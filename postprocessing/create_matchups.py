# -*- coding: utf-8 -*-
"""
File Name:      create_matchup_datasets_from_sources.py
Description:    This code file will be used to combine matchup Rrs from FWS groups matchup pipeline and in situ Chla
                measurements


Date Created:   October 29th, 2024
"""
__author__ = "arunsaranath"

import numpy as np
import pandas as pd
import re
from tqdm import tqdm
from pathlib import Path
import warnings, datetime
from datetime import timedelta
warnings.filterwarnings("ignore")
from extract_time_OLI import find_scene_time

# Define a function to calculate Haversine distance
def haversine(lat1, lon1, lat2, lon2):
    # Radius of the Earth in kilometers
    R = 6371.0

    # Convert degrees to radians
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])

    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    distance = R * c
    return distance

def create_matchup_datasets_from_sources(in_situ_source,satellite_retrievals_source,sensor, output_name=None,distance_lim_km=1,days_difference=1,dataset='',parsed_loc=''):
    """
    This function will be used to matchup the satellite rrs with the in situ measurements to create a satellite matchup
    datasets which can be used for analysis.

    :param in_situ_source: [string]
    A file location where the in situ measurements are available. This function assumes that the file is delimited and contains
    columns corresponding to the insitu latitude and longitude.


    :param satellite_retrievals_source: [string]
    A file location where the satellite Rrs are available. This function assumes that the file is delimited and contains
    columns corresponding to the insitu latitude and longitude.

    :param sensor: string (Default: OLCI)
    The sensor which we are using at this point

    :param output_name: string (Default: parsed_matchups_{sensor}.csv)
    :return:
    """

    '------------------------------------------------------------------------------------------------------------------'
    'PREVIOUS MSI MATCHUPS'
    '------------------------------------------------------------------------------------------------------------------'
    "The available in situ measurement locations are"
    msi_ins_loc = in_situ_source 
    "Read the existing insitu measurements into a pandas dateframe"
    msi_df = pd.read_csv(msi_ins_loc)
    "The available in situ measurement locations are"
    'Include a column with only the date, rather than datetime'
    msi_df['ins_date'] = pd.to_datetime(msi_df['date']).dt.date
    if 'Aeronet' in dataset or  'WATERHYPERNET' in dataset: msi_df['ins_date'] = pd.to_datetime(msi_df['date']+'T'+msi_df['time'])
    
    stations_dict = { 'lat' : {'SS0003' :   33.258889, 'SS0002' :   33.342028,'SS0001' :   33.342028},
                      'lon' : {'SS0003' : -115.737389, 'SS0002' : -115.837278,'SS0001' : -115.837278},
                    }
    #load in situ CSV lat/lons and assign them
    in_situ_lat_lon = pd.read_csv(parsed_loc)

    for row in in_situ_lat_lon.iterrows():
        #print(stations_dict)
        stations_dict['lat'].update( {row[1]['uid']:float(row[1]['lat'])})
        stations_dict['lon'].update( {row[1]['uid']:float(row[1]['lon'])})

    if 'lat' not in msi_df.keys():
        msi_df['lat']=[np.nan] * len(msi_df)
    if 'lon' not in msi_df.keys():
        msi_df['lon']=[np.nan] * len(msi_df)
    if 'station' in msi_df.keys():
        msi_df.loc[msi_df['lat'].isnull(), 'lat'] = msi_df['station'].map(stations_dict['lat'])[msi_df['lat'].isnull()] #stations_dict[df['station']][0]
        msi_df.loc[msi_df['lon'].isnull(), 'lon'] = msi_df['station'].map(stations_dict['lon'])[msi_df['lon'].isnull()] 

    'Sort by latitude for better visualization'
    msi_df = msi_df.sort_values(by='lat')


    '------------------------------------------------------------------------------------------------------------------'
    'RRS spectra for this specific location'
    '------------------------------------------------------------------------------------------------------------------'
    rrs_df = pd.read_csv(satellite_retrievals_source)
    "Find columns containing 'Rrs'"
    cols_with_rrs = [col for col in rrs_df.columns if 'Rrs(' in col or 'Rrs_' in col ]
    AQV_prods     = [key for key in rrs_df.columns  if 'AQV' in key and 'valid' not in key]
    if not len(AQV_prods):
         AQV_prods = [key for key in ['chla','tss','secchi']  if key in rrs_df.columns]
    if not cols_with_rrs:
        cols_with_rw= [col for col in rrs_df.columns if re.match(r'^Rw\d+$', col)]
        rrs_df = rrs_df[rrs_df[cols_with_rw].isna().mean(axis=1) <= 0.5]

        cols_with_rrs = []
        for item in cols_with_rw:
            key = item.replace('Rw', 'Rrs(') + ')'
            rrs_df[key] = rrs_df[item] / np.pi
            cols_with_rrs += [key]
    else:
        'Drop the rows where the Rrs values are mostly Nan'
        #rrs_df = rrs_df[rrs_df[cols_with_rrs].isna().mean(axis=1) <= 0.5]
        print()

    'Include a column with only the date, rather than datetime'
    #rrs_df['insitu_datetime'] = pd.to_datetime(rrs_df['scene_id'].str[16:30])
    #from .utils import extract_datetime
    #extract_datetime(available_filenames,sensor=sensor)
    start_stop_format = {'OLCI': [16,30,'%Y%m%dT%H%M%S'],
                         'MSI' : [11,25,'%Y%m%dT%H%M%S'],
                         'MOD' : [1,14,'%Y%j%H%M%S'],
                         'VI'  : [0,14,'%Y%m%dT%H%M%S'],
                         'OCI' : [9,23,'%Y%m%dT%H%M%S'],
                         'EMIT': [17,31,'%Y%m%dT%H%M%S'],
                         'OLI' : [17,25,'%Y%m%d'],
                         'SD'  : [0,14,'%Y%m%d%H%M%S'],
                         }
    start,stop,format_ = start_stop_format[sensor] 
    if sensor == 'VI':
        rrs_df['scene_id'] = rrs_df['scene_id'].str.split('.', expand=True)[1]
    if sensor == 'SD':
        rrs_df['scene_id'] = rrs_df['scene_id'].str.replace(r'[._]', '', regex=True) #.str.replace('.','').replace('_','')
    if sensor == "OLI":
        OLI_scene_times = [find_scene_time(i) for i in rrs_df['scene_id'].values]
        rrs_df['scene_dt'] = [f"{row}T{val}" for row, val in zip(rrs_df['scene_id'].str[start:stop], OLI_scene_times)]
        print(rrs_df['scene_id'])
        rrs_df['scene_datetime'] = pd.to_datetime(rrs_df['scene_dt'], format='%Y%m%dT%H:%M:%S')
        print("OLI time is: ",rrs_df['scene_datetime']," for ", rrs_df['scene_id'])
    else:
        rrs_df['scene_datetime'] = pd.to_datetime(rrs_df['scene_id'].str[start:stop], format=format_)
    #if sensor == 'OLI': rrs_df['scene_datetime'] = pd.to_datetime(rrs_df['scene_id'].str[start:stop], format=format_) + timedelta(hours=14)
    rrs_df['insitu_date'] = rrs_df['scene_datetime'].dt.date
    if 'Aeronet' in dataset or 'WATERHYPERNET' in dataset: rrs_df['insitu_date'] = rrs_df['scene_datetime'] 
    if 'window_lat' not in rrs_df.columns:
        k1 = 'lat' #'latitude'
        k2 = 'lon' #'longitude'
    else:
        k1 = 'window_lat'
        k2 = 'window_lon'


    'Create a dataframe to hold the final matchups'
    col_names  = ['Samp ID', 'rrs_lat', 'rrs_lon', 'Distance'] + cols_with_rrs + ['ins_chl', 'ins_tss']
    match_df = pd.DataFrame(columns=col_names)
    samp_id = 1
    miss_ctr = 0

    'Iterate over available rows'
    for index, row in tqdm(rrs_df.iterrows()):
        'Find the in situ measurements on this date'
        #formula = abs(msi_df['ins_date'] - row['insitu_date']) < datetime.timedelta(days=days_difference)
        msi_loc_date_df = msi_df[abs(msi_df['ins_date'] - row['insitu_date']) < datetime.timedelta(days=days_difference)]

        'Set a variable to hold the distance between the in situ measurement and the matchup measurement from the two' \
        'sources'
        distance = np.inf
        if msi_loc_date_df.size != 0:
            'Find the distance between in situ measurements and the rrs locations'
            msi_loc_date_df['distance'] = msi_loc_date_df.apply(
                lambda ch_row: haversine(row[k1], row[k2], ch_row['lat'], ch_row['lon']), axis=1)
            'Reset indicies to enable search'
            msi_loc_date_df = msi_loc_date_df.reset_index(drop=True)
            'Track lowest distance from this set'
            distance = msi_loc_date_df['distance'].min()

            'Select the closest measurement from either source'
            if not np.isnan(msi_loc_date_df['distance'].idxmin(skipna=True)):
                chosen_insitu_row = msi_loc_date_df.loc[msi_loc_date_df['distance'].idxmin()]
            else:
                continue



        'Add this to the matchup data'
        if distance<= distance_lim_km:
            'Get the Chla and TSS values from that location'
            samp_chla = chosen_insitu_row['chla'] if 'chla' in chosen_insitu_row.keys() else np.nan
            samp_tss  = chosen_insitu_row['tss'] if 'tss' in chosen_insitu_row.keys() else np.nan
            samp_pc   = chosen_insitu_row['pc']  if 'pc'  in chosen_insitu_row.keys() else np.nan
            ins_uid   = chosen_insitu_row['uid'] if 'uid'  in chosen_insitu_row.keys() else np.nan
            'Get the Rrs from rrs_df'
            samp_rrs = row[cols_with_rrs]
            samp_AQV = row[AQV_prods]
            'Create the new row'
            new_row = {
                'Samp ID': row['uid'],
                'rrs_lat': row[k1],
                'rrs_lon': row[k2],
                'insitu_lat': chosen_insitu_row['lat'],
                'insitu_lon': chosen_insitu_row['lon'],
                'Ins Date': pd.to_datetime(chosen_insitu_row['ins_date']),
                'Rrs Date': row['scene_datetime'],
                'ins_chl': samp_chla,
                'ins_tss': samp_tss,
                'ins_pc': samp_pc if samp_pc != 0 else 0.1,
                'ins_uid': ins_uid,
                'Distance': distance,
                'scene_ID':row['scene_id'],
            }

            'Add rrs to dictionary'
            for item in cols_with_rrs:
                new_row[item] = samp_rrs[item]
            for product in AQV_prods:
                new_row[product] = samp_AQV[product]
            
            'Add Rrs from insitu, if available'
            cols_Rrs_insitu = [i for i in chosen_insitu_row.keys() if ('Lwn_f/Q' in i or 'Rrs_' in i) and 'Empty' not in i]
            
            for item in cols_Rrs_insitu:
                new_row[item] = chosen_insitu_row[item]


            match_df = pd.concat([match_df, pd.DataFrame([new_row])], ignore_index=True)

        else:
            miss_ctr += 1


        samp_id += 1


    'If an output name is provided save the file'
    if output_name != None:
        match_df.to_csv(output_name, index=False)
    print("input in situ has: ", len(msi_df), 'measurements')
    print("output df has: ", len(rrs_df),'retrievals')
    print("matchup df has: ", len(match_df), 'samples')
    return match_df

def create_matchups(dataset='PC_1_Aeronet',sensor="SD",ac_proc= "acolite",days_difference=1):
    "Create the matchup dataset"
    #dataset      = 'PC_1_Aeronet' #MAJO_French_WI' # #Akash_MSI_matchups_V4'  #'PC_1_Aeronet_PVST' #'PC_1_COLOMBIA_MAJO' # 'PC_1_COLOMBIA_MAJO' # 'PC_1_Kiffney_100826' #'PC_1_WATERHYPERNETS_Coarse' #'PC_1_Ben_LST_Full' #'PC_1_Akash_OLI_matchups_V4'  #'PC_1_Ben_LST_Full' #'PC_1_Akash_OLI_matchups_V3' #'PC_1_Akash_OLI_matchups_V3' #'PC_1_Ben_Aeronet' #Akash_OLI_matchups_V3' #'PC_1_Akash_OLI_matchups_V2' #Aeronet #"GSL_1999_2025" #"PC_1_Chintan_matchups" #"PC_1_REMARCO"#"PC_1_Chintan_matchups" # "SaltonSea_1999_2025" #"SaltonSea_1999_2022" #'PC_1_MS_SouthAfricanDams'
    #sensor       = "SD" #"MOD"
   # ac_proc      = "acolite" #"isofit"
    #days_difference = 1
    sat_name_dict= {'MOD':'MODIS','VI':'VIIRS','OLCI':'OLCI',"OCI":"OCI", "MSI":"MSI","EMIT":"EMIT",'OLI':'OLI','SD':'SuperDove'}
    sat_name     = sat_name_dict[sensor]

    AERONET_BOOL = False
    GLORIA_BOOL  = False
    WATERHYPERNETS_BOOL=False

    if  dataset == 'PC_1_Ben_Aeronet_lucinda' or dataset == "PC_1_AeronetFlagged" or dataset == 'PC_1_Ben_LST_Aeronet_AQ'  or dataset == 'PC_1_Aeronet_PVST' or   dataset == 'PC_1_Aeronet'or dataset == 'PC_1_Ben_Aeronet' or dataset == 'PC_1_Ben_LST_Full' or dataset == 'PC_1_Akash_MSI_matchups_V3' or dataset == 'PC_1_Akash_OLI_matchups_V3': # or dataset == 'PC_1_Akash_MSI_matchups_V4': # or dataset == 'PC_1_Akash_OLI_matchups_V4': 
        AERONET_BOOL=True
        print('processing AERONET')
        in_situ_loc  = "/tis/m2cross/scratch/f003/roshea/AERONET/combined_AERONET_sites_06_11_26.csv"
        days_difference = 3/24 #

    if  dataset == 'PC_1_Ben_LST_Inland' or dataset == 'PC_1_Akash_OLI_matchups_V4':
        GLORIA_BOOL = True
        print('processing GLORIA')
        in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/Gloria_Rrs_and_Meta.csv"
        days_difference = 3/24
    if  dataset == 'PC_1_WATERHYPERNETS' or dataset ==  'PC_1_WATERHYPERNETS_Coarse':
        AERONET_BOOL = True
        WATERHYPERNETS_BOOL=True
        print('processing WATERHYPERNETs')
        in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/WATERHYPERNETS/interpolated_WATERHYPERNETS_data_PANTHER_and_HYPSTAR.csv" #"/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/WATERHYPERNETS/interpolated_WATERHYPERNETS_data_P_col.csv"
        
        days_difference = 3/24

    'Mono Lake'

    if dataset == 'PC_1_MAJO_French_WI': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/PC_1_MAJO_French_WI.csv"

    if dataset == 'PC_1_Kiffney' or dataset == 'PC_1_Kiffney_100826': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/lowerDRE_full_05_01.csv"
   
    if dataset == 'PC_1_Mueller': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/Mueller.csv"

    if dataset == 'PC_1_SSEA': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/SSEA_Chlorophyll_1973-2025.csv"

    if dataset == 'MonoLake_1999_2025': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/terminalLakes_25.csv"

    if dataset == 'SaltonSea_1999_2025': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/combined_Salton_Sea_BOR_Spaulding_2.csv"
    
    if dataset == 'GSL_1999_2025': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/gsl_usgs_utahdeq00_22_formatted.csv"

    if dataset == 'PC_1_Chintan_matchups': in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/Maniyar_UGA-2024-2025_FieldData_forRyan_v4-06252026.csv" #Maniyar_UGA-2024-2025_FieldData_forRyan_v1-04162026.csv #in_situ_loc  = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/Chintan_field_data_with_Chla_forRyan_renamed.csv"

    if dataset == 'PC_1_REMARCO': in_situ_loc = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/REMARCO_Joan.csv"

    if dataset == 'PC_1_COLOMBIA_MAJO': in_situ_loc = "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/MAJO_COLOMBIA.csv"

    if dataset == 'PC_1_Clear_Lake':  "/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/Insitu/ClearLake_Samantha_Sharp.csv"
    
    satellite_retrievals_loc   = f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Gathered/{dataset}/{sensor}/{ac_proc}/{dataset}_{sensor}_{ac_proc}_Matchups.csv'
    #src_loc  = f"D:\\Matchup_data\\Sat_sources\\{sensor}\\PC_2_DA_matchups_{sensor}_{ac_proc}.csv"
    op_loc       = f"/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/matchups/parsed_matchups_{dataset}_{sensor}_{ac_proc}.csv"
    parsed_loc  = f"/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Insitu/{dataset}/parsed.csv"
    if not Path(op_loc).exists():
        match_df = create_matchup_datasets_from_sources(in_situ_loc, satellite_retrievals_loc, sensor, output_name=op_loc,days_difference=days_difference,dataset=dataset,parsed_loc=parsed_loc)
    else:
        match_df = pd.read_csv(op_loc)
        print('Using pre-generated matchups')
    'Plot scatterplots'


    from   MDN                        import create_scatterplots_trueVsPred,performance
    import re
    import matplotlib.pyplot as plt
    from resample.resample import resample_Rrs


    def sort_wvls(match_df,key1,key2):
        rrs_cols            = match_df.filter(regex=key1).columns
        sorted_cols         = sorted(rrs_cols, key=lambda x: int(re.search(key2, x).group(1)))
        df_sorted_sat_Rrs   = match_df[sorted_cols]
        sorted_wvl_sat_Rrs  = [int(re.search(key2, col).group(1)) for col in sorted_cols]
        return df_sorted_sat_Rrs, sorted_wvl_sat_Rrs
    print(AERONET_BOOL,GLORIA_BOOL)

    if AERONET_BOOL or GLORIA_BOOL:
        #pull and plot Rrs and Lwn
        #rrs_cols            = match_df.filter(regex=r'^Rrs\(\d+\)$').columns
        #sorted_cols         = sorted(rrs_cols, key=lambda x: int(re.search(r'\((\d+)\)', x).group(1)))
        #df_sorted_sat_Rrs   = match_df[sorted_cols]
        #sorted_wvl_sat_Rrs  = [int(re.search(r'\((\d+)\)', col).group(1)) for col in sorted_cols]
        df_sorted_sat_Rrs, sorted_wvl_sat_Rrs = sort_wvls(match_df,r'^Rrs\(\d+\)$',r'\((\d+)\)')
        #
        print(sorted_wvl_sat_Rrs)
        if sensor in ['MSI'] or (sensor in ['OLI'] and ac_proc in ['acolite']):

            align_wavelengths_dict = {'MSI': 
                                            {
                                             'l2gen':   {443:442,560:559,740:739,783:780,865:864,945:943,1613:1611,2200:2184},
                                             'acolite': {443:442,560:559,740:739,783:780,865:864,1614:1610,2202:2186},
                                             'ocsmart': {443:442,560:559,740:739,},
                                             'polymer': {},
                                             'aquaverse':{}},

                                      'OLI':
                                            {
                                             'l2gen':   {443:442,560:559,740:739,783:780,865:864,945:943,1613:1611,2200:2184},
                                             'acolite': {483:482,594:592,655:654,1609:1608},
                                             'ocsmart': {443:442,560:559,740:739,},
                                             
                                             },
                                    }

            for base_wvl in align_wavelengths_dict[sensor][ac_proc].keys():
                if f'Rrs({base_wvl})' in  df_sorted_sat_Rrs.keys():
                    matching_wvl = align_wavelengths_dict[sensor][ac_proc][base_wvl]
                    if f'Rrs({matching_wvl})' in df_sorted_sat_Rrs.keys():
                        df_sorted_sat_Rrs[f'Rrs({base_wvl})'] = df_sorted_sat_Rrs[f'Rrs({base_wvl})'].fillna(df_sorted_sat_Rrs[f'Rrs({matching_wvl})'])
                        df_sorted_sat_Rrs.drop(columns=f'Rrs({matching_wvl})',inplace=True)
            sorted_wvl_sat_Rrs = [int(re.search(r'\((\d+)\)', col).group(1)) for col in df_sorted_sat_Rrs.columns] # df_sorted_sat_Rrs.columns

        
        if not GLORIA_BOOL and not WATERHYPERNETS_BOOL:
            df_sorted_ins_Rrs, sorted_wvl_ins_Rrs     = sort_wvls(match_df,r'^Lwn_f/Q\[\d+nm\]$',r'\[(\d+)nm\]')
            df_sorted_ins_Rrs[df_sorted_ins_Rrs==-999]= np.nan
        
            sorted_wvl_sat_Rrs                        = np.array(sorted_wvl_sat_Rrs)[ ~np.isnan(df_sorted_sat_Rrs.values).all(axis=0)]
            df_sorted_sat_Rrs                         = df_sorted_sat_Rrs.values[:, ~np.isnan(df_sorted_sat_Rrs.values).all(axis=0)]
        
            #df_sorted_sat_Rrs                         = np.apply_along_axis( lambda row: np.interp(range(382,801), sorted_wvl_sat_Rrs, row), axis=1, arr=df_sorted_sat_Rrs)
            #sorted_wvl_sat_Rrs                        = np.array([i for i in range(382,801)])
            if sensor in ['HICO','EMIT','PACE']:
                print("Hyperspectral sensor, resampling to AERONET-OC bands")
                resampled_sat_Rrs, wvls_sat_resampled     = resample_Rrs(np.array(df_sorted_sat_Rrs), np.array(sorted_wvl_sat_Rrs), sensor="AER")
            else:
                resampled_sat_Rrs, wvls_sat_resampled = (df_sorted_sat_Rrs, sorted_wvl_sat_Rrs)
        
            thuiller_f0                               = pd.read_csv('/tis/m2cross/scratch/f003/roshea/AERONET/f0_Thullier_1nm.txt',skiprows=13,header=None,delimiter=' ')
            thuiller_f0_wvl                           = thuiller_f0.values[:,0]
            thuiller_f0_irrad                         = thuiller_f0.values[:,1]
            thuiller_Aeronet                          = np.interp(sorted_wvl_ins_Rrs, thuiller_f0_wvl,thuiller_f0_irrad)
            df_sorted_ins_Rrs                         = df_sorted_ins_Rrs/thuiller_Aeronet
        else:
            df_sorted_ins_Rrs, sorted_wvl_ins_Rrs     = sort_wvls(match_df, r'^Rrs_\d+$', r'_(\d+)')
            sorted_wvl_sat_Rrs                        = np.array(sorted_wvl_sat_Rrs)[ ~np.isnan(df_sorted_sat_Rrs.values).all(axis=0)]
            df_sorted_sat_Rrs                         = df_sorted_sat_Rrs.values[:, ~np.isnan(df_sorted_sat_Rrs.values).all(axis=0)]
            resampled_sat_Rrs, wvls_sat_resampled     = (df_sorted_sat_Rrs, sorted_wvl_sat_Rrs)

        from resample_aeronet import resample_AERONET_sensor
        if sensor not in  ['HICO','EMIT','PACE','OCI']:
            print("Multispectral sensor, resampling AERONET-OC to closest sensor bands")
            df_sorted_ins_Rrs,sorted_wvl_ins_Rrs         = resample_AERONET_sensor(df_sorted_ins_Rrs,sensor,sensor_WAVELENGTHS=sorted_wvl_sat_Rrs)
            #sorted_wvl_ins_Rrs = sorted_wvl_sat_Rrs

        'Add all variable to match_df, so we only have to load and plot the future one'
        df_AER = pd.DataFrame(df_sorted_ins_Rrs.values, columns=[f'AER_Rrs_{wavelength}'                for wavelength in sorted_wvl_ins_Rrs])
        df_SAT = pd.DataFrame(df_sorted_sat_Rrs, columns=[f'{sensor}_{ac_proc}_Rrs_{wavelength}' for wavelength in sorted_wvl_sat_Rrs])
        df_SAT_AER = pd.DataFrame(resampled_sat_Rrs, columns=[f'{sensor}_{ac_proc}_Rrs_AER_{wavelength}' for wavelength in wvls_sat_resampled])


        df_combined = pd.concat([match_df, df_AER,df_SAT,df_SAT_AER], axis=1)
        df_combined.to_csv(f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/matchups/parsed_matchups_{dataset}_{sensor}_{ac_proc}_AER.csv')
        if False:
            for i,_ in enumerate(df_sorted_ins_Rrs.iterrows()):
                date_ins = match_df['Ins Date'].values[i]
                date_sat = match_df['Rrs Date'].values[i]
                ins_lat  = match_df['insitu_lat'].values[i]
                ins_lon  = match_df['insitu_lon'].values[i]


                Rrs_ins = df_sorted_ins_Rrs.values[i,:]
                Rrs_ins[Rrs_ins==-999] = np.nan
                Rrs_sat = df_sorted_sat_Rrs[i,:]
                Rrs_sat_AER = resampled_sat_Rrs[i,:]
                plt.figure()
                plt.plot(sorted_wvl_sat_Rrs,Rrs_sat,'r',label=f'{sensor} {ac_proc}')
                plt.scatter(sorted_wvl_ins_Rrs,Rrs_ins,c='k',label='AERONET')
                plt.scatter(wvls_sat_resampled,Rrs_sat_AER,c='xkcd:orange',label=f'{sensor} {ac_proc} AER')
                plt.legend()
                plt.title(f'{date_ins} \n  {date_sat} \n {ins_lat} {ins_lon} \n {sensor} {ac_proc}')
                plt.xlim(380,750)
                plt.ylim(0,0.04)
                plt.xlabel('Wavelength [nm]')
                plt.ylabel('Rrs [1/sr]')
                plt.grid()
                plt.tight_layout()
                plt.savefig(f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Plots/{dataset}/{date_ins}_{dataset}_{sensor}_{ac_proc}_matchup_scatterplot_Rrs_{i}.png',dpi=600)
                plt.close()

        print('AERONET')

    #remove 0 estimates
    #match_df    = match_df[~(match_df['AQV_chl'] == 0)]
    #insitu_data = match_df['ins_chl'].values.reshape(-1,1)
    #remote_data = match_df['AQV_chl'].values.reshape(-1,1)
    #difference  = np.abs(remote_data - insitu_data) #100*np.abs(remote_data - insitu_data)/insitu_data 
    #upper_bound = match_df['AQV_chl_uncert_upper'].values.reshape(-1,1) - match_df['AQV_chl_uncert_lower'].values.reshape(-1,1) #100*(match_df['AQV_chl_uncert_upper'].values.reshape(-1,1) - match_df['AQV_chl_uncert_lower'].values.reshape(-1,1))/remote_data 

    short_names_dict = {'chl': r'Chlorophyll-a [$mg~m^{-3}$]',
                        'pc': r'Phycocyanin [$mg~m^{-3}$]',
                        'tss': r'Total Suspended Solids [$g~m^{-3}$]',}
    #inp_str = []
    if ac_proc not in ['aquaverse']:
        for key in ['chl','tss']:#,'pc']: #'pc'
            print(key)
            if 'Aeronet' in dataset: continue
            inp_str = []
            match_df    = match_df[~(match_df[f'AQV_{key}'] == 0)] if ac_proc not in ['aquaverse'] else match_df[~(match_df[f'chla'] == 0)]
            insitu_data = match_df[f'ins_{key}'].values.reshape(-1,1)
            remote_data = match_df[f'AQV_{key}'].values.reshape(-1,1) if ac_proc not in ['aquaverse'] else match_df[f'chla'].values.reshape(-1,1)
            difference  = np.abs(remote_data - insitu_data) #100*np.abs(remote_data - insitu_data)/insitu_data
            upper_bound = match_df[f'AQV_{key}_uncert_upper'].values.reshape(-1,1) - match_df[f'AQV_{key}_uncert_lower'].values.reshape(-1,1) if ac_proc not in ['aquaverse'] else remote_data+1
            in_unc_bounds_bool  = np.logical_and(insitu_data>match_df[f'AQV_{key}_uncert_lower'].values.reshape(-1,1), insitu_data< match_df[f'AQV_{key}_uncert_upper'].values.reshape(-1,1))  if ac_proc not in ['aquaverse'] else   np.logical_and(insitu_data>match_df[f'AQV_{key}_uncert_lower'].values.reshape(-1,1), insitu_data< match_df[f'AQV_{key}_uncert_upper'].values.reshape(-1,1)) 


            percent_within_bounds = 0 #round(float(100*sum(in_unc_bounds_bool)/len(in_unc_bounds_bool)),1)

            str1 = (performance(f'', insitu_data, remote_data).replace('|', ''))
            inp_str += [str1.replace('   ', '\n')]
            inp_str[0] = inp_str[0] + f'\nPWUB:  {percent_within_bounds}'

            out = create_scatterplots_trueVsPred(insitu_data, remote_data, short_name=[short_names_dict[key]],
                               x_label=['In Situ Measurements'], y_label=[f'Satellite ({sat_name}) Retrievals'],  inplot_str=inp_str,
                               title="", maxv_b=[3], minv_b=[-1], ipython_mode=False,unc_lower = np.squeeze(match_df[f'AQV_{key}_uncert_lower'].values.reshape(-1,1)), unc_upper =  np.squeeze(match_df[f'AQV_{key}_uncert_upper'].values.reshape(-1,1)))
    
    
            file_name = f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Plots/{dataset}/{dataset}_{sensor}_{ac_proc}_matchup_scatterplot_{key}.png'
            print("Saving: ",file_name)
            out.savefig(file_name,dpi=600)
    else:
        for key in ['chl']:
            print(key,match_df.keys())
            if ac_proc in ['aquaverse']: match_df[f'AQV_chl'] = match_df[f'chla']
            if ac_proc in ['aquaverse']: match_df[f'AQV_tss'] = match_df[f'tss']
            if ac_proc in ['aquaverse']: match_df[f'AQV_secchi'] = match_df[f'secchi']
            if 'Aeronet' in dataset: continue
            inp_str = []
            match_df    = match_df[~(match_df[f'AQV_chl'] == 0)]
            match_df    = match_df[~(match_df[f'AQV_chl'] == -32767)]

            insitu_data = match_df[f'ins_chl'].values.reshape(-1,1)
            remote_data = match_df[f'AQV_chl'].values.reshape(-1,1)
            difference  = np.abs(remote_data - insitu_data) #100*np.abs(remote_data - insitu_data)/insitu_data

            percent_within_bounds = 0

            str1 = (performance(f'', insitu_data, remote_data).replace('|', ''))
            inp_str += [str1.replace('   ', '\n')]
            inp_str[0] = inp_str[0] + f'\nPWUB:  {percent_within_bounds}'

            out = create_scatterplots_trueVsPred(insitu_data, remote_data, short_name=[short_names_dict[key]],
                               x_label=['In Situ Measurements'], y_label=[f'Satellite ({sat_name}) Retrievals'],  inplot_str=inp_str,
                               title="", maxv_b=[3], minv_b=[-1], ipython_mode=False,)


            file_name = f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Plots/{dataset}/{dataset}_{sensor}_{ac_proc}_matchup_scatterplot_{key}.png'
            print("Saving: ",file_name)
            out.savefig(file_name,dpi=600)
    
    #inp_str = []
    #for key in ['chl']:
    #    str1 = (performance(f'', upper_bound,difference).replace('|', ''))
    #    inp_str += [str1.replace('   ', '\n')]
    #out = create_scatterplots_trueVsPred(upper_bound,difference, short_name=[r'Chlorophyll-a Uncertainty [$mg~m^{-3}$]'],
    #                           x_label=['Uncertainty (Upper - lower)'], y_label=['abs(Remote - insitu)'],  inplot_str=inp_str,
    #                           title="MDN prediction performance", maxv_b=[3], minv_b=[-1], ipython_mode=False)

    #out.savefig(f'/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Plots/{dataset}/{dataset}_{sensor}_{ac_proc}_matchup_scatterplot_uncertainty.png',dpi=600)
if __name__ == "__main__":
    create_matchups(dataset='PC_1_Aeronet',sensor="SD",ac_proc= "acolite",days_difference=1)

