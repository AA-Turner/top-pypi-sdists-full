from pathlib import Path

from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import FileLoaderException, FileSizeLimitExceededException
from mistralai.search.toolkit.storage import ObjectNotFoundError, ObjectStorageFactory


class FileLoader:
    """File loader backed by any ObjectStorage implementation."""

    def __init__(self, storage_factory: ObjectStorageFactory, max_file_size: int | None = None):
        self.storage_factory = storage_factory
        self.max_file_size = max_file_size

    async def load_file(self, file_location: Path | str) -> File:
        """
        Load a file from storage.

        Args:
            file_location: Path or string location of the file to load

        Returns:
            File object containing the loaded file data

        Raises:
            FileLoaderException: If file loading from storage fails
            FileSizeLimitExceededException: If the file size exceeds max_file_size limit
        """
        if isinstance(file_location, Path):
            file_location = str(file_location)

        try:
            async with self.storage_factory() as storage:
                if self.max_file_size is not None:
                    try:
                        metadata = await storage.stat(file_location)
                    except ObjectNotFoundError:
                        pass
                    else:
                        if metadata.size > self.max_file_size:
                            raise FileSizeLimitExceededException(
                                f"File size {metadata.size} bytes exceeds maximum allowed size"
                                f" of {self.max_file_size} bytes: {file_location}"
                            )

                raw = await storage.get(file_location)
        except FileSizeLimitExceededException:
            raise
        except Exception as e:
            raise FileLoaderException(f"Failed to load file from storage: {file_location}: {e}") from e

        return File(
            name=Path(file_location).name,
            path=file_location,
            raw=raw,
        )
