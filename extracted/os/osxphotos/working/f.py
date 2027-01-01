import osxphotos
photosdb = osxphotos.PhotosDB()
for f in photosdb.folder_info:
    print(f.asdict())
