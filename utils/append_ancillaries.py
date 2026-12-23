import os
import shutil
import numpy as np
import netCDF4 as nc
from datetime import datetime as dt
from datetime import timedelta
import psycopg2
from pyhdf.SD import SD, SDC
from scipy.ndimage import zoom
from osgeo import gdal, osr
from pathlib import Path
import re

database                = 'prod'
os.environ['GDAL_DATA'] = '/usr/share/gdal/'
os.environ['PROJ_LIB']  = '/usr/share/proj/'

def find_nearest_index(array, value):
    array = np.asarray(array).astype(float)
    idx = (np.abs(array - value)).argmin()
    return idx

def barometric_scale(sea_level_pressure, altitude_array):
    """
    Computes surface pressure across a 2D grid.
    Both sea_level_pressure and altitude_array must be 2D numpy arrays of the same shape.
    """
    temp_ref   = 293     #K
    grav_accel = 9.81    #m/s^2
    mol_mass   = 0.02896 #kg/mol
    R_gas      = 8.3145  #J/(mol*K)

    try:
        pressure = sea_level_pressure * np.exp( (-1*grav_accel*mol_mass*altitude_array) / (R_gas*temp_ref) )
    except Exception as e:
        print("Error scaling pressure.")
        raise e

    return pressure

# -------------------------------------------------------------------------
# SENSOR-SPECIFIC READERS
# -------------------------------------------------------------------------
def read_emit_nc(file_path):
    """Reads EMIT NetCDF for lat/lon grid, elevation, and timestamp."""
    print(f"Reading EMIT file: {file_path}")
    ds = nc.Dataset(file_path, 'r')
    
    if 'location' in ds.groups:
        lat  = ds.groups['location'].variables['lat'][:]
        lon  = ds.groups['location'].variables['lon'][:]
        elev = ds.groups['location'].variables['elev'][:]
    else:
        lat  = ds.variables['lat'][:]
        lon  = ds.variables['lon'][:]
        try:
            elev = ds.variables['elev'][:]
        except:
            print("Elevation not found. Defaulting to 0.")
            elev = np.zeros_like(lat)
            
    ds.close()

    obs_datetime = None
    basename = os.path.basename(file_path)
    
    # 1. Try to extract from the EMIT filename
    try:
        dt_str = basename.split('/')[-1].split('_')[4]
        obs_datetime = dt.strptime(dt_str, "%Y%m%dT%H%M%S")
    except IndexError:
        pass
        
    # 2. Fallback: Search the file path after 'SD' or 'EMIT'
    if obs_datetime is None:
        parts = str(file_path).split(os.sep)
        for i, part in enumerate(parts):
            if part.upper() in ["SD", "EMIT"]:
                # Search subsequent path components for YYYYMMDD_HHMMSS or YYYYMMDDTHHMMSS
                for sub_part in parts[i+1:]:
                    match = re.search(r'(20\d{6})[T_](\d{6})', sub_part)
                    if match:
                        obs_datetime = dt.strptime(f"{match.group(1)}{match.group(2)}", "%Y%m%d%H%M%S")
                        break
            if obs_datetime:
                break

    if obs_datetime is None:
        print("Warning: Could not parse datetime from EMIT filename or path. Defaulting to now.")
        obs_datetime = dt.now()
        
    return lat, lon, elev, obs_datetime


