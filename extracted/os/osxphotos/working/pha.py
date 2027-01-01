"""PhotoAnalysis"""

from __future__ import annotations

from typing import Any

import objc
from Foundation import NSURL


class PHAManager:
    ...


# Load the PhotoAnalysis private framework
objc.loadBundle(
    "PHAManager",
    bundle_path=objc.pathForFramework(
        "/System/Library/PrivateFrameworks/PhotoAnalysis.framework/"
    ),
    module_globals=globals(),
)

if __name__ == "__main__":
    library_path = "/users/rhet/Pictures/Test-13.0.0.photoslibrary"
    # library_path = "/users/rhet/Pictures/Photos Library.photoslibrary"
    pha = PHAManager.alloc().initWithPhotoLibraryURL_executive_(
        NSURL.fileURLWithPath_(library_path), None
    )
    print(pha.libraryURL())
    print(pha.isReadyForAnalysis())
    print(pha.statusAsDictionary())
    print(pha.photoAnalysisWorkersByType())
    print(pha.triggerBackgroundActivity())
    print(pha.photosIsConnected())
