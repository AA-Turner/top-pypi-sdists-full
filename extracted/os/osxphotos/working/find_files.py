import os
import timeit
from pathlib import Path


def find_files_scandir(filepath, start_str, ignore_ext=None):
    """Using os.scandir with manual prefix matching."""
    matching_files = []

    if ignore_ext is not None:
        ignore_ext = ignore_ext if ignore_ext.startswith(".") else f".{ignore_ext}"
        ignore_ext = ignore_ext.lower()

    with os.scandir(filepath) as entries:
        for entry in entries:
            if entry.is_file(follow_symlinks=False) and entry.name.startswith(start_str):
                if ignore_ext is not None:
                    _, ext = os.path.splitext(entry.name)
                    if ext.lower() == ignore_ext:
                        continue
                matching_files.append((entry.path, entry.stat().st_size))

    matching_files.sort(key=lambda x: x[1], reverse=True)
    return [Path(p) for p, _ in matching_files]  # Fixed: unpack tuple


def find_files_glob(filepath, start_str, ignore_ext=None):
    """Using Path.glob for matching."""
    if ignore_ext is not None:
        ignore_ext = ignore_ext if ignore_ext.startswith(".") else f".{ignore_ext}"
        ignore_ext = ignore_ext.lower()

    filepath = Path(filepath)
    matching_files = []

    for f in filepath.glob(f"{start_str}*"):
        if f.is_file():
            if ignore_ext is not None and f.suffix.lower() == ignore_ext:
                continue
            matching_files.append((f, f.stat().st_size))

    matching_files.sort(key=lambda x: x[1], reverse=True)
    return [p for p, _ in matching_files]


def find_files_listdir(filepath, start_str, ignore_ext=None):
    """Using os.listdir - just gets names, no metadata."""
    if ignore_ext is not None:
        ignore_ext = ignore_ext if ignore_ext.startswith(".") else f".{ignore_ext}"
        ignore_ext = ignore_ext.lower()

    matching_files = []

    for name in os.listdir(filepath):
        if name.startswith(start_str):
            full_path = os.path.join(filepath, name)
            if os.path.isfile(full_path):
                if ignore_ext is not None:
                    _, ext = os.path.splitext(name)
                    if ext.lower() == ignore_ext:
                        continue
                matching_files.append((full_path, os.path.getsize(full_path)))

    matching_files.sort(key=lambda x: x[1], reverse=True)
    return [Path(p) for p, _ in matching_files]  # Fixed: unpack tuple


def benchmark(directory, prefix, ignore_ext=None, iterations=100):
    """Benchmark all three approaches."""
    print(f"Benchmarking: directory='{directory}', prefix='{prefix}', iterations={iterations}")
    print(f"Ignore extension: {ignore_ext}")
    print("-" * 60)

    # Verify they all return the same results
    result_scandir = find_files_scandir(directory, prefix, ignore_ext)
    result_glob = find_files_glob(directory, prefix, ignore_ext)
    result_listdir = find_files_listdir(directory, prefix, ignore_ext)

    print(f"Files found: {len(result_scandir)}")

    if result_scandir != result_glob or result_scandir != result_listdir:
        print("WARNING: Results differ!")
        print(f"  scandir: {result_scandir}")
        print(f"  glob:    {result_glob}")
        print(f"  listdir: {result_listdir}")
    else:
        print("All methods return identical results ✓")

    print("-" * 60)

    # Benchmark each
    time_scandir = timeit.timeit(lambda: find_files_scandir(directory, prefix, ignore_ext), number=iterations)
    print(f"scandir:  {time_scandir:.4f}s total, {time_scandir / iterations * 1000:.3f}ms per call")

    time_glob = timeit.timeit(lambda: find_files_glob(directory, prefix, ignore_ext), number=iterations)
    print(f"glob:     {time_glob:.4f}s total, {time_glob / iterations * 1000:.3f}ms per call")

    time_listdir = timeit.timeit(lambda: find_files_listdir(directory, prefix, ignore_ext), number=iterations)
    print(f"listdir:  {time_listdir:.4f}s total, {time_listdir / iterations * 1000:.3f}ms per call")

    print("-" * 60)
    fastest = min(time_scandir, time_glob, time_listdir)
    print(f"scandir:  {time_scandir / fastest:.2f}x")
    print(f"glob:     {time_glob / fastest:.2f}x")
    print(f"listdir:  {time_listdir / fastest:.2f}x")


if __name__ == "__main__":
    # Adjust these for your test
    TEST_DIR = "/Users/rhet/Pictures/Photos Library.photoslibrary/resources/derivatives/E"
    PREFIX = "EFF9884D-D0D7-4B41-8DE9-56220C840F25"
    IGNORE_EXT = ".THM"  # or '.THM'

    benchmark(TEST_DIR, PREFIX, IGNORE_EXT, iterations=1000)
