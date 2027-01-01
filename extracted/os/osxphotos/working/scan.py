"""Test os.stat vs scandir on an osxphotos export"""

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import osxphotos

def scan_directory(path):
    """Scan a single directory and return file info"""
    print(path)
    results = []
    try:
        with os.scandir(path) as entries:
            subdirs = []
            for entry in entries:
                try:
                    if entry.is_file(follow_symlinks=False):
                        st = entry.stat()
                        results.append((entry.path, st.st_size, st.st_mtime))
                    elif entry.is_dir(follow_symlinks=False):
                        subdirs.append(entry.path)
                except OSError:
                    pass  # Skip inaccessible files
            return results, subdirs
    except OSError:
        return results, []

def parallel_walk(root_path, max_workers=20):
    """Walk directory tree with parallel scanning"""
    all_files = []
    to_scan = [root_path]

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        while to_scan:
            # Scan current batch of directories in parallel
            futures = {executor.submit(scan_directory, d): d for d in to_scan}
            to_scan = []

            for future in futures:
                files, subdirs = future.result()
                all_files.extend(files)
                to_scan.extend(subdirs)

    return all_files

def main():
    if not len(sys.argv) == 3:
        print("Usage: python scan.py <exportdb> <export_dir>")
        sys.exit(1)
    export_db_path = sys.argv[1]
    export_dir = sys.argv[2]


    # open export db
    exportdb = osxphotos.ExportDB(export_db_path, export_dir=export_dir)
    print(f"Reading files from export database: {exportdb.path}")
    conn = exportdb.connection
    files = [x[0] for x in conn.execute("SELECT filepath FROM export_data").fetchall()]

    print("Using parallel walk")
    start_t = time.time()
    parallel_files = parallel_walk(export_dir)
    end_t = time.time()
    print(f"Parallel walk: {end_t - start_t} seconds")

    print(f"Processing {len(files)} files")
    start_t = time.time()
    for file in files:
        file = os.path.join(export_dir, file)
        try:
            os.stat(file)
        except FileNotFoundError:
            pass
    end_t = time.time()
    print(f"os.stat: {end_t - start_t} seconds")



if __name__ == "__main__":
    main()
