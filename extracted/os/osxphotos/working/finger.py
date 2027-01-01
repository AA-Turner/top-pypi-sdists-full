"""Test fingerprint methods."""

import sys

import osxphotos


def main():
    print("Loading database")
    if len(sys.argv) > 1:
        photosdb = osxphotos.PhotosDB(dbfile=sys.argv[1])
    else:
        photosdb = osxphotos.PhotosDB()
    photos = [p for p in photosdb.photos() if not p.shared]
    signatures = {}
    print("Fingerprinting photos")
    for photo in photos:
        sig = f"{photo.original_filename}:{photo.original_filesize}"
        if sig not in signatures:
            signatures[sig] = [photo.uuid]
        else:
            signatures[sig].append(photo.uuid)

    print("Photos with same signature")
    for sig, uuids in signatures.items():
        if len(uuids) > 1:
            p1 = photosdb.get_photo(uuids[0])
            fingerprints = [f"  {uuids[0]} {p1.fingerprint} {p1.shared}"]
            for uuid in uuids[1:]:
                photo = photosdb.get_photo(uuid)
                if photo.fingerprint != p1.fingerprint:
                    fingerprints.append(
                        f"  {uuid} {photo.fingerprint} {photo.shared} DIFFERENT"
                    )
            if len(fingerprints) > 1:
                print(f"{sig} {uuids}")
                print("\n".join(fingerprints))


if __name__ == "__main__":
    main()
