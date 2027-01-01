from pathlib import Path

from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.loaders.file_loader import FileLoader
from mistralai.search.toolkit.storage import FilesystemStorage


class FilesystemFileLoader(FileLoader):
    """Loads files from the local filesystem.

    This is a convenience wrapper around FileLoader
    backed by a FilesystemStorage. Defaults to ``/`` as root.

    When using the default root, relative paths are resolved against
    the current working directory to preserve backwards compatibility.

    Args:
        root: Root directory for file loading. Defaults to "/".
        max_file_size: Maximum allowed file size in bytes. If None, no limit is applied.
    """

    def __init__(self, root: Path | str = "/", max_file_size: int | None = None) -> None:
        self._root = Path(root).resolve()
        self._is_default_root = self._root == Path("/")
        super().__init__(lambda: FilesystemStorage(root=self._root), max_file_size=max_file_size)

    async def load_file(self, file_location: Path | str) -> File:
        original_location = str(file_location)
        if self._is_default_root:
            if isinstance(file_location, str):
                file_location = Path(file_location)
            if not file_location.is_absolute():
                file_location = file_location.resolve()
        file = await super().load_file(file_location)
        return File(
            name=file.name,
            path=original_location,
            raw=file.raw,
        )