def read_superdove_tif(file_path):
    """Reads Superdove GeoTIFF to compute lat/lon grid, and timestamp."""
    print(f"Reading Superdove file: {file_path}")
    ds = gdal.Open(file_path)
    if ds is None:
        raise Exception(f"Failed to open {file_path} with GDAL.")

    width = ds.RasterXSize
    height = ds.RasterYSize
    gt = ds.GetGeoTransform()

    # Create pixel coordinate grid
    x = np.arange(width) * gt[1] + gt[0] + gt[1]/2.0
    y = np.arange(height) * gt[5] + gt[3] + gt[5]/2.0
    xv, yv = np.meshgrid(x, y)

    # Handle projections to get EPSG:4326 Lat/Lon
    srs = osr.SpatialReference(wkt=ds.GetProjection())
    if srs.IsGeographic():
        lat, lon = yv, xv
    else:
        srs_latlon = srs.CloneGeogCS()
        ct = osr.CoordinateTransformation(srs, srs_latlon)
        # Transform the pixel coordinates
        points = np.column_stack([xv.ravel(), yv.ravel()])
        transformed = np.array(ct.TransformPoints(points))
        lon = transformed[:, 0].reshape((height, width))
        lat = transformed[:, 1].reshape((height, width))

    # Superdove lacks native DEM, default elevation to 0
    elev = np.zeros_like(lat)

    obs_datetime = None
    basename = os.path.basename(file_path)
    
    # 1. Try to extract from standard Planet filename
    try:
        parts = basename.split('_')
        dt_str = f"{parts[0]}_{parts[1]}"
        obs_datetime = dt.strptime(dt_str, "%Y%m%d_%H%M%S")
    except Exception:
        pass
        
    # 2. Fallback: Search the file path after 'SD' or 'EMIT'
    if obs_datetime is None:
        parts = str(file_path).split(os.sep)
        for i, part in enumerate(parts):
            if part.upper() in ["SD", "EMIT"]:
                for sub_part in parts[i+1:]:
                    match = re.search(r'(20\d{6})[T_](\d{6})', sub_part)
                    if match:
                        obs_datetime = dt.strptime(f"{match.group(1)}{match.group(2)}", "%Y%m%d%H%M%S")
                        break
            if obs_datetime:
                break

    if obs_datetime is None:
        print("Warning: Could not parse datetime from Superdove filename or path. Defaulting to now.")
        obs_datetime = dt.now()
        
    return lat, lon, elev, obs_datetime


def read_acolite_nc(file_path):
    """Reads ACOLITE NetCDF for lat/lon grid, and timestamp."""
    print(f"Reading ACOLITE file: {file_path}")
    ds = nc.Dataset(file_path, 'r')
    
    # ACOLITE typically stores lat/lon at the root level
    lat = ds.variables['lat'][:]
    lon = ds.variables['lon'][:]
    
    # Elevation is usually not included in standard ACOLITE L2 outputs
    elev = np.zeros_like(lat)
    
    obs_datetime = None
    
    # 1. Try to get datetime from global attributes
    if hasattr(ds, 'isodate'):
        try:
            dt_str = getattr(ds, 'isodate').replace('Z', '')
            obs_datetime = dt.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        except:
            pass
            
    if obs_datetime is None and hasattr(ds, 'time_coverage_start'):
        try:
            dt_str = getattr(ds, 'time_coverage_start').replace('Z', '')
            if '.' in dt_str:
                dt_str = dt_str.split('.')[0]
            obs_datetime = dt.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        except:
            pass
            
    ds.close()
    
    # 2. Fallback: Search the file path after 'SD' or 'EMIT'
    if obs_datetime is None:
        parts = str(file_path).split(os.sep)
        for i, part in enumerate(parts):
            if part.upper() in ["SD", "EMIT"]:
                for sub_part in parts[i+1:]:
                    match = re.search(r'(20\d{6})[T_](\d{6})', sub_part)
                    if match:
                        obs_datetime = dt.strptime(f"{match.group(1)}{match.group(2)}", "%Y%m%d%H%M%S")
                        break
            if obs_datetime:
                break
    
    if obs_datetime is None:
        print("Warning: Could not parse datetime from ACOLITE attributes or path. Defaulting to now.")
        obs_datetime = dt.now()
        
    return lat, lon, elev, obs_datetime


