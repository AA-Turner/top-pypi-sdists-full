"""Test comparison of two libraries"""

from osxphotos.compare_libraries import compare_photos_libraries
from osxphotos.photoinfo import PhotoInfo
from osxphotos.photosdb import PhotosDB

library_a = "/Users/rhet/code/osxphotos/tests/Test-13.5.1-compare-1.photoslibrary"
library_b = "/Users/rhet/code/osxphotos/tests/Test-13.5.1-compare-2.photoslibrary"

db_a = PhotosDB(dbfile=library_a)
db_b = PhotosDB(dbfile=library_b)


def diff_func(a: PhotoInfo, b: PhotoInfo):
    # return difference in keywords, if any
    kw_a = set(a.keywords)
    kw_b = set(b.keywords)
    return kw_a.symmetric_difference(kw_b)


def signature_func(p: PhotoInfo):
    sig, _ = p.render_template(
        "{photo.original_filename|lower}:{photo.original_filesize}"
    )
    return sig[0]


diff = compare_photos_libraries(db_a, db_b, signature_function=signature_func)
print(diff)
# print(bool(diff))
# print(diff.asdict())
# print("\nJSON\n")
# print(diff.json())
# print("\nCSV\n")
print(diff.csv())
