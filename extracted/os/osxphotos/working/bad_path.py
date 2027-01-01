"""If photo.path raises error, print out info about the photo"""

import sys

from osxphotos import PhotoInfo
from osxphotos.cli.cli_commands import query_command


@query_command
def main(photos: list[PhotoInfo], **kwargs):
    print(f"Scanning {len(photos)} photos for bad paths...", file=sys.stderr)
    for p in photos:
        try:
            path = p.path
        except AttributeError:
            print(p.json(indent=2, shallow=False))
            print("ZASSET:")
            print(p.tables().ZASSET.rows_dict())
            print("ZADDITIONALASSETATTRIBUTES:")
            print(p.tables().ZADDITIONALASSETATTRIBUTES.rows_dict())
            print()


if __name__ == "__main__":
    main()
