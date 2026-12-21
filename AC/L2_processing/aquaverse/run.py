from pathlib import Path

import numpy as np
import tempfile, sys
import shutil
from typing import Union, Optional
import os
import subprocess
from subprocess import Popen, PIPE, check_output, STDOUT
from pathlib import Path
import os
import psycopg2

AQV_version = "202610"

try: 
    from ....utils import Location, assert_contains
    from ....utils.run_subprocess import run_subprocess
    from ....exceptions import MissingProcessorError, AtmosphericCorrectionError


except: 
    sys.path.append(Path(__file__).parent.parent.parent.as_posix())
    sys.path.append(Path(__file__).parent.parent.parent.parent.as_posix())
    from utils import Location, assert_contains
    from utils.run_subprocess import run_subprocess
    from exceptions import MissingProcessorError, AtmosphericCorrectionError
    

# Sensors that aquaverse can process 
VALID = [
    'MSI', 
    'OLI', 
]

def run_aquaverse_pull_tar(scene_id,output_folder,timeout=600,stream_output_path = '/tis/stream/data/',overwrite=False,verbose=False):
    from subprocess import Popen, PIPE, check_output, STDOUT
    from pathlib import Path
    import shutil
    for suffix in [f'_rrs_AQV{AQV_version}',f'_rho_rc_AQV{AQV_version}'] : #['_rrs','_rayleigh_processed','']:
        downloaded_rrs = stream_output_path + scene_id + f'{suffix}.tar.gz'
        output_rrs     = output_folder + '/'+ scene_id + f'{suffix}.tar.gz'
        if (not os.path.exists(output_rrs) or overwrite) and os.path.exists(downloaded_rrs): 
            if verbose: print("Copying:",output_rrs)
            shutil.copyfile(downloaded_rrs, output_rrs)
        else:
            if verbose: print("NOT copying:",output_rrs)

        # finds and unpacks tar
        if os.path.exists(output_rrs):
            import tarfile
            print('Unzipping tar file ...',suffix)
            tar = tarfile.open(output_rrs)
            tf_contents = tar.getnames()
            tf_matching_scene_id_list = [file_in for file_in in tf_contents if scene_id in file_in]
            for file_in in tf_matching_scene_id_list:
                file_in_name = output_folder +'/' +file_in
                print("Filename:", file_in_name)
                if not os.path.exists(file_in_name) or overwrite:
                    if verbose: print("Extracting", file_in_name)
                    tar.extract(member=file_in,path=output_folder)
                else:
                    if verbose: print("NOT extracting", file_in_name)
            # tar.extractall(output_folder)
            tar.close()

    for suffix in [f"_chla_AQV{AQV_version}",f"_tss_AQV{AQV_version}",f"_secchi_AQV{AQV_version}"]:
        downloaded_rrs = stream_output_path + scene_id + f'{suffix}.TIF'
        output_rrs     = output_folder + '/'+ scene_id + f'{suffix}.TIF'
        if (not os.path.exists(output_rrs) or overwrite) and os.path.exists(downloaded_rrs):
            if verbose: print("Copying:",output_rrs)
            shutil.copyfile(downloaded_rrs, output_rrs)
        else:
            if verbose: print("NOT copying:",output_rrs)

import psycopg2
def check_ancillary_present(date):
    sql = f"SELECT * FROM ancillary_data WHERE creation_date = '{date}';"      
    conn = None
    try:
        conn = psycopg2.connect(service='stream-prod-rw')
        cur = conn.cursor()
        cur.execute(sql, ())
        results = cur.fetchall()
        # Close communication with the PostgreSQL database
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
        raise
    finally:
        if conn is not None:
            conn.close()

    return(len(results))    
    
