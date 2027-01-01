#!/usr/bin/env python3

import objc
from Foundation import NSError
from Photos import PHAsset, PHAssetMediaTypeImage
import threading

# Load the private PhotoLibraryServices framework
bundle = objc.loadBundle(
    "PhotoLibraryServices",
    bundle_path="/System/Library/PrivateFrameworks/PhotoLibraryServices.framework",
    module_globals=globals(),
)

# Look up PLMediaAnalysisServiceRequestAdapter class
PLMediaAnalysisServiceRequestAdapter = objc.lookUpClass("PLMediaAnalysisServiceRequestAdapter")

# Register metadata for the method so PyObjC knows how to handle the callbacks
objc.registerMetaDataForSelector(
    b"PLMediaAnalysisServiceRequestAdapter",
    b"requestAssetCaptionsOfTypes:forAssets:withOptions:progressHandler:completionHandler:",
    {
        "arguments": {
            2 + 3: {"type": b"@?"},  # progressHandler (block type)
            2 + 4: {  # completionHandler (block type)
                "callable": {
                    "retval": {"type": b"v"},
                    "arguments": {
                        0: {"type": b"^v"},  # block self
                        1: {"type": b"@"},  # results dictionary
                        2: {"type": b"@"},  # error
                    },
                }
            },
        }
    },
)

objc.registerMetaDataForSelector(
    b"PLMediaAnalysisServiceRequestAdapter",
    b"requestAssetHighlightCaptionsForAssets:withOptions:progressHandler:completionHandler:",
    {
        "arguments": {
            1 + 3: {"type": b"@?"},  # progressHandler (block type)
            1 + 4: {  # completionHandler (block type)
                "callable": {
                    "retval": {"type": b"v"},
                    "arguments": {
                        0: {"type": b"^v"},  # block self
                        1: {"type": b"@"},  # results dictionary
                        2: {"type": b"@"},  # error
                    },
                }
            },
        }
    },
)


def generate_caption_for_asset(assets, completion):
    """
    Generate an AI-powered caption for the given PHAsset (image only).

    :param assets:     A list of Photos.PHAsset instances pointing at still images.
    :param completion: A callable of the form (captions: List[str|None], errors: List[NSError|None]) -> None
    """
    # Get the image caption type
    caption_type = PLMediaAnalysisServiceRequestAdapter.mediaAnalysisTypeCaptionImage()
    # caption_type=4
    print(f"{caption_type=}")

    event = threading.Event()
    info = []

    # Define the completion handler function
    def _completion_handler(results, error):
        print(f"{results=} {error=}")
        if error is not None:
            completion(None, error)
            event.set()
            return

        # results is an NSDictionary<PHAsset, NSDictionary<NSString, id>>
        for asset in assets:
            # print(f"{results=}")
            caption = results.get(asset)
            info.append((caption, asset))
            if not caption:
                # Create a custom error since we didn't get results
                custom_error = NSError.errorWithDomain_code_userInfo_("com.osxphotos.caption", 1001, {"NSLocalizedDescription": "No caption result for asset"})
                completion(None, custom_error)
            else:
                completion(caption, None)
        event.set()
        print(f"{info=}")
        return

        # Pull out the caption text string

    text_key = PLMediaAnalysisServiceRequestAdapter.mediaAnalysisResultImageCaptionTextAttributeKey()
    print(f"{text_key=}")
    # caption = info.get(text_key)
    # completion(info.get("caption"), None)

    # Call the method to generate captions
    PLMediaAnalysisServiceRequestAdapter.requestAssetCaptionsOfTypes_forAssets_withOptions_progressHandler_completionHandler_(
        caption_type,  # caption type
        assets,       # assets array
        None,          # options (nil)
        None,          # progress handler (nil)
        _completion_handler,
    )
    # PLMediaAnalysisServiceRequestAdapter.requestAssetHighlightCaptionsForAssets_withOptions_progressHandler_completionHandler_(assets,None, None, _completion_handler)

    event.wait()


# Example usage
if __name__ == "__main__":
    print("Attempting to fetch a photo and generate a caption...")

    # Fetch a PHAsset - grab the first photo in the library
    assets = PHAsset.fetchAssetsWithMediaType_options_(PHAssetMediaTypeImage, None)
    if assets.count() == 0:
        print("❌ No photos found in your photo library")
        exit(1)

    print(f"Found {assets.count()} photos. Using the first one...")
    assets = [assets.objectAtIndex_(0), assets.objectAtIndex_(1), assets.objectAtIndex_(2), assets.objectAtIndex_(20000)]

    # Define completion handler
    def handle_result(caption, error):
        if error:
            print(f"❌ Caption generation failed: {error}")
        else:
            print(f"📝 Generated caption: {caption}")

    print("Requesting caption (this might take a moment)...")
    generate_caption_for_asset(assets, handle_result)

    # # Keep the script running until callback completes
    # from Foundation import NSRunLoop, NSDate
    # while True:
    #     NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.1))
