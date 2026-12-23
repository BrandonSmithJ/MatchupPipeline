from .BaseSource import BaseSource
from ...utils import Location, DatetimeRange, get_credentials, decompress

from datetime import datetime as dt
from datetime import timedelta
from pathlib import Path 
from typing import Union 

import os
import time
import requests
from requests.auth import HTTPBasicAuth

DEFAULT_ASSET_TYPE = "ortho_analytic_8b" #"basic_analytic_8b" #"ortho_analytic_8b_sr"
def get_planet_scenes(
    sensor, 
    start, 
    end, 
    min_cloud_cover=0, 
    max_cloud_cover=100, 
    bbox="-71.38,41.87,-71.37,41.88", 
    asset_type=DEFAULT_ASSET_TYPE #"ortho_analytic_8b_sr"
):
    """ Helper function to query the Planet Data API """
    
    # Try fetching via utility, fallback to environment variable
    try:
        API_KEY = get_credentials('planet')
    except (ImportError, KeyError, TypeError):
        API_KEY = os.environ.get("PL_API_KEY")
        
    if not API_KEY:
        raise ValueError("Planet API key not found. Please set PL_API_KEY.")
    
    auth = HTTPBasicAuth(API_KEY, "")

    # Convert w,s,e,n string back to floats for GeoJSON Polygon format
    w, s, e, n = [float(x) for x in bbox.split(',')]
    geojson_geometry = {
        "type": "Polygon",
        "coordinates": [
            [[w, s], [e, s], [e, n], [w, n], [w, s]]
        ]
    }

    # --- THE FIX: Map 'SD' to Planet's required item_type and instrument ---
    if sensor == 'SD':
        item_type = "PSScene"
        instrument = "PSB.SD"
    else:
        item_type = "PSScene"  # Default fallback
        instrument = None

    # Planet uses decimals (0.0 - 1.0) for cloud cover, so divide by 100
    config_filters = [
        {
            "type": "GeometryFilter", 
            "field_name": "geometry", 
            "config": geojson_geometry
        },
        {
            "type": "DateRangeFilter", 
            "field_name": "acquired", 
            "config": {
                "gte": f"{start}T00:00:00.000Z", 
                "lte": f"{end}T23:59:59.999Z"
            }
        },
        {
            "type": "RangeFilter", 
            "field_name": "cloud_cover", 
            "config": {
                "gte": min_cloud_cover / 100.0,
                "lte": max_cloud_cover / 100.0
            }
        },
        {
            "type": "PermissionFilter", 
            "config": [f"assets.{asset_type}:download"]
        }
    ]

    # Append the instrument filter if we are looking for SuperDove ('SD')
    if instrument:
        config_filters.append({
            "type": "StringInFilter",
            "field_name": "instrument",
            "config": [instrument]
        })

    search_payload = {
        "item_types": [item_type],
        "filter": {
            "type": "AndFilter",
            "config": config_filters
        }
    }

    print(f"Querying Planet API for {sensor} ({item_type}) imagery of {bbox}, from {start} to {end}")
    
    search_res = requests.post(
        "https://api.planet.com/data/v1/quick-search",
        auth=auth,
        json=search_payload
    )
    
    # Catch HTTP errors and print the Planet API's reason for the failure
    try:
        search_res.raise_for_status()
    except requests.exceptions.HTTPError as e:
        print(f"Planet API Error Response: {search_res.text}")
        raise e

    features = search_res.json().get("features", [])
    
    # Return dictionary of {scene_id: assets_url}
    dictionary_out = {f["id"]: f["_links"]["assets"] for f in features}
    print("Found: ", len(dictionary_out), 'for: ', start, end)
    
    return dictionary_out


def PlanetDownloadManager(assets_url, sceneID, destination_path, asset_type=DEFAULT_ASSET_TYPE, suffix='_1B_AnalyticMS_8b.tif'):
    """ Helper function to activate, poll, and download the Planet asset """
    
    try:
        API_KEY = get_credentials('planet')
    except:
        API_KEY = os.environ.get("PL_API_KEY")
    auth = HTTPBasicAuth(API_KEY, "")

    # 1. Get Assets
    assets_res = requests.get(assets_url, auth=auth)
    assets_res.raise_for_status()
    assets = assets_res.json()

    if asset_type not in assets:
        raise KeyError(f"{asset_type} not available for {sceneID}. Available: {list(assets.keys())}")

    # 2. Activate the asset
    print(f"Activating {asset_type} for {sceneID}...")
    activate_url = assets[asset_type]["_links"]["activate"]
    requests.post(activate_url, auth=auth).raise_for_status()

    # 3. Poll for active status (Max 15 minutes)
    max_retries = 90
    attempts = 0
    download_url = None
    
    while attempts < max_retries:
        status_res = requests.get(assets_url, auth=auth).json()
        status = status_res[asset_type]["status"]
        print(f"   -> Status (attempt {attempts+1}/{max_retries}): {status}")
        if status == "active":
            download_url = status_res[asset_type]["location"]
            break
        time.sleep(10)
        attempts += 1
    else:
        raise TimeoutError(f"Asset activation timed out for {sceneID}.")

    # 4. Stream Download
    out_file = Path(destination_path) / f"{sceneID}{suffix}"
    print(f"Downloading to {out_file}...")
    
    with requests.get(download_url, stream=True) as r:
        r.raise_for_status()
        with open(out_file, "wb") as file:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

    assert os.path.isfile(out_file)
    return out_file


