"""Export selected photos from Photos library to a folder"""

import click
import photoscript

from osxphotos.cli.click_rich_echo import rich_click_echo as echo


@click.command()
@click.argument("DESTINATION", type=click.Path(exists=True, file_okay=False))
def export_selected(destination):
    """Export selected photos from Photos library to a folder"""
    photos = photoscript.PhotosLibrary().selection
    if not photos:
        echo("No photos selected")
        return
    for photo in photos:
        if original := photo.export(destination, original=True):
            echo(
                f"Exported original version of {photo.filename} ({photo.uuid}) to {original[0]}"
            )
        else:
            echo(f"Failed to export original version of {photo.filename} ({photo.uuid})")

        if current := photo.export(destination, original=False):
            echo(
                f"Exported current version of {photo.filename} ({photo.uuid}) to {current[0]}"
            )
        else:
            echo(f"Failed to export current version of {photo.filename} ({photo.uuid})")


if __name__ == "__main__":
    export_selected()
