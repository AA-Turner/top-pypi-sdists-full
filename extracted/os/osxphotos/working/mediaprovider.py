import objc
import Photos
from Foundation import NSURL


class PXPhotoKitUIMediaProvider:
    ...


# Load the CloudPhotoLibrary private framework
objc.loadBundle(
    "PXPhotoKitUIMediaProvider",
    bundle_path=objc.pathForFramework(
        "/System/Library/PrivateFrameworks/PhotosUICore.framework"
    ),
    module_globals=globals(),
)

manager = Photos.PHImageManager.alloc().init()
media = PXPhotoKitUIMediaProvider.alloc().initWithImageManager_library_(
    manager, "/users/rhet/Pictures/Test-13.0.0.photoslibrary"
)