def read_sensor_data(file_path, sensor):
    """Routes to the correct reader based on the specified sensor."""
    if sensor.upper() == "EMIT":
        return read_emit_nc(file_path)
    elif sensor.upper() == "SUPERDOVE":
        return read_superdove_tif(file_path)
    elif sensor.upper() == "ACOLITE":
        return read_acolite_nc(file_path)
    else:
        raise ValueError(f"Unsupported sensor type: {sensor}")

# -------------------------------------------------------------------------
# ANCILLARY DATA RETRIEVAL & PROCESSING
# -------------------------------------------------------------------------

def resample_NO2_fraction(no2f, height, width):
    return zoom(no2f, [height/len(no2f), width/len(no2f[0])])

def resample_ancillary_to_grid(ancillary_data, grid_lat, grid_lon):
    """
    Clips and resamples ancillary arrays to exactly match the 2D shape of the target sensor grid.
    """
    grid_height, grid_width = grid_lat.shape
    
    min_lat, max_lat = np.min(grid_lat), np.max(grid_lat)
    min_lon, max_lon = np.min(grid_lon), np.max(grid_lon)
    lat_corners      = [min_lat, max_lat]
    lon_corners      = [min_lon, max_lon]

    use_gmao         = ancillary_data.get('use_gmao', False)

    if use_gmao:
        gmao_lat     = ancillary_data['gmao_lat']
        gmao_long    = ancillary_data['gmao_long']
        corner_lat_indices  = sorted([find_nearest_index(gmao_lat, a) for a in lat_corners])
        corner_long_indices = sorted([find_nearest_index(gmao_long, a) for a in lon_corners])
        
        for variable in ['wind_speed', 'pressure_sea_level', 'relative_humidity', 'precipitable_water', 'ozone']:
            var_array = ancillary_data[variable]
            var_array = var_array[min(corner_lat_indices):max(corner_lat_indices)+1, min(corner_long_indices):max(corner_long_indices)+1]
            ancillary_data[variable] = zoom(var_array, [grid_height/var_array.shape[0], grid_width/var_array.shape[1]])

        if 'geos_lat' in ancillary_data:
            geos_lat                 = ancillary_data['geos_lat']
            geos_long                = ancillary_data['geos_long']
            corner_lat_indices_geos  = sorted([find_nearest_index(geos_lat, a) for a in lat_corners])
            corner_long_indices_geos = sorted([find_nearest_index(geos_long, a) for a in lon_corners])
            
            for variable in ['NO2_stratosphere', 'NO2_troposphere', 'NO2_total']:
                var_array = ancillary_data[variable]
                var_array = var_array[min(corner_lat_indices_geos):max(corner_lat_indices_geos)+1, min(corner_long_indices_geos):max(corner_long_indices_geos)+1]
                ancillary_data[variable] = zoom(var_array, [grid_height/var_array.shape[0], grid_width/var_array.shape[1]])
        else:
            print("GMAO GEOS-CF NO2 model not found, defaulting to static NO2 climatology")
            corner_lat_indices_no2  = [abs(round(4*(l-90))) for l in lat_corners]
            corner_long_indices_no2 = [round(4*(l+180)) for l in lon_corners]
            
            for variable in ['NO2_stratosphere', 'NO2_troposphere', 'NO2_total']:
                var_array = ancillary_data[variable]
                var_array = var_array[min(corner_lat_indices_no2):max(corner_lat_indices_no2)+1, min(corner_long_indices_no2):max(corner_long_indices_no2)+1]
                ancillary_data[variable] = zoom(var_array, [grid_height/var_array.shape[0], grid_width/var_array.shape[1]])

    else:
        corner_lat_indices      = [abs(round(l)-90) for l in lat_corners]
        corner_long_indices     = [round(l)+180 for l in lon_corners]
        corner_lat_indices_no2  = [abs(round(4*(l-90))) for l in lat_corners]
        corner_long_indices_no2 = [round(4*(l+180)) for l in lon_corners]

        for variable in ['wind_speed', 'pressure_sea_level', 'relative_humidity', 'precipitable_water', 'ozone']:
            var_array = ancillary_data[variable]
            var_array = var_array[min(corner_lat_indices):max(corner_lat_indices)+1, min(corner_long_indices):max(corner_long_indices)+1]
            ancillary_data[variable] = zoom(var_array, [grid_height/var_array.shape[0], grid_width/var_array.shape[1]])

        for variable in ['NO2_stratosphere', 'NO2_troposphere', 'NO2_total']:
            var_array = ancillary_data[variable]
            var_array = var_array[min(corner_lat_indices_no2):max(corner_lat_indices_no2)+1, min(corner_long_indices_no2):max(corner_long_indices_no2)+1]
            ancillary_data[variable] = zoom(var_array, [grid_height/var_array.shape[0], grid_width/var_array.shape[1]])

    print(f"Resampled ancillary arrays to match sensor grid shape ({grid_height}, {grid_width}).")
    return ancillary_data

