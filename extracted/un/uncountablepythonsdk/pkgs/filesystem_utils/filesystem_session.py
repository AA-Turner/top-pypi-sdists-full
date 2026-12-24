from abc import ABC, abstractmethod

from pkgs.filesystem_utils.file_type_utils import (
    FileObjectData,
    FileSystemObject,
    FileTransfer,
)


class FileSystemSession(ABC):
    def __init__(self) -> None:
        return

    @abstractmethod
    def start(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_files(
        self, dir_path: FileSystemObject, *, recursive: bool = True
    ) -> list[FileSystemObject]:
        raise NotImplementedError

    @abstractmethod
    def move_files(self, file_mappings: list[FileTransfer]) -> None:
        raise NotImplementedError

    @abstractmethod
    def download_files(self, filepaths: list[FileSystemObject]) -> list[FileObjectData]:
        raise NotImplementedError

    def delete_files(self, filepaths: list[FileSystemObject]) -> None:
        raise NotImplementedError

    def upload_files(self, files: list[FileObjectData]) -> None:
        raise NotImplementedError

    def list_directories(self, dir_path: FileSystemObject) -> list[FileSystemObject]:
        raise NotImplementedError

    def create_directory(self, dir_path: FileSystemObject) -> None:
        raise NotImplementedError

    def move_directory(
        self, src_dir: FileSystemObject, dest_dir: FileSystemObject
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def __enter__(self) -> "FileSystemSession": ...

    @abstractmethod
    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None: ...
