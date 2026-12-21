import tarfile, os, shutil

def extract_single_file(tar_path, file_to_extract, dest_dir="."):
    """
    Extracts a single specific file from a .tar, .tar.gz, .tar.bz2, or .tar.xz archive.
    """
    MTL_file = dest_dir+file_to_extract
    if os.path.exists(MTL_file):
        print(MTL_file, 'already exists!')
        return 

    try:
        # Open the archive ('r:*' automatically handles compression like gz, bz2, xz)
        with tarfile.open(tar_path, "r:*") as tar:
            # Extract the specific file to the target destination
            tar.extract(member=file_to_extract, path=dest_dir)
            print(f"Successfully extracted '{file_to_extract}' to '{dest_dir}'")
            
    except KeyError:
        print(f"Error: '{file_to_extract}' was not found in the archive.")
    except Exception as e:
        print(f"An error occurred: {e}")

def find_scene_time(scene_id):
    suffix = ".tar.gz"
    tar_path = f"/tis/stream/data/{scene_id}{suffix}"
    if not os.path.exists(tar_path):
        print(f"{tar_path} does not exist")
        suffix = ".tar"
        tar_path = f"/tis/stream/data/{scene_id}{suffix}"
        if not os.path.exists(tar_path):
            print("tar does not exist!")
            return

    dest_dir = "/tis/m2cross/scratch/f003/roshea/AERONET/MTLs/"

    file_to_extract = f"{scene_id}_MTL.txt"

    MTL_file = dest_dir+file_to_extract

    tar_path_local = f"{dest_dir}/tiles/{scene_id}{suffix}"

    def extract_time_MTL(MTL_file):
        with open(MTL_file, "r") as file:
            for line in file:
                if "SCENE_CENTER_TIME" in line:
                # Split by '=' and remove whitespace or newlines
                    time_string = line.split("=")[1].strip()
                    time_string = time_string.replace("\"","").split('.')[0]
                    print(time_string)
        return time_string

    if not os.path.exists(MTL_file):
        if not os.path.exists(tar_path_local):
            print(f"Copying to {tar_path_local}")
            shutil.copy(tar_path, tar_path_local)
        else:
            print(tar_path_local, " already exists!")
    else:
        print(MTL_file, " already exists!")

    extract_single_file(tar_path_local, file_to_extract, dest_dir=dest_dir)
    time_string = extract_time_MTL(MTL_file)

    if os.path.exists(tar_path_local):
        print(f"Removing: {tar_path_local}")
        os.remove(tar_path_local)

    return time_string
#scene_id = 'LC09_L1TP_015033_20230527_20230601_02_T1'
#find_scene_time(scene_id)
