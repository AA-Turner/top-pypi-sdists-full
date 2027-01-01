import logging
import os
import pathlib
import urllib
from plistlib import load as plistload

import CoreFoundation

logger = logging.getLogger("photokit")


def is_referenced_library():
    """returns the path to the last opened Photos library
    If a library has never been opened, returns None"""
    plist_file = pathlib.Path(
        str(pathlib.Path.home())
        + "/Library/Containers/com.apple.Photos/Data/Library/Preferences/com.apple.Photos.plist"
    )
    if plist_file.is_file():
        with open(plist_file, "rb") as fp:
            pl = plistload(fp)
    else:
        logger.debug(f"could not find plist file: {str(plist_file)}")
        return None

    print(pl)
    # get the IPXDefaultLibraryURLBookmark from com.apple.Photos.plist
    # this is a serialized CFData object
    photosurlref = pl.get("IPXDefaultImportUseReferencedImport")
    print(photosurlref)


if __name__ == "__main__":
    print(is_referenced_library())