def run_aquaverse_ancillary(sensor,scene_id, AQV_location,timeout=600,stream_backend_path='/tis/m2cross/scratch/f002/wwainwr1/stream/backend', stream_env_path='/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate'):
    from subprocess import Popen, PIPE, check_output, STDOUT
    from pathlib import Path
    # from datetime import datetime
    import datetime
    if sensor == 'OLI':
        date = scene_id.split('_')[3]
    if sensor == 'MSI':
        date = scene_id.split('_')[2].split('T')[0]
    date_out = datetime.datetime.strptime(date,'%Y%m%d')
    date_out_start = date_out.strftime('%Y-%m-%d')
    date_out_end   = date_out + datetime.timedelta(days=1)
    date_out_end   = date_out_end.strftime('%Y-%m-%d')
    # year  = scene_id.split('_')[2].split('T')[0][0:4]
    # month = scene_id.split('_')[2].split('T')[0][4:6]
    if False:
        AQV_pull_tar = str(AQV_location)+'/ancillary_AQV'
        len_available_ancillary_files = check_ancillary_present(date_out_start)
        if len_available_ancillary_files < 2:
            print(AQV_pull_tar,date_out_start,date_out_end)
            running_procs = Popen([AQV_pull_tar, str(stream_backend_path), str(stream_env_path), str(date_out_start), str(date_out_end) ], stdout=PIPE, stderr=PIPE)
            run_subprocess(running_procs,timeout=timeout)   

def check_job_id(out,timeout,output_path,job_id_list,AQV_error_path,stream_backend):
    import time
    start           = time.time()
    file_not_found  = True
    job_id          = str(out[0]).split('job ')[1].split('\\n')[0]
    job_id_list.append(job_id)
    time_difference = time.time() - start
    while time_difference < timeout and file_not_found:
        
        slurm_cmd      = f"sacct -u roshea -j {job_id} -p -b --format state"
        proc           = subprocess.Popen(slurm_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,shell=True)
        output, error  = proc.communicate()
        status         = str(output).split('\\n')[1].split('|')[0]
        if status in ['COMPLETED']: #os.path.exists(output_path):
            file_not_found = False
            print(job_id, status, "after ",time_difference) #, output_path, "exists after",time_difference)
            if os.path.exists(output_path):
                print(output_path, "exists after ",time_difference)
            return
        else:
            #slurm_cmd      = f"sacct -u roshea -j {job_id} -p -b --format state"
            #proc           = subprocess.Popen(slurm_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,shell=True)
            #output, error  = proc.communicate()
            #status         = str(output).split('\\n')[1].split('|')[0]

            print(job_id,output_path, "NOT completed after",time_difference)
            print("Status is:",status)
            if status in ['FAILED','TIMEOUT']:
                slurm_cmd      = f"{stream_backend}/get_logs.sh {job_id}"
                proc           = subprocess.Popen(slurm_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,shell=True)
                output, error  = proc.communicate()

                accounting = "=======Accounting======="
                error_code_str = ""

                error_code_list = []
                for num, line in enumerate(str(output).split('\\n'),1):
                    error_code_list.append(line)
                    if accounting in line:
                        error_code_str = error_code_list[num-2]
                        print("Error code is:", error_code_str)

                print("Process failed to complete with status:", status, 'and job ids:',job_id_list)
                with open(AQV_error_path+"/AQV_errors.txt","a") as f:
                    f.write(','.join(job_id_list) + ', ' + status + ', ' + output_path.split('/')[-1] + ', ' + error_code_str  +'\n')
                assert(0) #file_not_found = False

            time.sleep(30)
        time_difference = time.time() - start
    print("Failed to find output")
    

def run_aquaverse_rayleigh(scene_id, AQV_location,timeout=3600,stream_backend_path='/tis/m2cross/scratch/f002/wwainwr1/stream/backend', stream_env_path='/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate', stream_output_path = '/tis/stream/data/',overwrite=False):
    from subprocess import Popen, PIPE, check_output, STDOUT
    from pathlib import Path
    import os
    AQV_pull_tar = str(AQV_location)+'/rayleigh_correct_AQV'
    rayleigh_output_path = stream_output_path + f'{scene_id}_rayleigh_processed.tar.gz'
    if overwrite and os.path.exists(rayleigh_output_path):
        print("Removing:",rayleigh_output_path)
        os.remove(Path(rayleigh_output_path))
    
    if not os.path.exists(rayleigh_output_path) or overwrite:
        running_procs  = Popen([AQV_pull_tar, str(stream_backend_path), str(stream_env_path), str(scene_id) ], stdout=PIPE, stderr=PIPE)
        process_output = run_subprocess(running_procs,timeout=timeout)
    
        check_job_id(process_output,timeout,rayleigh_output_path)
    
