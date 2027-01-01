import os
import stat
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from io import BytesIO
from typing import Self, override

import paramiko

from pkgs.filesystem_utils._sftp_connection import (
    SFTPConnection,
    SFTPCredentialError,
)
from pkgs.filesystem_utils.file_type_utils import (
    FileObjectData,
    FileSystemFileReference,
    FileSystemObject,
    FileSystemSFTPConfig,
    FileTransfer,
    IncompatibleFileReferenceError,
)

from .bounded_file_source import (
    BoundedFileSource,
    FileListingEntry,
    FileReadResult,
    build_file_read_result,
)
from .filesystem_session import FileSystemSession


def move_sftp_files(
    connection: SFTPConnection,
    src_filepath: str,
    dest_filepath: str,
) -> None:
    connection.rename(src_filepath, dest_filepath)


def _walk_sftp_file_paths(
    *, connection: SFTPConnection, dir_path: str
) -> Iterator[str]:
    for entry in connection.listdir_attr(dir_path):
        entry_path = os.path.join(dir_path, entry.filename)
        mode = entry.st_mode or 0
        if stat.S_ISDIR(mode):
            yield from _walk_sftp_file_paths(connection=connection, dir_path=entry_path)
        elif stat.S_ISREG(mode):
            yield entry_path


def _make_sftp_directories(*, connection: SFTPConnection, dir_path: str) -> None:
    path = dir_path.rstrip("/")
    if path == "" or connection.isdir(path):
        return
    _make_sftp_directories(connection=connection, dir_path=os.path.dirname(path))
    connection.mkdir(path)


def _merge_sftp_directory(
    *, connection: SFTPConnection, src_dir_path: str, dest_dir_path: str
) -> None:
    _make_sftp_directories(connection=connection, dir_path=dest_dir_path)
    for entry in connection.listdir_attr(src_dir_path):
        src_path = os.path.join(src_dir_path, entry.filename)
        dest_path = os.path.join(dest_dir_path, entry.filename)
        if stat.S_ISDIR(entry.st_mode or 0):
            _merge_sftp_directory(
                connection=connection, src_dir_path=src_path, dest_dir_path=dest_path
            )
        else:
            move_sftp_files(connection, src_path, dest_path)
    connection.rmdir(src_dir_path)


def list_sftp_files(
    connection: SFTPConnection,
    dir_path: str,
    *,
    valid_extensions: Iterable[str] | None = None,
    parent_dir_path: str | None = None,
    recursive: bool = True,
) -> list[str]:
    file_paths: list[str] = []
    if recursive:
        file_paths.extend([
            path
            for path in _walk_sftp_file_paths(connection=connection, dir_path=dir_path)
            if (
                valid_extensions is None
                or os.path.splitext(path)[1] in valid_extensions
            )
            and (parent_dir_path is None or os.path.dirname(path) == parent_dir_path)
        ])
    else:
        file_paths.extend([
            os.path.join(dir_path, file)
            for file in connection.listdir(dir_path)
            if connection.isfile(os.path.join(dir_path, file))
            and (
                valid_extensions is None
                or os.path.splitext(file)[1] in valid_extensions
            )
        ])
    return file_paths


