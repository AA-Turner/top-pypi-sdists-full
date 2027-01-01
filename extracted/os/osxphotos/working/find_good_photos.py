#!/usr/bin/env python3
"""
Find all photos with aesthetic score > 0.8 and add them to an album called "good photos"
"""

from osxphotos import PhotosDB
from osxphotos.photosalbum import PhotosAlbum


def main():
    # Initialize Photos database
    photosdb = PhotosDB()
    
    # Find photos with aesthetic score > 0.8
    good_photos = []
    for photo in photosdb.photos():
        if photo.score and photo.score.overall > 0.8:
            good_photos.append(photo)
    
    print(f"Found {len(good_photos)} photos with aesthetic score > 0.8")
    
    if good_photos:
        # Create or retrieve the "good photos" album
        album = PhotosAlbum("good photos")
        
        # Add all good photos to the album
        album.extend(good_photos)
        
        print(f"Added {len(good_photos)} photos to 'good photos' album")
    else:
        print("No photos found with aesthetic score > 0.8")


if __name__ == "__main__":
    main()