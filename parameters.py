from pathlib import Path
import argparse

#from . import config
from importlib import import_module
from subprocess import getoutput

username = getoutput('whoami')
config   = import_module('..configs.'+username,package=__name__)


parser = argparse.ArgumentParser(prog='pipeline', epilog="""
_________________________________________________
 In Situ <-> Satellite Overpass Matchup Pipeline
""", formatter_class=argparse.RawTextHelpFormatter)

parser.add_argument('-d', '--datasets',    type=str, nargs='+', 
    default=config.datasets,
    help='Name of the in situ dataset(s) to find matchups for\n\n')

parser.add_argument('-s', '--sensors',     type=str, nargs='+', 
    default=config.sensors,
    help='Name of the satellite sensor(s) find matchups for\n\n')

parser.add_argument('-a', '--ac_methods',  type=str, nargs='+', 
    default=config.ac_methods,
    help='Atmospheric Correction methods to apply\n(options: %(choices)s)\n\n',
    choices=['l2gen', 'polymer', 'acolite', 'aquaverse'])

parser.add_argument('-u', '--username',    type=str,            
    default=config.username, 
    help='Username for storage / job labeling\n(default: %(default)s)\n\n')

parser.add_argument('-i', '--insitu_path', type=str,            
    default=config.insitu_path, 
    help='Path to in situ dataset folders\n(default: %(default)s)\n\n')

parser.add_argument('-o', '--output_path', type=str, 
    default=config.output_path, 
    help='Path where products will be run\n(default: %(default)s)\n\n')

parser.add_argument('--output_path_local', type=str,
    default=config.output_path,
    help='Path where outputs will be saved\n(default: %(default)s)\n\n')

parser.add_argument('--overwrite', action='store_true', 
    default=config.overwrite,
    help='Redownload and correct scenes already saved\n(default: False)')

parser.add_argument('--local_processing', action='store_true',
    default=config.local_processing,
    help='Processes locally if true, otherwise processes on SLURM')


parser.add_argument('--test_pipeline_celery', action='store_true',
    default=config.test_pipeline_celery,
    help='Runs pipeline on users username_test vhost on celery (so one version can be deployed on username vhost, while another is tested for an individual user, without getting mixed messages).')

parser.add_argument('--job_deploy_delay', action='store_true',
    default=config.job_deploy_delay,
    help='Seconds between job deployments to HPC \n(default: 30)')


#===================================
#    Data Search Parameters
#===================================  
search_parameters = parser.add_argument_group(
    'Scene Search Parameters', 
    'Set any parameters associated with searching for a scene',
)

dt_range = search_parameters.add_mutually_exclusive_group()
dt_range.add_argument('--search_day_window', type=int,
    default=config.search_day_window,
    help='Number of days surrounding an in situ sample to match\n'+
         '(default: %(default)s)')

dt_range.add_argument('--search_minute_window', type=int,
  default=config.search_minute_window,
    help='Number of minutes surrounding an in situ sample to match\n'+
    'Only one of search_day_window or search_minute_window can be set')

dt_range.add_argument('--search_year_range', type=int,
  default=config.search_year_range,
    help='Number of years after provided date to search\n'+
    'Overrides both search_day_window and search_minute_window')

dt_range.add_argument('--max_cloud_cover', type=int,
  default=config.max_cloud_cover,
    help='Max cloud cover allowed (0-100, only works for OLI/MSI).')

dt_range.add_argument('--timeseries_or_matchups', nargs=2, action='append',
  default=config.timeseries_or_matchups,
    help='Should we search as if it is a timeseries of a location, or as if it is matchups from different locations')

dt_range.add_argument('--scene_id', nargs=2, action='append',
  default=config.scene_id,
    help='Filters available scenes and only processes scenes containing the substring.')

dt_range.add_argument('--max_processing_scenes', type=int,
  default=config.max_processing_scenes,
    help='Maximum number of folders/scenes allowed, oldest folder deleted first.')


dt_range.add_argument('--download_via_aquaverse', type=int,
  default=config.download_via_aquaverse,
    help='Pipeline downloads via aquaverse instead of locally.')

dt_range.add_argument('--filter_unprocessed_imagery', type=int,
  default=config.filter_unprocessed_imagery,
    help='Pipeline filters unprocessed aquaverse imagery.')

#===================================
# Atmospheric Correction Parameters
#===================================
ac_parameters = parser.add_argument_group(
    'Atmospheric Correction Parameters', 
    'Set any parameters associated with specific AC processors',
)

ac_parameters.add_argument('--ac_path',   nargs=2, action='append', 
    metavar=('AC_METHOD', 'PATH [--ac_path AC_METHOD PATH ...]'), 
    default=[[  'l2gen', config.l2gen_path], 
             ['polymer', config.polymer_path], 
             ['acolite', config.acolite_path],
             ['aquaverse', config.aquaverse_path],
             ['isofit', config.isofit_path],
             ['ocsmart', config.ocsmart_path], 
             ],
             
    help='Set the install path for any AC methods\n'+
         'Multiple AC paths can be set by using --ac_path multiple times\n\n')

ac_parameters.add_argument('--stream_backend_path', nargs=2, action='append',
  default=config.stream_backend_path,
    help='Set the install path of stream backend')

