#!/usr/bin/env python3
"""Example usage of set_file_dates function"""

import datetime
import tempfile

from osxphotos.fileutil import FileDateType, set_file_dates

# Create a temporary file for demonstration
with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
    tmp.write(b"Example file content")
    filepath = tmp.name

print(f"Created temporary file: {filepath}")

# Example 1: Set only creation date
creation_date = datetime.datetime(2020, 1, 1, 12, 0, 0)
result = set_file_dates(filepath, creation_date, FileDateType.CREATION)
print(f"Set creation date: {result}")

# Example 2: Set only modification date
mod_date = datetime.datetime(2021, 6, 15, 14, 30, 0)
result = set_file_dates(filepath, mod_date, FileDateType.MODIFICATION)
print(f"Set modification date: {result}")

# Example 3: Set only access date
access_date = datetime.datetime(2022, 12, 25, 10, 0, 0)
result = set_file_dates(filepath, access_date, FileDateType.ACCESS)
print(f"Set access date: {result}")

# Example 4: Set both creation and modification dates
combined_date = datetime.datetime(2023, 3, 1, 9, 0, 0)
result = set_file_dates(
    filepath, combined_date, FileDateType.CREATION | FileDateType.MODIFICATION
)
print(f"Set creation & modification dates: {result}")

# Example 5: Set all three dates at once
all_date = datetime.datetime(2024, 1, 1, 0, 0, 0)
result = set_file_dates(
    filepath,
    all_date,
    FileDateType.CREATION | FileDateType.MODIFICATION | FileDateType.ACCESS,
)
print(f"Set all three dates: {result}")

# Example 6: Default behavior (sets creation date only)
default_date = datetime.datetime(2025, 1, 1, 0, 0, 0)
result = set_file_dates(filepath, default_date)  # Defaults to FileDateType.CREATION
print(f"Set creation date (default): {result}")

# Clean up
import os

os.unlink(filepath)
print(f"Cleaned up temporary file")
