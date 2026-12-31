"""How much a model's ``.zip`` may unpack to: one cap for every step that extracts one."""

import zipfile

#: Bytes a ``.zip`` may unpack to before it is refused as too large.
ZIP_LIMIT = 4 * 1024**3
#: What a refusal says of the ``.zip``, after its name.
OVER_ZIP_LIMIT = f"unpacks to more than {ZIP_LIMIT // 1024**3} GiB"


def over_zip_limit(archive: zipfile.ZipFile) -> bool:
    """Whether ``archive`` unpacks to more than :data:`ZIP_LIMIT`, before any of it
    is written. It reads the declared sizes, which ``zipfile`` never writes past."""
    return sum(info.file_size for info in archive.infolist()) > ZIP_LIMIT