def checkIfGMAO(date, tomorrow):
    sql = f"SELECT data_type FROM ancillary_data WHERE creation_date BETWEEN date \'{date}\' AND date \'{tomorrow}\';"
    conn = None
    try:
        conn    = psycopg2.connect(service=f'stream-{database}-rw')
        cur     = conn.cursor()
        cur.execute(sql)
        results = cur.fetchall()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
        results = []
    finally:
        if conn is not None:
            conn.close()

    met = geos = profile = False
    for result in results:
        if   result[0] == 'GMAO_PROFILE': profile = True
        elif result[0] == 'GMAO_MET': met = True
        elif result[0] == 'GMAO_GEOS': geos = True
    return met and geos and profile

def query_for_ancillary(date, hour):
    obs_date = dt.strptime(date, "%Y-%m-%d")
    tomorrow = obs_date + timedelta(days=1)
    tomorrow_str = tomorrow.strftime("%Y-%m-%d")
    use_gmao = checkIfGMAO(date, tomorrow_str)

    rollover = 23 if use_gmao else 21
    if hour > rollover:
        date = tomorrow_str
        tomorrow_str = (tomorrow + timedelta(days=1)).strftime("%Y-%m-%d")
        hour = 0

    sql     = f"SELECT * FROM ancillary_data WHERE creation_date BETWEEN date \'{date}\' AND date \'{tomorrow_str}\';"
    conn    = None
    try:
        conn = psycopg2.connect(service=f'stream-{database}-rw')
        cur  = conn.cursor()
        cur.execute(sql)
        results = cur.fetchall()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
        results = []
    finally:
        if conn is not None:
            conn.close()

    assert results is not None and len(results) > 0, f"No ancillary results retrieved for {date}"

    file_list, file_types, backup, backup_types = [], [], [], []
    for result in results:
        creation_date, data_type, data_path = result[0], result[1], result[2]
        creation_day = str(creation_date).split(' ')[0]

        if not creation_day == date:
            continue

        if data_type == "OMI" and not use_gmao:
            file_list.append(data_path)
            continue

        threshold = 3 if (data_type == "NCEP" and not use_gmao) else (0.5 if data_type == "GMAO_GEOS" else (3 if hour > 22.5 else 1.5))
        
        time = str(creation_date).split(' ')[1]
        creation_hour = float(time[:2]) + float(time[3:5])/60
        if abs(hour - creation_hour) <= threshold:
            file_list.append(data_path)
            file_types.append(data_type)
        elif hour - creation_hour <= threshold*2:
            backup.append(data_path)
            backup_types.append(data_type)

    if use_gmao and len(file_list) < 3:
        if "GMAO_MET" not in file_types and "GMAO_MET" in backup_types:
            file_list.append(backup[backup_types.index("GMAO_MET")])
        if "GMAO_PROFILE" not in file_types and "GMAO_PROFILE" in backup_types:
            file_list.append(backup[backup_types.index("GMAO_PROFILE")])

    return file_list, use_gmao

