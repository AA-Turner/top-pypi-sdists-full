"""Get model version for a Photos.sqlite database"""

import sys

from osxphotos.photosdb import get_model_version

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: get_db_version.py /path/to/Photos.sqlite")
        sys.exit(1)

    db_path = sys.argv[1]
    version = get_model_version(db_path)
    print(version)
