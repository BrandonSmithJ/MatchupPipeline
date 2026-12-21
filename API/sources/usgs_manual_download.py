# -*- coding: utf-8 -*-
import sys
import requests
import argparse


def main():
    # Args
    parser = argparse.ArgumentParser()
    parser.add_argument('--tile_file', '--tiles_file', '--tiles', dest='tile_file',help='File containing tile IDs')
    parser.add_argument('--tile',help='Single tile ID (e.g., 015033 or 18SUJ)')
    parser.add_argument('--start',help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end',help='End date (YYYY-MM-DD)')
    parser.add_argument('--scene_id',help='Single scene ID')
    parser.add_argument('--scene_id_file', '--scenes_file', '--scenes', dest='scene_id_file',help='File containing scene IDs')
    parser.add_argument('--redownload', action='store_true',help='Force redownload of existing scenes')

    args = parser.parse_args()
    params = {}
    if args.tile_file:
        params['tile_file'] = args.tile_file
    if args.tile:
        params['tile'] = args.tile
    if args.start:
        params['start'] = args.start
    if args.end:
        params['end'] = args.end
    if args.scene_id:
        params['scene_id'] = args.scene_id
    if args.scene_id_file:
        params['scene_id_file'] = args.scene_id_file
    if args.redownload:
        params['redownload'] = 'true'

    # Validate required parameters for each mode
    has_tile_file = args.tile_file is not None
    has_tile = args.tile is not None
    has_scene_id = args.scene_id is not None
    has_scene_id_file = args.scene_id_file is not None

    if not (has_tile_file or has_tile or has_scene_id or has_scene_id_file):
        parser.error("Must provide one of: --tile_file, --tile, --scene_id, or --scene_id_file")
    if (has_tile_file or has_tile) and not (args.start and args.end):
        parser.error("--start and --end required when using --tile_file or --tile")



    server_url = 'http://localhost:7575/manual/'
    response = requests.post(server_url, data=params)
    print(response.json())


if __name__ == '__main__':
    main()
