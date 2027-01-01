"""Print out JSON for adjustments info for selected photos

Run with: osxphotos run adjustments.py
"""

from __future__ import annotations

import json

import osxphotos
from osxphotos.cli import selection_command


@selection_command
def adjustments(photos: list[osxphotos.PhotoInfo], **kwargs):
    """Prints out the adjustments info, if any, for each selected photo as JSON."""

    json_data = []
    for photo in photos:
        data = {
            "uuid": photo.uuid,
            "filename": photo.original_filename,
            "hasadjustments": photo.hasadjustments,
        }
        if photo.adjustments:
            data |= photo.adjustments.asdict()
            data.pop("data")  # remove the raw data field
        json_data.append(data)
    print(json.dumps(json_data, indent=4))


if __name__ == "__main__":
    adjustments()