def read_ancillary(date, hour):
    basedir        = "/tis/stream/data/"
    ancillary_data = dict()
    yesterday      = dt.strptime(date, '%Y-%m-%d') - timedelta(days=1)
    yesterdate     = yesterday.strftime('%Y-%m-%d')

    try:
        files, use_gmao = query_for_ancillary(date, hour)
    except:
        print("Attempting to load same-hour ancillary from the day prior")
        files, use_gmao = query_for_ancillary(yesterdate, hour)

    file_list = [str(f)[2:-1] if str(f).startswith("b\'") else str(f) for f in files]
    print("Found Ancillary Files:", file_list)
    ancillary_data['use_gmao'] = use_gmao

    if not use_gmao:
        ozone_file = [f for f in file_list if 'omi' in f.lower()][0]
        wind_file  = [f for f in file_list if 'ncep' in f.lower()][0]

        ozone_data = SD(ozone_file, SDC.READ)
        ancillary_data['ozone'] = ozone_data.select('ozone').get()

        nitrogen_file = f"{basedir}/no2_climatology_v2013.hdf"
        nitrogen_data = SD(nitrogen_file, SDC.READ)
        month         = date.split('-')[1]
        ancillary_data['NO2_total']        = nitrogen_data.select(f"tot_no2_{month}").get()
        ancillary_data['NO2_troposphere']  = nitrogen_data.select(f"trop_no2_{month}").get()
        ancillary_data['NO2_stratosphere'] = nitrogen_data.select(f"strat_no2_{month}").get()

        ncep_data = SD(wind_file, SDC.READ)
        mwind     = ncep_data.select('m_wind').get()
        zwind     = ncep_data.select('z_wind').get()
        ancillary_data['wind_m'] = mwind
        ancillary_data['wind_z'] = zwind
        ancillary_data['wind_speed']         = np.sqrt(mwind**2 + zwind**2)
        ancillary_data['pressure_sea_level'] = ncep_data.select('press').get()
        ancillary_data['relative_humidity']  = ncep_data.select('rel_hum').get()
        ancillary_data['precipitable_water'] = ncep_data.select('p_water').get()

    else:
        gmao_met_file     = [f for f in file_list if 'met.nrt' in f.lower()][0]
        gmao_profile_file = [f for f in file_list if 'profile.nrt' in f.lower()][0]
        try:
            gmao_geos_file = [f for f in file_list if 'geos' in f.lower()][0]
            with nc.Dataset(gmao_geos_file, 'r') as temp:
                ancillary_data['geos_lat']         = temp.variables['lat'][:]
                ancillary_data['geos_long']        = temp.variables['lon'][:]
                ancillary_data['NO2_total']        = temp.variables['TOTCOL_NO2'][:]
                ancillary_data['NO2_troposphere']  = temp.variables['TROPCOL_NO2'][:]
                ancillary_data['NO2_stratosphere'] = temp.variables['STRATCOL_NO2'][:]
        except Exception as e:
            print("Error loading GMAO NO2 climatology, defaulting to static")
            nitrogen_file = f"{basedir}/no2_climatology_v2013.hdf"
            nitrogen_data = SD(nitrogen_file, SDC.READ)
            month         = date.split('-')[1]
            ancillary_data['NO2_total']        = nitrogen_data.select(f"tot_no2_{month}").get()
            ancillary_data['NO2_troposphere']  = nitrogen_data.select(f"trop_no2_{month}").get()
            ancillary_data['NO2_stratosphere'] = nitrogen_data.select(f"strat_no2_{month}").get()

        with nc.Dataset(gmao_met_file, 'r') as temp:
            ancillary_data['gmao_lat']         = temp.variables['lat'][:]
            ancillary_data['gmao_long']        = temp.variables['lon'][:]
            ancillary_data['ozone']            = temp.variables['TO3'][:]
            ancillary_data['wind_m']           = temp.variables['V10M'][:]
            ancillary_data['wind_z']           = temp.variables['U10M'][:]
            ancillary_data['wind_speed']       = np.sqrt(ancillary_data['wind_m']**2 + ancillary_data['wind_z']**2)
            ancillary_data['pressure_sea_level'] = temp.variables['SLP'][:]
            ancillary_data['precipitable_water'] = temp.variables['TQV'][:]

        with nc.Dataset(gmao_profile_file, 'r') as temp:
            ancillary_data['relative_humidity'] = temp.variables['RH'][0, :, :]

    # Common Ancillary
    nitrogen_fraction_file              = f"{basedir}/trop_f_no2_200m.hdf"
    nitrogen_fraction_data              = SD(nitrogen_fraction_file, SDC.READ)
    ancillary_data['NO2_fraction_200m'] = np.flipud(nitrogen_fraction_data.select("f_no2_200m").get())

    return ancillary_data

