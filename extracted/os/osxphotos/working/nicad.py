""" Example showing how to use a custom function for osxphotos {function} template 
    Use:  osxphotos export /path/to/export --filename "{function:/path/to/nicad.py::nicad}"

    You may place more than one template function in a single file as each is called by name using the {function:file.py::function_name} format

    This template function implements a solution to the question asked in:
    https://github.com/RhetTbull/osxphotos/discussions/1328
"""
from __future__ import annotations

import datetime
import os
import pathlib
import sys
from typing import Optional, Union

from osxphotos import PhotoInfo
from osxphotos.cli.kvstore import kvstore
from osxphotos.export_db import ExportDB
from osxphotos.phototemplate import RenderOptions

# store for UUIDs of previously exported photos
KVSTORE = "osxphotos_exported_photos"

# pre-load the kvstore so it's ready when the function is called with all previously exported photos
# this could be moved to separate script that is run once to pre-populate the kvstore
# or you could delete this part of the code after the first run
# this is only needed if exporting into a previously exported directory
# otherwise the kvstore will be updated automatically during export
LOCAL_MEDIA = os.getenv("LOCAL_MEDIA")
if not LOCAL_MEDIA:
    print("LOCAL_MEDIA environment variable not set!")
    sys.exit(1)

EXPORT_DIR = pathlib.Path(LOCAL_MEDIA) / "Photos" / "Apple"
if not os.path.isdir(EXPORT_DIR):
    print("Export directory does not exist!")
    sys.exit(1)

EXPORT_DB = EXPORT_DIR / ".osxphotos_export.db"
if EXPORT_DB.exists():
    # get list of all previously exported photo uuids
    uuids = ExportDB(EXPORT_DB, EXPORT_DIR).get_previous_uuids()
else:
    uuids = []

# write list of uuids to a key/value store so we can check if a photo has been previously exported
kv = kvstore(KVSTORE)
for uuid in uuids:
    if uuid not in kv:
        kv[uuid] = datetime.datetime.now().isoformat()
kv.close()


def nicad(
    photo: PhotoInfo, options: RenderOptions, args: Optional[str] = None, **kwargs
) -> Union[list[str], str]:
    """example function for {function} template; intended to be used as a template function with --directory

    Args:
        photo: osxphotos.PhotoInfo object
        options: osxphotos.phototemplate.RenderOptions object
        args: optional str of arguments passed to template function
        **kwargs: not currently used, placeholder to keep functions compatible with possible changes to {function}

    Returns:
        str or list of str of values that should be substituted for the {function} template
    """

    directories = []

    if not photo.intrash:
        # every photo not in trash also gets exported to main "All" directory
        rendered, _ = photo.render_template("{created.year}/{created.mm}/{created.dd}")
        export_by_date = rendered[0]
        directories.append(f"All/{export_by_date}")

    if photo.intrash:
        directories.append("Deleted")

    if photo.favorite:
        directories.append("Favorites")

    # no way of knowing if photo is new or not so need to maintain state of new photos
    # this is done with a key/value store (simple SQLite database stored in ~/.local/share)
    # using a helper function provided by osxphotos
    kv = kvstore(KVSTORE)
    if photo.uuid not in kv:
        # store the date photo was exported so we can check if needed
        kv[photo.uuid] = datetime.datetime.now().isoformat()
        directories.append("New")

    return directories
