"""Copy photos specified by GUID loaded from file to albums based on import type"""

from functools import cache
from typing import Callable

import click

import osxphotos
from osxphotos.cli.click_rich_echo import get_rich_console
from osxphotos.cli.click_rich_echo import rich_click_echo as echo
from osxphotos.photosalbum import PhotosAlbum


@click.command()
@click.argument("guid_file", type=click.File("r"))
@click.option("--dry-run", is_flag=True)
def copy_photos_to_albums(dry_run: bool, guid_file: click.File):
    """Copy photos specified by GUID loaded from file to albums based on import type"""
    photosdb = osxphotos.PhotosDB(verbose=echo, rich=True)

    guids = [line.strip() for line in guid_file]
    guid_set = set(guids)
    echo(f"Found [num]{len(guid_set)}[/] GUIDs in file")

    echo("Scanning database for photos with GUIDs...")
    photos = [p for p in photosdb.photos() if p.cloud_guid and p.cloud_guid in guid_set]
    echo(f"Found [num]{len(photos)}[/] photos matching [num]{len(guid_set)}[/] GUIDs")

    i = 1
    total = len(photos)
    for photo in photos:
        imported_by = get_imported_by(photo)
        album_name = f"David Photos - Import {imported_by}"
        echo(
            f"[num]{i}/{total}[/] copying [filename]{photo.original_filename}[/] to album [filepath]{album_name}[/] ([uuid]{photo.uuid}[/], [uuid]{photo.cloud_guid}[/])"
        )
        if not dry_run:
            album = get_photos_album(album_name, verbose=echo, rich=True)
            album.add(photo)
        i += 1


@cache
def get_photos_album(album_name: str, verbose: Callable, rich: bool) -> PhotosAlbum:
    """Return PhotosAlbum object for album_name"""
    return PhotosAlbum(album_name, verbose=verbose, rich=rich)


def get_imported_by(photo: osxphotos.PhotoInfo) -> str:
    """Get the ZIMPORTEDBY value for the photo"""
    imported_by = photo.tables().ZADDITIONALASSETATTRIBUTES.ZIMPORTEDBY
    return str(imported_by[0]) if imported_by else "Unknown"


if __name__ == "__main__":
    copy_photos_to_albums()
