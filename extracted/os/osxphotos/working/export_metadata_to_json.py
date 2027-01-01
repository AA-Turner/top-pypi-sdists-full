"""Write metadata from Photos to a JSON data file suitable for use with exiftool.

 Run with osxphotos using `osxphotos run export_metadata_to_json.py METADATA JSON_FILE`
 """

from __future__ import annotations

import json
import pathlib

import click
from rich.progress import Progress

from osxphotos.cli import echo, echo_error, query_command, verbose
from osxphotos.cli.param_types import CSVOptions
from osxphotos.cli.push_exif import set_options_from_metadata
from osxphotos.exifwriter import ExifOptions, ExifWriter
from osxphotos.photoinfo import PhotoInfo


@query_command
@click.argument(
    "metadata",
    required=True,
    type=CSVOptions(
        [
            "all",
            "keywords",
            "location",
            "faces",
            "persons",
            "datetime",
            "title",
            "description",
        ]
    ),
)
@click.argument("json_file", required=True, type=click.Path(dir_okay=False))
def main(photos: list[PhotoInfo], metadata: str, json_file: str, **kwargs):
    """Export metadata from Photos to a JSON file suitable for use with exiftool

    Run with osxphotos using `osxphotos run export_metadata_to_json.py METADATA JSON_FILE`

    Once exported, the JSON file can be used to apply metadata to image files using the following
    command:

        exiftool -j=export.json /path/to/image1.jpg /path/to/image2.jpg

    If all files are exported to the same directory, you can use the following command to apply
    the metadata to all files in the directory:

        exiftool -j=export.json -r .

    METADATA must be one or more of the following, separated by commas:
    all keywords location faces persons datetime title description

    - all: all metadata

    - keywords: keywords/tags (e.g. IPTC:Keywords, etc.)

    - location: location information (e.g. EXIF:GPSLatitude, EXIF:GPSLongitude, etc.)

    - faces: face region information (e.g. XMP:RegionName, etc.)

    - persons: person in image information (e.g. XMP:PersonInImage, etc.)

    - datetime: date/time information (e.g. EXIF:DateTimeOriginal, etc.)

    - title: title information (e.g. XMP:Title, etc.)

    - description: description information (e.g. XMP:Description, etc.)

    For example, to export keywords and location information:

        osxphotos run export_metadata_to_json.py keywords,location export.json

    When done, you can run the following command in the directory where your photos are
    to set the Finder date/time to the date/time the photo was taken:

    `exiftool "-FileCreateDate<CreateDate" "-FileModifyDate<CreateDate" -r .`

    See https://exiftool.org/ for more information on exiftool.

    LIMITATIONS: If you have more than one photo with the same name, exiftool will use
    the last one it finds which may not be the one you want.
    This tool will warn you if you have more than one photo with the same name.
    """

    if pathlib.Path(json_file).exists():
        echo_error(f"Error: JSON file {json_file} already exists.")
        click.confirm("Overwrite?", abort=True)

    # strip out any shared photos
    photos = [p for p in photos if not p.shared]

    if not photos:
        echo("No photos to export")
        return

    options = ExifOptions()
    options = set_options_from_metadata(options, metadata)
    echo(
        f"Exporting metadata for [num]{len(photos)}[/] photo(s) to JSON file [filename]{json_file}"
    )

    echo("Checking for duplicate filenames")
    if duplicates := find_duplicate_filenames(photos):
        echo(f"Found [num]{len(duplicates)}[/] photo(s) with duplicate filenames")
        if click.confirm("Print list of duplicate filenames?", default=True):
            print_duplicate_info(duplicates)
    else:
        echo("No duplicate filenames found")

    sidecar_data = []
    with Progress() as progress:
        task = progress.add_task("Exporting metadata", total=len(photos))
        for photo in photos:
            sidecar = ExifWriter(photo).exiftool_dict(
                options=options, filename=photo.original_filename
            )
            sidecar_data.append(sidecar)
            progress.advance(task)
    echo(f"Writing JSON file [filename]{json_file}")
    with open(json_file, "w") as f:
        json.dump(sidecar_data, f, indent=4)
    echo(f"Done.")


def find_duplicate_filenames(photos: list[PhotoInfo]) -> dict[str, list[PhotoInfo]]:
    """Find duplicate filenames in list of PhotoInfo objects"""
    duplicates = {}
    for photo in photos:
        if photo.original_filename in duplicates:
            duplicates[photo.original_filename].append(photo)
        else:
            duplicates[photo.original_filename] = [photo]
    duplicates = {k: v for k, v in duplicates.items() if len(v) > 1}
    return duplicates


def print_duplicate_info(duplicated: dict[str, list[PhotoInfo]]):
    """Print info on duplicate filenames"""
    for dup in duplicated:
        print(f"Filename: {dup} (file size, date, uuid)")
        for photo in duplicated[dup]:
            print(f"  {photo.original_filesize} {photo.date} {photo.uuid}")
        print()


if __name__ == "__main__":
    main()
