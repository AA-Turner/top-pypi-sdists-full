import copy
import threading

import objc
import Photos
from Foundation import NSURL, NSArray, NSObject, NSString


class PhotoKitError(Exception):
    """Base class for exceptions in this module."""

    pass


class PhotoKitFetchFailed(PhotoKitError):
    """Exception raised for errors in the input."""

    pass


class PhotoKitExportError(PhotoKitError):
    """Exception raised if unable to export asset."""

    pass


def from_path(path):
    # PHPhotoLibrary = objc.lookUpClass("PHPhotoLibrary")
    Photos.PHPhotoLibrary.enableMultiLibraryMode()

    return Photos.PHPhotoLibrary.alloc().initWithPhotoLibraryURL_type_(
        NSURL.fileURLWithPath_(path), 0
    )


def fetch_assets(library: Photos.PHPhotoLibrary, uuid_list: list[str]):
    """fetch PHAssets with uuids in uuid_list

    Args:
        uuid_list: list of str (UUID of image assets to fetch)

    Returns:
        list of PhotoAsset objects

    Raises:
        PhotoKitFetchFailed if fetch failed
    """

    # pylint: disable=no-member
    with objc.autorelease_pool():
        uuid_array = NSArray.arrayWithArray_(uuid_list)
        fetch_object = NSString.stringWithString_("Asset")
        # objc.registerMetaDataForSelector(
        #     b"PHPhotoLibrary",
        #     b"fetchPHObjectsForUUIDs:entityName:",
        #     {
        #         "arguments": {
        #             0: {"type": objc._C_ID, "type_modifier": objc._C_IN},
        #             1: {"type": objc._C_ID, "type_modifier": objc._C_IN}
        #         },
        #         "retval": {"type": objc._C_ID}
        #     },
        # )

        if assets := library.fetchPHObjectsForUUIDs_entityName_(
            uuid_array, fetch_object
        ):
            return assets
        else:
            raise PhotoKitFetchFailed(
                f"Fetch did not return result for uuid_list {uuid_list}"
            )


def asset_resources(asset: Photos.PHAsset) -> list[Photos.PHAssetResource]:
    resources = Photos.PHAssetResource.assetResourcesForAsset_(asset)
    return [resources.objectAtIndex_(idx) for idx in range(resources.count())]


class PHAssetResourceData:
    """Simple class to hold data from
    requestDataForAssetResource:options:dataReceivedHandler:completionHandler:
    """

    def __init__(self):
        self.data = b""


def asset_request_resource_data(asset, resource: Photos.PHAssetResource) -> bytes:
    """Request asset resource data (either photo or video component)

    Args:
        resource: PHAssetResource to request

    Raises:
    """

    with objc.autorelease_pool():
        resource_manager = Photos.PHAssetResourceManager.defaultManager()
        options = Photos.PHAssetResourceRequestOptions.alloc().init()
        options.setNetworkAccessAllowed_(True)

        requestdata = PHAssetResourceData()
        event = threading.Event()

        def handler(data):
            """result handler for requestImageDataAndOrientationForAsset_options_resultHandler_
            all returned by the request is set as properties of nonlocal data (Fetchdata object)
            """

            nonlocal requestdata

            requestdata.data += data

        def completion_handler(error):
            if error:
                raise PhotoKitExportError("Error requesting data for asset resource")
            event.set()

        resource_manager.requestDataForAssetResource_options_dataReceivedHandler_completionHandler_(
            resource, options, handler, completion_handler
        )

        event.wait()

        # not sure why this is needed -- some weird ref count thing maybe
        # if I don't do this, memory leaks
        data = copy.copy(requestdata.data)
        del requestdata
        return data


path = "/Users/rhet/Pictures/Photos Library.photoslibrary"
library = from_path(path)
print(library)
assets = fetch_assets(
    library,
    ["E4B5016E-AF92-41D0-BDF3-7E82A60DDF8F"],
)
print(assets)
for asset in assets:
    print(asset_resources(asset))

options = Photos.PHFetchOptions.alloc().init()

is_system_library = library.isSystemPhotoLibrary()
print(is_system_library)

assets = library.fetchAllObjectsForEntityName_sortDescriptors_error_(
    "Asset", None, None
)
