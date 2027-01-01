"""osxphotos script to export images containing a specific person and crop them to the person"""

from __future__ import annotations

import pathlib

import click
import objc
import Quartz
from Foundation import NSURL, NSDictionary
from wurlitzer import pipes

import osxphotos
from osxphotos.cli import echo, echo_error, selection_command, verbose


@selection_command
@click.option("--person", help="Person to search for", required=True)
@click.argument("export_path", type=click.Path(exists=True, file_okay=False))
def main(photos: list[osxphotos.PhotoInfo], person: str, export_path: str, **kwargs):
    for photo in photos:
        if person not in photo.persons:
            verbose(
                f"Skipping {photo.original_filename} because {person} not in persons"
            )
            continue
        verbose(f"Processing {photo.original_filename}")
        exported_path = photo.export(
            export_path, edited=photo.hasadjustments, use_photos_export=True
        )
        if not exported_path:
            echo_error(
                f"Could not export photo {photo.original_filename} ({photo.uuid}): skipping..."
            )
        exported_path = pathlib.Path(exported_path[0])

        face = get_face(photo, person)
        face_rect = face.face_rect()
        print(face_rect)
        crop_rect = (
            face_rect[0][0],
            face_rect[0][1],
            face.size_pixels,
            face.size_pixels,
        )
        print(crop_rect)
        cropped_path = exported_path.with_name(
            f"{exported_path.stem}_cropped{exported_path.suffix}"
        )
        echo(f"Cropping {exported_path} to {cropped_path}")
        crop_image(exported_path, cropped_path, crop_rect)


def get_face(photo: osxphotos.PhotoInfo, person: str):
    for face in photo.face_info:
        if face.name == person:
            return face
    raise ValueError(f"Could not find {person} in {photo.original_filename}")


def get_face_coordinates(face: osxphotos.FaceInfo):
    x, y = face.center_x, face.center_y
    x, y = face._fix_orientation((x, y))

    if face.photo.orientation in [5, 6, 7, 8]:
        w = face.size_pixels / face.photo.height
        h = face.size_pixels / face.photo.width
    else:
        h = face.size_pixels / face.photo.height
        w = face.size_pixels / face.photo.width

    return (x, y, h, w)


def crop_image(input_path, output_path, crop_rect):
    """convert image to jpeg and write image to output_path

    Args:
        input_path: path to input image (e.g. '/path/to/import/file.CR2') as str or pathlib.Path
        output_path: path to exported jpeg (e.g. '/path/to/export/file.jpeg') as str or pathlib.Path
        crop_rect: tuple of (x, y, width, height) of crop rectangle

    Return:
        True if conversion successful, else False

    Raises:
        ValueError if compression quality not in range 0.0 to 1.0
        FileNotFoundError if input_path doesn't exist
        ImageConversionError if error during conversion
    """

    with objc.autorelease_pool():
        """initialize CIContext"""
        context_options = NSDictionary.dictionaryWithDictionary_(
            {
                "workingColorSpace": Quartz.CoreGraphics.kCGColorSpaceExtendedSRGB,
                "workingFormat": Quartz.kCIFormatRGBAh,
            }
        )
        context = Quartz.CIContext.contextWithOptions_(context_options)

        # accept input_path or output_path as pathlib.Path
        if not isinstance(input_path, str):
            input_path = str(input_path)

        if not isinstance(output_path, str):
            output_path = str(output_path)

        if not pathlib.Path(input_path).is_file():
            raise FileNotFoundError(f"could not find {input_path}")

        input_url = NSURL.fileURLWithPath_(input_path)
        output_url = NSURL.fileURLWithPath_(output_path)

        with pipes() as (out, err):
            # capture stdout and stderr from system calls
            # otherwise, Quartz.CIImage.imageWithContentsOfURL_
            # prints to stderr something like:
            # 2020-09-20 20:55:25.538 python[73042:5650492] Creating client/daemon connection: B8FE995E-3F27-47F4-9FA8-559C615FD774
            # 2020-09-20 20:55:25.652 python[73042:5650492] Got the query meta data reply for: com.apple.MobileAsset.RawCamera.Camera, response: 0
            input_image = Quartz.CIImage.imageWithContentsOfURL_(input_url)

        if input_image is None:
            raise OSError(f"Could not create CIImage for {input_path}")

        cgrect = Quartz.CGRectMake(*crop_rect)
        print(crop_rect, cgrect)
        output_image = input_image.imageByCroppingToRect_(cgrect)
        output_colorspace = (
            input_image.colorSpace()
            or Quartz.CGColorSpaceCreateWithName(Quartz.CoreGraphics.kCGColorSpaceSRGB)
        )

        output_options = NSDictionary.dictionaryWithDictionary_(
            {"kCGImageDestinationLossyCompressionQuality": 1.0}
        )
        (
            _,
            error,
        ) = context.writeJPEGRepresentationOfImage_toURL_colorSpace_options_error_(
            output_image, output_url, output_colorspace, output_options, None
        )
        if not error:
            return True
        else:
            raise OSError(
                f"Error converting file {input_path} to jpeg at {output_path}: {error}"
            )


if __name__ == "__main__":
    main()
