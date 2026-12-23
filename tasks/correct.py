from ..AC.L2_processing import AC_FUNCTIONS
from .. import app
from argparse import Namespace
from ..utils.convert_tif_nc import convert_tif_nc
from ..utils import Location
from ..utils.append_ancillaries import append_ancillaries_main
import numpy as np
import os
from pathlib import Path

@app.task(bind=True, name='correct',queue='correct', priority=2, max_retries=0)
def correct(self,
    sample_config : dict,      # Config for this sample
    ac_method     : str,       # AC method to use for correction
    global_config : Namespace, # Config for the pipeline
) -> dict:                     # Returns new sample config state
    """ Atmospherically correct the given scene """
    print('Celery task ID is:',self.request.delivery_info['routing_key'],self.request.delivery_info)
    print("...end")

    # Create the execution environment
    #env = dict(os.environ)
    #env.update({
    #    'OCDATAROOT' : Path(global_config.ac_path['l2gen']).joinpath('share').as_posix(),
    #    'OCVARROOT'  : Path(global_config.ac_path['l2gen']).joinpath('var').as_posix(),
    #    'OCSSWROOT'  : Path(global_config.ac_path['l2gen']).as_posix(),     
    #})
    #os.environ["PATH"] = f"{os.environ['OCSSWROOT']}:{os.environ['PATH']}"
    
    #command = f"source {ocssw_root}/OCSSW_bash.env && env"

    # Run the command and capture the output
    #proc = subprocess.Popen(command, stdout=subprocess.PIPE, shell=True, executable='/bin/bash')
    #lines = proc.communicate()[0].decode('utf-8').splitlines()

    # Load the environment variables into the current Python process
    #for line in lines:
    #    if '=' in line:
    #        key, value = line.split('=', 1)
    #        print(key,value)
    #        os.environ[key] = value



    inp_path = (sample_config['scene_path']
             if sample_config['scene_path'].exists() else 
                sample_config['scene_path'].parent)
    out_path = (inp_path if inp_path.is_dir() else 
                inp_path.parent).joinpath('out', sample_config['dataset']) #sample_config['uid_str'])
    out_path.mkdir(exist_ok=True, parents=True)

    if type(sample_config['location']) == list:
        location_max = np.amax([i.get_bbox() for i in sample_config['location']] , axis=0)
        location_min = np.amin([i.get_bbox() for i in sample_config['location']] , axis=0)
        bounding_location = Location(n=location_max[0],s=location_min[1],e=location_max[2],w=location_min[3]) 
        sample_config['location'] = bounding_location


    kwargs = {
        'sensor'    : sample_config['sensor'],
        'inp_file'  : inp_path,
        'out_dir'   : out_path,
        'ac_path'   : global_config.ac_path[ac_method],
        'overwrite' : global_config.overwrite, # Correcting only for small area needs overwrite
        'timeout'   : global_config.ac_timeout,
        'location'  : sample_config['location'],
    }
    if ac_method == 'acolite': kwargs.update({'save_L2R':global_config.save_L2R})
        
    if len(global_config.extra_cmd):  kwargs.update(global_config.extra_cmd[0][ac_method][sample_config['sensor']] if ac_method in global_config.extra_cmd[0].keys() and sample_config['sensor'] in global_config.extra_cmd[0][ac_method].keys() else {})
    #kwargs.update(global_config.extra_cmd[0][ac_method][sample_config['sensor']] if ac_method in global_config.extra_cmd[0].keys() and sample_config['sensor'] in global_config.extra_cmd[0][ac_method].keys() else {})
    if not global_config.apply_bounding_box: kwargs['location'] = None
    if ac_method == 'aquaverse': kwargs.update({'prod_level': global_config.aquaverse_prod_level})
    kwargs['correction_path'] = AC_FUNCTIONS[ac_method](**kwargs)
    
    if global_config.append_ancillaries: 
        print('Appending ancillaries...')
        append_ancillaries_main(out_path)

    if ac_method == 'aquaverse': kwargs['correction_path']  = convert_tif_nc(str(out_path)+'/')
    if global_config.remove_L1_tile: 
        for L1A_path in list(inp_path.glob('**/*.L1A*')):
            L1A_path.unlink()
        for GEO_path in list(inp_path.glob('**/*.GEO*')):
            GEO_path.unlink()
        for L1B_path in list(inp_path.glob('**/*.L1B*')):
            L1B_path.unlink()
    kwargs.update(sample_config)
    kwargs.update({'ac_method': ac_method})



    return kwargs