class SFTPSession(FileSystemSession, BoundedFileSource):
    def __init__(self, sftp_config: FileSystemSFTPConfig) -> None:
        super().__init__()
        self.host: str = sftp_config.ip
        self.port: int = sftp_config.port
        self.username: str = sftp_config.username
        self.key_file: str | paramiko.PKey | None = (
            sftp_config.pem_path
            if sftp_config.pem_path is not None
            else sftp_config.pem_key
        )
        self.password: str | None = sftp_config.password

    @override
    def start(self) -> None:
        if self.key_file is not None:
            self.connection = SFTPConnection(
                self.host,
                port=self.port,
                username=self.username,
                private_key=self.key_file,
            )
        elif self.password is not None:
            self.connection = SFTPConnection(
                self.host,
                port=self.port,
                username=self.username,
                password=self.password,
            )
        else:
            raise SFTPCredentialError(
                "Must specify either a private key path or a password."
            )

    @override
    def __enter__(self) -> Self:
        self.start()
        return self

    @override
    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.connection.close()

    @override
    def list_files(
        self,
        dir_path: FileSystemObject,
        *,
        recursive: bool = True,
        valid_extensions: list[str] | None = None,
    ) -> list[FileSystemObject]:
        if not isinstance(
            dir_path, FileSystemFileReference
        ) or not self.connection.isdir(dir_path.filepath):
            raise IncompatibleFileReferenceError()

        return [
            FileSystemFileReference(file_path)
            for file_path in list_sftp_files(
                self.connection,
                dir_path.filepath,
                recursive=recursive,
                valid_extensions=valid_extensions,
            )
        ]

    @override
    def list_file_pages(
        self, directory: FileSystemFileReference, *, page_size: int
    ) -> Iterator[tuple[FileListingEntry, ...]]:
        if not self.connection.isdir(directory.filepath):
            raise IncompatibleFileReferenceError()

        page: list[FileListingEntry] = []
        for entry in self.connection.listdir_iter(path=directory.filepath):
            if not stat.S_ISREG(entry.st_mode or 0):
                continue
            assert entry.st_mtime is not None
            page.append(
                FileListingEntry(
                    file_reference=FileSystemFileReference(
                        os.path.join(directory.filepath, entry.filename)
                    ),
                    modified_at=datetime.fromtimestamp(entry.st_mtime, tz=UTC),
                )
            )
            if len(page) == page_size:
                yield tuple(page)
                page = []
        if page:
            yield tuple(page)

    @override
    def download_files(self, filepaths: list[FileSystemObject]) -> list[FileObjectData]:
        downloaded_files: list[FileObjectData] = []
        for file_object in filepaths:
            if not isinstance(file_object, FileSystemFileReference):
                raise IncompatibleFileReferenceError()
            filepath = file_object.filepath
            file_data = self.connection.open(filepath).read()
            downloaded_file = FileObjectData(
                file_data, BytesIO(file_data), file_object.filename, filepath=filepath
            )
            downloaded_files.append(downloaded_file)
        return downloaded_files

    @override
    def read_file_bounded(
        self, file_reference: FileSystemFileReference, *, max_bytes: int
    ) -> FileReadResult:
        with self.connection.open(file_reference.filepath, "rb") as file:
            file_data = file.read(max_bytes + 1)
        return build_file_read_result(file_data=file_data, max_bytes=max_bytes)

    @override
    def move_files(self, file_mappings: list[FileTransfer]) -> None:
        for src_file, dest_file in file_mappings:
            if not isinstance(src_file, FileSystemFileReference) or not isinstance(
                dest_file, FileSystemFileReference
            ):
                raise IncompatibleFileReferenceError()
            move_sftp_files(self.connection, src_file.filepath, dest_file.filepath)

    @override
    def list_directories(self, dir_path: FileSystemObject) -> list[FileSystemObject]:
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()
        return [
            FileSystemFileReference(os.path.join(dir_path.filepath, entry.filename))
            for entry in self.connection.listdir_attr(dir_path.filepath)
            if stat.S_ISDIR(entry.st_mode or 0)
        ]

    @override
    def create_directory(self, dir_path: FileSystemObject) -> None:
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()
        _make_sftp_directories(connection=self.connection, dir_path=dir_path.filepath)

    @override
    def move_directory(
        self, src_dir: FileSystemObject, dest_dir: FileSystemObject
    ) -> None:
        if not isinstance(src_dir, FileSystemFileReference) or not isinstance(
            dest_dir, FileSystemFileReference
        ):
            raise IncompatibleFileReferenceError()
        _merge_sftp_directory(
            connection=self.connection,
            src_dir_path=src_dir.filepath,
            dest_dir_path=dest_dir.filepath,
        )