def run_aquaverse_MDN_AC(scene_id, AQV_location,timeout=3600,stream_backend_path='/tis/m2cross/scratch/f002/wwainwr1/stream/backend', stream_env_path='/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate', stream_output_path = '/tis/stream/data/',overwrite=False):
    from subprocess import Popen, PIPE, check_output, STDOUT
    from pathlib import Path
    import os
    #Waits for Rayleigh corrected data to become available
    AQV_pull_tar = str(AQV_location)+'/MDN_AC_AQV'
    rrs_output_path = stream_output_path + f'{scene_id}_rrs.tar.gz'
    if overwrite and os.path.exists(rrs_output_path):
        print("Removing:",rrs_output_path)
        os.remove(Path(rrs_output_path))
        
    if not os.path.exists(rrs_output_path) or overwrite:
        running_procs  = Popen([AQV_pull_tar, str(stream_backend_path), str(stream_env_path), str(scene_id) ], stdout=PIPE, stderr=PIPE)
        process_output = run_subprocess(running_procs,timeout=timeout)
    
        check_job_id(process_output,timeout,rrs_output_path)
            
def run_aquaverse_MDN_downstream_products(scene_id, AQV_location,timeout=3600,stream_backend_path='/tis/m2cross/scratch/f002/wwainwr1/stream/backend', stream_env_path='/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate', stream_output_path = '/tis/stream/data/',overwrite=False):
    from subprocess import Popen, PIPE, check_output, STDOUT
    from pathlib import Path
    import os
    #Waits for Rayleigh corrected data to become available
    AQV_product_generation = str(AQV_location)+'/downstream_product_generation_AQV'
    rrs_output_path = stream_output_path + f'{scene_id}_Chla_AQV{AQV_version}.TIF'
    if overwrite and os.path.exists(rrs_output_path):
        print("Removing:",rrs_output_path)
        os.remove(Path(rrs_output_path))

    if not os.path.exists(rrs_output_path) or overwrite:
        running_procs  = Popen([AQV_product_generation, str(stream_backend_path), str(stream_env_path), str(scene_id) ], stdout=PIPE, stderr=PIPE)
        process_output = run_subprocess(running_procs,timeout=timeout)
    
        check_job_id(process_output,timeout,rrs_output_path)

def run_aquaverse_switch(scene_id, AQV_location,timeout=3600,stream_backend_path='/tis/m2cross/scratch/f002/wwainwr1/stream/backend', stream_env_path='/tis/m2cross/scratch/f002/wwainwr1/unified38/bin/activate', stream_output_path = '/tis/stream/data/',overwrite=False,product_selector="rayleigh",job_id_list=[],AQV_error_path='/tis/m2cross/scratch/f003/roshea/matchup_pipeline_dev_test/pipeline/Logs/'):
    
    if product_selector == "rayleigh":
        product_generation = str(AQV_location)  + '/rayleigh_correct_AQV'
        output_path        = stream_output_path + f'{scene_id}_rayleigh_processed.tar.gz'

    if product_selector == "Rrs":
        product_generation = str(AQV_location)  + '/MDN_AC_AQV'
        output_path        = stream_output_path + f'{scene_id}_rrs_AQV{AQV_version}.tar.gz'
        
    if product_selector == "downstream": 
        product_generation = str(AQV_location)  + '/downstream_product_generation_AQV'
        output_path        = stream_output_path + f'{scene_id}_Chla_AQV{AQV_version}.TIF'

    print("Running ", product_selector, product_generation, output_path) 

    if overwrite and os.path.exists(output_path):
        print("Removing:",output_path)
        os.remove(Path(output_path))

    if not os.path.exists(output_path) or overwrite:
        running_procs  = Popen([product_generation, str(stream_backend_path), str(stream_env_path), str(scene_id) ], stdout=PIPE, stderr=PIPE)
        process_output = run_subprocess(running_procs,timeout=timeout)

        check_job_id(process_output,timeout,output_path,job_id_list,AQV_error_path,stream_backend_path)



