from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from io import BytesIO
from typing import TYPE_CHECKING, Self, override

import google.auth
from googleapiclient.discovery import build as build_gcs_connection

from pkgs.filesystem_utils.file_type_utils import (
    FileObjectData,
    FileSystemFileReference,
    FileSystemObject,
    FileTransfer,
    IncompatibleFileReferenceError,
)

from .directory_prefix import add_trailing_slash
from .filesystem_session import FileSystemSession

if TYPE_CHECKING:
    from googleapiclient._apis.storage.v1 import (
        Objects,
        ObjectsHttpRequest,
        StorageResource,
    )

GCS_READ_WRITE_SCOPE = "https://www.googleapis.com/auth/devstorage.read_write"
GCS_REQUEST_RETRY_COUNT = 3


@dataclass(frozen=True, kw_only=True)
class FileSystemGCSConfig:
    bucket_name: str


def _require_file_reference(
    *, file_object: FileSystemObject
) -> FileSystemFileReference:
    if not isinstance(file_object, FileSystemFileReference):
        raise IncompatibleFileReferenceError()
    return file_object


class GCSSession(FileSystemSession):
    config: FileSystemGCSConfig

    def __init__(self, gcs_config: FileSystemGCSConfig) -> None:
        super().__init__()
        self.config = gcs_config
        self.connection: StorageResource | None = None

    @override
    def start(self) -> None:
        credentials, _project = google.auth.default(scopes=[GCS_READ_WRITE_SCOPE])
        self.connection = build_gcs_connection("storage", "v1", credentials=credentials)

    @override
    def __enter__(self) -> Self:
        self.start()
        return self

    @override
    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self._require_connection().close()
        self.connection = None

    def _require_connection(self) -> StorageResource:
        assert self.connection is not None, "call to uninitialized gcs session"
        return self.connection

    def _list_object_pages(
        self, *, prefix: str, delimiter: str | None
    ) -> Iterator[Objects]:
        objects = self._require_connection().objects()
        request: ObjectsHttpRequest | None = objects.list(
            bucket=self.config.bucket_name, prefix=prefix, delimiter=delimiter
        )
        while request is not None:
            response = request.execute(num_retries=GCS_REQUEST_RETRY_COUNT)
            yield response
            request = objects.list_next(request, response)

    def _list_object_names(self, *, prefix: str, recursive: bool) -> list[str]:
        return [
            item["name"]
            for page in self._list_object_pages(
                prefix=prefix, delimiter=None if recursive else "/"
            )
            for item in page.get("items", [])
        ]

    @override
    def list_files(
        self,
        dir_path: FileSystemObject,
        *,
        recursive: bool = False,
        valid_extensions: list[str] | None = None,
    ) -> list[FileSystemObject]:
        prefix = add_trailing_slash(
            prefix=_require_file_reference(file_object=dir_path).filepath
        )
        return [
            FileSystemFileReference(object_name)
            for object_name in self._list_object_names(
                prefix=prefix, recursive=recursive
            )
            if object_name != prefix
            and (
                valid_extensions is None
                or any(
                    object_name.endswith(extension) for extension in valid_extensions
                )
            )
        ]

    @override
    def list_directories(self, dir_path: FileSystemObject) -> list[FileSystemObject]:
        return [
            FileSystemFileReference(directory_prefix.rstrip("/"))
            for page in self._list_object_pages(
                prefix=add_trailing_slash(
                    prefix=_require_file_reference(file_object=dir_path).filepath
                ),
                delimiter="/",
            )
            for directory_prefix in page.get("prefixes", [])
        ]

    @override
    def download_files(
        self,
        filepaths: list[FileSystemObject],
    ) -> list[FileObjectData]:
        objects = self._require_connection().objects()
        downloaded_files: list[FileObjectData] = []

        for file_object in filepaths:
            file_reference = _require_file_reference(file_object=file_object)
            file_data = objects.get_media(
                bucket=self.config.bucket_name, object=file_reference.filepath
            ).execute(num_retries=GCS_REQUEST_RETRY_COUNT)
            downloaded_files.append(
                FileObjectData(
                    file_data=file_data,
                    file_IO=BytesIO(file_data),
                    filename=file_reference.filename,
                    filepath=file_reference.filepath,
                )
            )

        return downloaded_files

    def _move_object(self, *, source_name: str, destination_name: str) -> None:
        objects = self._require_connection().objects()
        objects.copy(
            sourceBucket=self.config.bucket_name,
            sourceObject=source_name,
            destinationBucket=self.config.bucket_name,
            destinationObject=destination_name,
            body={},
        ).execute(num_retries=GCS_REQUEST_RETRY_COUNT)
        objects.delete(bucket=self.config.bucket_name, object=source_name).execute(
            num_retries=GCS_REQUEST_RETRY_COUNT
        )

    @override
    def move_files(self, file_mappings: list[FileTransfer]) -> None:
        for source_file, destination_file in file_mappings:
            self._move_object(
                source_name=_require_file_reference(file_object=source_file).filepath,
                destination_name=_require_file_reference(
                    file_object=destination_file
                ).filepath,
            )

    @override
    def move_directory(
        self, src_dir: FileSystemObject, dest_dir: FileSystemObject
    ) -> None:
        source_prefix = add_trailing_slash(
            prefix=_require_file_reference(file_object=src_dir).filepath
        )
        destination_prefix = add_trailing_slash(
            prefix=_require_file_reference(file_object=dest_dir).filepath
        )
        for object_name in self._list_object_names(
            prefix=source_prefix, recursive=True
        ):
            self._move_object(
                source_name=object_name,
                destination_name=destination_prefix + object_name[len(source_prefix) :],
            )

    @override
    def delete_files(self, filepaths: list[FileSystemObject]) -> None:
        objects = self._require_connection().objects()
        for file_object in filepaths:
            objects.delete(
                bucket=self.config.bucket_name,
                object=_require_file_reference(file_object=file_object).filepath,
            ).execute(num_retries=GCS_REQUEST_RETRY_COUNT)
