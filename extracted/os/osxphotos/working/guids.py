import osxphotos

photosdb = osxphotos.PhotosDB()

guid_map = {}
photo_count = 0
for p in photosdb.photos():
    photo_count += 1
    if guid := p.cloud_guid:
        dir_key = guid[:3]
        if dir_key in guid_map:
            guid_map[dir_key].append(guid)
        else:
            guid_map[dir_key] = [guid]

print(f"Processed {photo_count} assets, GUID dir entries: {len(guid_map.keys())}")