ac_parameters.add_argument('--stream_env_path', nargs=2, action='append',
  default=config.stream_env_path,
    help='Set the install path of stream environment')

ac_parameters.add_argument('--ac_kwargs', nargs=3, action='append',
    metavar=('AC_METHOD','KEY','VALUE [--ac_kwargs AC_METHOD KEY VALUE ...]'),
    help='Pass arguments directly to the AC processors\n'+
         'e.g. to discard l2gen\'s RSR out-of-band correction:\n'+
         '\t--ac_kwargs l2gen outband_opt 0')

ac_parameters.add_argument('--extra_cmd',   nargs=2, action='append', 
    metavar=('AC_METHOD', 'PATH [--ac_path AC_METHOD PATH ...]'), 
    default=config.extra_cmd,
    help='Set a dictionary of AC kwargs')

ac_parameters.add_argument('--ac_timeout',  type=int,
    default=config.ac_timeout, 
    help='Number of minutes an AC processor can run before being terminated\n'+
         'Timeout can also be set for AC processors individually, by using '+
         'the --ac_kwargs flag')

parser.add_argument('--apply_bounding_box', action='store_true', 
    default=config.apply_bounding_box,
    help='Applies bounding box during correction, if true')

parser.add_argument('--save_L2R', action='store_true',
    default=config.save_L2R,
    help='Saves acolite L2R data to output netcdf, if true')

parser.add_argument('--aquaverse_prod_level', type=int,
    default=config.aquaverse_prod_level,
    help='Level of aquaverse product produced. 1: rhos, 2: Rrs, 3: downstream products')

parser.add_argument('--append_ancillaries', action='store_true',
    default=config.append_ancillaries,
    help='Appends ancillaries to L2 product, if true')

#===================================
#    Data Extraction Parameters
#===================================
extract_parameters = parser.add_argument_group(
    'Data Extraction Parameters', 
    'Set any parameters associated with extracting data from scenes',
)

extract_parameters.add_argument('--extract_window', type=int, 
    default=config.extract_window,
    help='Pixels to extract around the center pixel (e.g. 1 -> 3x3 window)')

extract_parameters.add_argument('--exclude_window', type=int,
    default=config.exclude_window,
    help='Pixels to exclude around the center pixel (e.g. 1 -> 3x3 window)')
#===================================
#    Plotting Parameters
#===================================
plot_parameters = parser.add_argument_group(
    'Plot Parameters', 
    'Set any parameters associated with plotting data from scenes',
)

plot_parameters.add_argument('--fix_projection_Rrs', type=int, 
    default=config.fix_projection_Rrs,
    help='Fix projection of Rrs.')

plot_parameters.add_argument('--save_nc', type=int,
    default=config.save_nc,
    help='Whether or not to save the netcdf output locally.')

plot_parameters.add_argument('--save_nc_object_storage', type=int,
    default=config.save_nc_object_storage,
    help='Whether or not to save the netcdf output to object storage.')


plot_parameters.add_argument('--save_tif', type=int,
    default=config.save_tif,
    help='Whether or not to save the geotiff output locally.')


plot_parameters.add_argument('--plot_products', type=int, 
    default=config.plot_products,
    help='plot water quality products.')

plot_parameters.add_argument('--plot_Rrs', type=int, 
    default=config.plot_Rrs,
    help='plot Rrs comparison with aquaverse products.')

#===================================
#    Data Cleanup Parameters
#===================================
cleanup_parameters = parser.add_argument_group(
    'Cleanup Parameters', 
    'Set any parameters associated with removing unnecesary data from scenes',
)
cleanup_parameters.add_argument('--remove_L1_tile', type=bool, 
    default=config.remove_L1_tile,
    help='Removes the Level 1 file after correction')

cleanup_parameters.add_argument('--remove_L2_tile', type=bool, 
    default=config.remove_L2_tile,
    help='Removes the Level 2 file')

cleanup_parameters.add_argument('--remove_scene_folder', type=bool, 
    default=config.remove_scene_folder,
    help='Removes the entire scene folder')

def get_args(kwargs={}, use_cmdline=True, **kwargs2):
    kwargs2.update(kwargs)

    # Whether or not to use command line flags
    if use_cmdline: args = parser.parse_args()
    else:           args = parser.parse_args([])

    # Update parsed args with anything specifically passed to get_args
    for k, v in kwargs2.items():
        setattr(args, k, v)

    # Perform some clean up on various parameters
    args.ac_methods   = list(set(args.ac_methods))
    args.ac_path      = {ac: path for ac, path in args.ac_path}
    args.ac_kwargs    = {ac: {k:v for a,k,v in args.ac_kwargs if a == ac} for ac in set([v[0] for v in (args.ac_kwargs or [])])}
    args.insitu_path  = Path(args.insitu_path)
    args.output_path  = Path(args.output_path)

    if getattr(args, 'search_minute_window', None) is not None:
        args.search_day_window = None

    # Perform some validation checks
    for ac in args.ac_methods: 
        assert(Path(args.ac_path[ac]).exists()), f'Install path for {ac} does not exist at "{args.ac_path[ac]}"'
    for ds in args.datasets:
        assert(Path(args.insitu_path, ds).exists()), f'Dataset {ds} does not exist at "{Path(args.insitu_path, ds)}"'

    return args