def process_scene(file_path, sensor):
    """
    Retrieves, resamples, and calculates 2D ancillary grids to match the sensor dataset.
    """
    scene_id = os.path.basename(file_path).split('.')[0]
    
    # 1. Read Sensor Geometry (Abstracted routing)
    sensor_lat, sensor_lon, sensor_elev, obs_datetime = read_sensor_data(file_path, sensor)
    date_str = obs_datetime.strftime("%Y-%m-%d")
    hour     = obs_datetime.hour + (obs_datetime.minute / 60.0)
    
    print(f"Processing Scene {scene_id} [{sensor}] | Date: {date_str} | Hour: {hour:.2f}")

    # 2. Retrieve Raw Ancillary Data
    ancillary_data = read_ancillary(date_str, hour)

    # 3. Resample the retrieved data to match 2D shape of sensor
    ancillary_data = resample_ancillary_to_grid(ancillary_data, sensor_lat, sensor_lon)

    # 4. Correct atmospheric pressure for elevation
    use_gmao           = ancillary_data.get('use_gmao', False)
    slp_multiplier     = 1 if use_gmao else 100 # mbar -> Pascals for NCEP
    sea_level_pressure = ancillary_data['pressure_sea_level'] * slp_multiplier
    
    ancillary_data['pressure_surface'] = barometric_scale(sea_level_pressure, sensor_elev)

    # 5. Resample NO2 Fraction
    ancillary_data['NO2_fraction_200m'] = resample_NO2_fraction(ancillary_data['NO2_fraction_200m'], sensor_lat.shape[0], sensor_lat.shape[1])

    # 6. Filter and return 2D spatial arrays only
    arrays_to_write = {}
    for key, value in ancillary_data.items():
        if key in ['sensor_data', 'gmao_lat', 'gmao_long', 'geos_lat', 'geos_long', 'use_gmao']:
            continue
        if isinstance(value, np.ndarray) and value.shape == sensor_lat.shape:
            arrays_to_write[key] = value

    return arrays_to_write