class planet(BaseSource):
    """
    API to search and download Planet imagery via Data API v1
    """
    valid_dates = { 
        # Dove/SuperDove data spans back to roughly 2018 depending on the exact constellation
        'SD': (dt(2018, 1, 1), dt.now()), 
    }

    valid_sensors = {
        'SD': 'SD'  # PlanetScope Scene
    }

    def __init__(self, *args, **kwargs):
        BaseSource.__init__(self, *args, **kwargs)

    def _tqdm(self, **kwargs):
        """ Ensure progress bars created are removed """
        kwargs.update({'leave': False})
        return super()._tqdm(**kwargs)

    def search_scenes(self, 
        sensor          : str,            # Sensor to search scenes for 
        location        : Location,       # Object representing location to search at
        dt_range        : DatetimeRange,  # Object representing start & end datetime to search between
        limit           : int = 1000,     # Max number of results returned
        max_cloud_cover : int = 100,      # Max cloud cover in percent (1-100)
        tileID          : str = None,
        **kwargs,                         # Any other keyword arguments
    ) -> dict:                            # Return a dictionary of found scenes: {scene_id: scene_detail_dict}
        """ Search the Planet Data API for valid scenes """
        self.check_sensor(sensor)
        
        # Avoid unnecessary search; skip dates prior to first data for sensor
        if not self.dates_available(sensor, dt_range): return {}

        start_date = dt_range.strftime(fmt="%Y-%m-%d")[0]
        end_date = dt_range.strftime(fmt="%Y-%m-%d")[1]
        
        # Get bounding box string "w,s,e,n"
        bbox_str = ','.join([str(i) for i in location.get_bbox(order='wsen')])

        scenes = get_planet_scenes(
            sensor=sensor,
            start=start_date,
            end=end_date,
            min_cloud_cover=0,
            max_cloud_cover=max_cloud_cover,
            bbox=bbox_str,
            asset_type=kwargs.get("asset_type", DEFAULT_ASSET_TYPE)# "ortho_analytic_8b_sr")
        )
        
        return scenes 

    def download_scene(self, 
        sensor        : str,              # Sensor which created this scene
        scene_id      : str,              # ID of the scene to download
        scene_details : str,              # Planet assets URL (passed from search_scenes dictionary)
        scene_folder  : Union[Path, str], # Folder which holds all downloaded scenes
        overwrite     : bool = False,     # Whether to overwrite an already existing file
    ) -> Path:                            # Return path to the downloaded scene
        """ Activate and download the requested scene from Planet """
        
        complete, output = self.get_output(scene_folder, scene_id, overwrite)
        
        suffix = '_1B_AnalyticMS_8b_metadata.xml'
        #asset_type = "basic_analytic_8b" #"ortho_analytic_8b_sr" # Could also be passed through kwargs/global_config
        base_asset = DEFAULT_ASSET_TYPE
        xml_asset = f"{base_asset}_xml"  
        if not complete:
            # Download the asset 
            downloaded_file = PlanetDownloadManager(
                assets_url=scene_details,
                sceneID=scene_id,
                destination_path=output,
                asset_type=base_asset,
                suffix='_1B_AnalyticMS_8b.tif'
            )

            # 2. Download the XML Metadata
            print(f"--- Fetching XML Metadata for {scene_id} ---")
            PlanetDownloadManager(
                assets_url=scene_details,
                sceneID=scene_id,
                destination_path=output,
                asset_type=xml_asset,
                suffix='_1B_AnalyticMS_8b_metadata.xml'
            ) 
            # Create the .complete flag file so pipeline knows it finished
            output.joinpath('.complete').touch()
            
        return output.joinpath(f'{scene_id}{suffix}')