# @subprocess_wrapper
def run_aquaverse(
    sensor    : str,
    inp_file  : Union[str, Path],
    out_dir   : Union[str, Path],
    ac_path   : Union[str, Path]   = '',
    overwrite : bool               = False, 
    timeout   : float              = 30, 
    location  : Optional[Location] = None, 
    prod_level: float              = 3, #1: 'rhos', 2: 'Rrs',3: 'downstream_products'],
    **extra_cmd, 
) -> Path:
    """Atmospherically correct the given input file using aquaverse.

    Parameters
    ----------
    sensor    : str
        Satellite sensor (e.g. OLI, MSI).
    inp_file  : Path, str
        Path to the L1 input file to atmospherically correct.
    out_dir   : Path, str
        Directory to write the L2 result to.
    ac_path   :Path, str, optional
        Aquaverse installation directory. Must be given if atmospheric correction
        is actually being performed (i.e. the L2 file doesn't already exist).
    overwrite : bool, optional
        Overwrite the L2 output file if it already exists.
    timeout   : float, optional
        Number of minutes acolite is allowed to run before a TimeoutError 
        is raised.
    location  : Location, optional
        Location object which defines a bounding box to perform atmospheric
        correction on. Allows much faster processing if only a small area of
        the L2 output is actually required. 
    **extra_cmd
        Additional keywords that can be passed to this function are:
            * Any other acolite parameters.

    Returns
    -------
    Path
        Path to the L2 output file (i.e. `out_dir`/aquavers.TIF). 

    Raises
    ------
    TimeoutError
        If execution of any subprocess takes longer than `timeout` minutes.
    InvalidSelectionError
        If an invalid sensor is given as input, or credentials are missing
        for urs.earthdata.nasa.gov.
    MissingProcessorError
        If the aquaverse installation is not found.
    AtmosphericCorrectionError
        If aquaverse fails for any reason; check the error message for reason.

    References
    ----------

    """
    assert_contains(VALID, sensor, 'aquaverse sensor')
    # Setup paths
    inp_file = Path(inp_file).absolute()
    if sensor in ['MSI']: 
        inp_file = Path(inp_file).joinpath(str(inp_file.stem) + '.SAFE')
        if not inp_file.exists():
            inp_file = inp_file.parent
            inp_file = [i for i in inp_file.glob('*S2*')][0]

    out_file = Path(out_dir).absolute().joinpath('aquaverse.TIF')
    outputs = list(out_file.parent.glob('*RRS*nm.TIF'))
    # Only run if output doesn't yet exist, or we want to overwrite
    if not len(outputs) or overwrite or True:
            
        # Add the acolite installation to the working path, and import acolite
        ac_path = Path(ac_path)
        if not ac_path.exists():
            message = f'Aquaverse installation does not exist at "{ac_path}"'
            raise MissingProcessorError(message)
        sys.path.append(ac_path.parent.as_posix())
        settings = {
            'inputfile'      : inp_file.as_posix(),
            # 'output'         : out_file.parent.as_posix(),
            'l2w_parameters' : 'Rrs_*',
            'verbosity'      : 2,
        }
        
        # Run aquaverse raleigh correction
        scene_id_location = -2 if sensor == 'MSI' else-1
        scene_id = settings['inputfile'].split('/')[scene_id_location]
        print("Running Aquaverse Rayleigh ancillary data...")
        run_aquaverse_ancillary(sensor,scene_id, ac_path,timeout=timeout*60)
        print("Running Aquaverse Rayleigh correction...")
        job_id_list = []

        if prod_level>0: 
            print("Running Aquaverse Rayleigh correction...")
            #run_aquaverse_rayleigh(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list=job_id_list)
            #run_aquaverse_switch(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list=job_id_list,product_selector='rayleigh')
        if prod_level>1:
            print("Running Aquaverse Rrs correction...")
            # Run aquaverse correction
            #run_aquaverse_MDN_AC(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list=job_id_list)
            #run_aquaverse_switch(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list=job_id_list,product_selector='Rrs')
        if prod_level>2:
            print("Running Aquaverse downstream product generation...")
            #run_aquaverse_MDN_downstream_products(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list = job_id_list)
            #run_aquaverse_switch(scene_id, ac_path,timeout=timeout*60,overwrite = overwrite, job_id_list=job_id_list,product_selector='downstream')


        run_aquaverse_pull_tar(scene_id, out_file.parent.as_posix(),timeout=int(timeout*60/10),stream_output_path = '/tis/stream/data/')
        
        # Ensure the expected file exists
        outputs = list(out_file.parent.glob('*_rrs_*.TIF')) if prod_level > 1 else list(out_file.parent.glob('*_rho_rc_*nm.TIF'))
        if len(outputs) <= 1:
            msg = f'Aquaverse failure. Output directory contents: {outputs}'
            if 'Scenes' in settings['inputfile'] and sensor in settings['inputfile'] and False:
                shutil.rmtree(settings['inputfile'])
            raise AtmosphericCorrectionError(msg)

        # Delete previous output file if it exists
        # if out_file.exists(): out_file.unlink()
        # from osgeo import gdal
        # inputfile = str(outputs[0])
        # input_file_lat_lon = str(outputs[0].parent.joinpath('aquaverse_tif_lat_lon.tif'))
        # outputfile = str(outputs[0].parent.joinpath('aquaverse_lat_lon.nc'))
        # ds = gdal.Translate(str(outputfile), str(input_file_lat_lon), format='NetCDF')
        # ds = gdal.Warp(input_file_lat_lon, inputfile, dstSRS="+proj=longlat +datum=WGS84 +no_defs")
        
        # from osgeo import gdal, osr
        # ds = gdal.Open(inputfile)
        # width = ds.RasterXSize
        # height = ds.RasterYSize
        # gt = ds.GetGeoTransform()
        # minx = gt[0]
        # miny = gt[3] + width*gt[4] + height*gt[5] 
        # maxx = gt[0] + width*gt[1] + height*gt[2]
        # maxy = gt[3] 