def write_ancillary_data(target_nc_path, ancillary_arrays, sensor):
    """
    Appends grids to EMIT/ACOLITE NetCDF, or creates a standalone NetCDF file for Superdove.
    """
    print(f"Writing ancillary variables to {target_nc_path}...")

    if sensor.upper() in ["EMIT", "ACOLITE"]:
        # Open existing dataset in append mode
        with nc.Dataset(target_nc_path, 'a') as ds:
            # Dynamically find the lat variable to get the correct dimension names
            if 'location' in ds.groups and 'lat' in ds.groups['location'].variables:
                lat_var = ds.groups['location'].variables['lat']
            elif 'lat' in ds.variables:
                lat_var = ds.variables['lat']
            else:
                raise ValueError("Could not find 'lat' variable to determine dimensions.")

            dim_names = lat_var.dimensions

            # Determine the target group based on sensor type
            if sensor.upper() == "ACOLITE":
                target_grp = ds  # Add directly to the root group for ACOLITE
            else:
                # EMIT uses a dedicated 'ancillary' subgroup
                if 'ancillary' not in ds.groups:
                    target_grp = ds.createGroup('ancillary')
                else:
                    target_grp = ds.groups['ancillary']

            for key, value in ancillary_arrays.items():
                if key not in target_grp.variables:
                    var = target_grp.createVariable(key, 'f4', dim_names)
                    var.setncattr('description', f'Resampled {key} matched to {sensor} grid')
                else:
                    print(f"Variable {key} already exists in {sensor} file. Overwriting...")
                    var = target_grp.variables[key]
                var[:] = value.astype('float32')

    elif sensor.upper() == "SUPERDOVE":
        # Create a brand new NetCDF file to hold Superdove's ancillary data
        with nc.Dataset(target_nc_path, 'w') as ds:
            # Determine shapes
            sample_array = list(ancillary_arrays.values())[0]
            y_dim, x_dim = sample_array.shape

            ds.createDimension('y', y_dim)
            ds.createDimension('x', x_dim)

            anc_grp = ds.createGroup('ancillary')
            for key, value in ancillary_arrays.items():
                var = anc_grp.createVariable(key, 'f4', ('y', 'x'))
                var.setncattr('description', f'Resampled {key} matched to {sensor} grid')
                var[:] = value.astype('float32')

    print(f"Ancillary data successfully written for {sensor}.")


def append_ancillaries_main(base_dir):    
    # Setup the list of files to process, attaching the sensor type
    emit_files      = list(base_dir.rglob("EMIT_L1B_RAD_*.nc"))
    superdove_files = list(base_dir.rglob("*_8b.tif")) 
    
    # Broad catch for ACOLITE files (modify the pattern if your ACOLITE files use a specific suffix)
    acolite_files   = list(base_dir.rglob("*acolite.nc")) # + list(base_dir.rglob("*_L2W.nc")) + list(base_dir.rglob("*_L2R.nc"))
    acolite_files   = list(set(acolite_files)) # Remove duplicates if multiple patterns match

    files_to_process = (
        [(f, "EMIT") for f in emit_files] + 
        [(f, "SUPERDOVE") for f in superdove_files] +
        [(f, "ACOLITE") for f in acolite_files]
    )

    for file_path, sensor in files_to_process:
        source_file = str(file_path)
    
        # Determine target file and skip already processed data
        if source_file.endswith("_anc.nc"):
            continue
            
        if sensor in ["EMIT", "ACOLITE"]:
            target_file = source_file#.replace(".nc", "_anc.nc")
        else: # SUPERDOVE
            target_file = source_file.replace(".tif", "_anc.nc")
    
        print(f"\nSource [{sensor}]: {source_file}")
        print(f"Target: {target_file}")
        print("-" * 50)
    
        if os.path.exists(source_file):
            try:
                # 1. Calculate the ancillary arrays
                anc_arrays = process_scene(source_file, sensor)
            
                # 2. Make a copy if we are modifying an existing NetCDF (EMIT or ACOLITE)
                #if sensor in ["EMIT", "ACOLITE"]:
                    #print(f"Copying {source_file} -> {target_file}")
                    #shutil.copy(source_file, target_file)
            
                # 3. Append or Write the new data layers
                write_ancillary_data(target_file, anc_arrays, sensor)
            
                print(f"Done! Check {target_file} for the new /ancillary group.")
            except Exception as e:
                print(f"Process failed for {source_file}: {e}")

# -------------------------------------------------------------------------
# EXECUTION
# -------------------------------------------------------------------------
if __name__ == "__main__":

    # Define the base directory
    base_dir = Path("/run/cephfs/m2cross_scratch/f003/roshea/matchup_pipeline_dev_test/roshea/SCRATCH/Gathered/Scenes/SD/20261025_094556_28_2510/out/PC_1_Aeronet/")
    append_ancillaries_main(base_dir)
