import os
import sys


def is_smbfs_path(path):
    path_device = os.stat(path).st_dev
    mounts = os.popen("mount").readlines()
    for mount in mounts:
        if "(smbfs" in mount:
            mnt_device = os.stat(mount.split(" ")[2]).st_dev
            if mnt_device == path_device:
                return True
    return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <file path>")
        sys.exit(1)
    filepath = sys.argv[1]
    print(is_smbfs_path(filepath))