# #         wgs84_wkt = """GEOGCRS["WGS 84",
# #     DATUM["World Geodetic System 1984",
# #         ELLIPSOID["WGS 84",6378137,298.257223563,
# #             LENGTHUNIT["metre",1]]],
# #     PRIMEM["Greenwich",0,
# #         ANGLEUNIT["degree",0.0174532925199433]],
# #     CS[ellipsoidal,2],
# #         AXIS["geodetic latitude (Lat)",north,
# #             ORDER[1],
# #             ANGLEUNIT["degree",0.0174532925199433]],
# #         AXIS["geodetic longitude (Lon)",east,
# #             ORDER[2],
# #             ANGLEUNIT["degree",0.0174532925199433]],
# #     ID["EPSG",4326]]
# # """
#         wgs84_wkt = """"
#         GEOGCS["WGS 84",
#             DATUM["WGS_1984",
#                 SPHEROID["WGS 84",6378137,298.257223563,
#                     AUTHORITY["EPSG","7030"]],
#                 AUTHORITY["EPSG","6326"]],
#             PRIMEM["Greenwich",0,
#                 AUTHORITY["EPSG","8901"]],
#             UNIT["degree",0.01745329251994328,
#                 AUTHORITY["EPSG","9122"]],
#             AUTHORITY["EPSG","4326"]]"""
#         new_cs = osr.SpatialReference()
#         new_cs .ImportFromWkt(wgs84_wkt)
#         old_cs= osr.SpatialReference()
#         old_cs.ImportFromWkt(ds.GetProjectionRef())
        # transform = osr.CoordinateTransformation(old_cs,new_cs) 

        # def getCoords(r,c,transform):
        #     posX = transform.px_w * c + transform.rot1 * r + transform.xoffset + transform.px_w / 2
        #     posY = transform.rot2 * c + transform.px_h * r + transform.yoffset + transform.px_h / 2
        #     lat,long,z = transform.image_transform.TransformPoint(posX,posY)
        # zip(*[getCoords(r,c,transform) for r,c in zip([0,height,0,height],[0,0,width,width])])

#         import rioxarray
# # 
#         rds = rioxarray.open_rasterio(inputfile)
#         rds_4326 = rds.rio.reproject("EPSG:4326")
#         rds_4326.rio.to_raster(input_file_lat_lon)
#         rds_4326.rio.to_raster(input_file_lat_lon, compress="DEFLATE", tiled=True)

    return out_file         



if __name__ == '__main__':
    folder = '/scratch/job/14121763/Tiles/OLI/20180809/LC08_L1TP_015034_20180809_20180815_01_T1'
    folder = 'D:/Plotting/Simultaneous/Matchup_Pipeline/workspace/SCRATCH/Gathered/Scenes/ETM/LE07_L1TP_007027_20200627_20200824_01_T1/LE07_L1TP_007027_20200627_20200824_01_T1_MTL.txt'
    output = Path(folder).parent.joinpath('out').as_posix()

