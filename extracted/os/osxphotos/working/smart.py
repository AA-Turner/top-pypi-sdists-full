import objc
from Foundation import NSData, NSPredicate, NSError
from Photos import PHPhotoLibrary

# Load PhotoLibraryServices framework
PhotoLibraryServices = objc.loadBundle(
    'PhotoLibraryServices',
    bundle_path='/System/Library/PrivateFrameworks/PhotoLibraryServices.framework',
    module_globals=globals()
)

# Import the required Objective-C classes
PLQueryHandler = objc.lookUpClass('PLQueryHandler')
PLPhotoLibrary = objc.lookUpClass('PLPhotoLibrary')
PLQuery = objc.lookUpClass('PLQuery')
NSFetchRequest = objc.lookUpClass('NSFetchRequest')

def fetch_smart_album_assets(user_query_data: bytes):
    """
    Fetch assets from a smart album given the query data using PhotoLibraryServices private APIs.

    Args:
        user_query_data (bytes): The query data blob from the user smart album.

    Returns:
        list: A list of fetched assets or an empty list if an error occurs.
    """

    # Ensure user query data is valid
    if not user_query_data:
        print("Error: No query data provided.")
        return []

    try:
        # Step 1: Get shared PLPhotoLibrary from PHPhotoLibrary
        photo_library = PHPhotoLibrary.sharedPhotoLibrary()
        pl_photo_library = photo_library.photoLibrary()

        if not pl_photo_library:
            print("Error: Failed to get PLPhotoLibrary instance.")
            return []

        # Step 2: Construct PLQuery from userQueryData
        ns_data = NSData.dataWithBytes_length_(user_query_data, len(user_query_data))
        query = PLQueryHandler.constructQueryFromData_(ns_data)

        if not query:
            print("Error: Failed to construct query from data.")
            return []

        # Step 3: Generate NSPredicate from PLQuery
        predicate = PLQueryHandler.predicateForQuery_inLibrary_changeDetectionCriteria_(
            query, pl_photo_library, None
        )

        if not predicate:
            print("Error: Failed to create predicate for query.")
            return []

        # Step 4: Fetch assets using the NSPredicate
        managed_object_context = pl_photo_library.managedObjectContext()
        fetch_request = NSFetchRequest.fetchRequestWithEntityName_("Asset")
        fetch_request.setPredicate_(predicate)

        results = managed_object_context.executeFetchRequest_error_(fetch_request, None)
        print(f"{results=}")
        return

        if err:
            print(f"Error fetching assets: {err.localizedDescription()}")
            return []

        return fetched_assets

    except Exception as e:
        print(f"An exception occurred: {e}")
        return []



# Example usage
if __name__ == "__main__":
    # Assume user_query_data is retrieved from the Album table
    import sqlite3
    db = sqlite3.connect("/Users/rhet/Pictures/Photos Library.photoslibrary/database/Photos.sqlite")
    cursor = db.cursor()
    cursor.execute("SELECT ZUSERQUERYDATA FROM ZGENERICALBUM WHERE Z_PK = 1466;")
    user_query_data = cursor.fetchone()[0]
    print(f"{user_query_data=}")

    assets = fetch_smart_album_assets(user_query_data)
    if assets:
        print(f"Fetched {len(assets)} assets.")
    else:
        print("No assets found or an error occurred.")
