from io import BytesIO
from typing import Self, override

from azure.core.credentials import AzureSasCredential
from azure.storage.blob import (
    BlobPrefix,
    BlobServiceClient,
    ContainerClient,
    ContentSettings,
)

from pkgs.filesystem_utils.file_type_utils import (
    FileObjectData,
    FileSystemBlobConfig,
    FileSystemFileReference,
    FileSystemObject,
    FileTransfer,
    IncompatibleFileReferenceError,
)

from .directory_prefix import add_trailing_slash
from .filesystem_session import FileSystemSession


class BlobSession(FileSystemSession):
    config: FileSystemBlobConfig

    def __init__(self, blob_config: FileSystemBlobConfig) -> None:
        super().__init__()
        self.config = blob_config

    @override
    def start(self) -> None:
        self.service_client: BlobServiceClient | None = BlobServiceClient(
            self.config.account_url, credential=self.config.credential
        )
        self.container_client: ContainerClient | None = (
            self.service_client.get_container_client(self.config.container)
        )

    @override
    def __enter__(self) -> Self:
        self.start()
        return self

    @override
    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.service_client = None
        self.container_client = None

    @override
    def list_files(
        self,
        dir_path: FileSystemObject,
        *,
        recursive: bool = False,
        valid_extensions: list[str] | None = None,
    ) -> list[FileSystemObject]:
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()

        assert self.service_client is not None and self.container_client is not None, (
            "call to list_files on uninitialized blob session"
        )

        filesystem_file_references: list[FileSystemObject] = []
        prefix = add_trailing_slash(prefix=dir_path.filepath)
        for blob in self.container_client.list_blobs(name_starts_with=prefix):
            if not recursive and (
                blob.name == prefix or "/" in blob.name[len(prefix) :]
            ):
                continue
            if valid_extensions is None or any(
                blob.name.endswith(valid_extension)
                for valid_extension in valid_extensions
            ):
                filesystem_file_references.append(
                    FileSystemFileReference(
                        filepath=blob.name,
                    )
                )

        return filesystem_file_references

    @override
    def list_directories(self, dir_path: FileSystemObject) -> list[FileSystemObject]:
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()

        assert self.service_client is not None and self.container_client is not None, (
            "call to list_directories on uninitialized blob session"
        )

        prefix = add_trailing_slash(prefix=dir_path.filepath)
        directories: list[FileSystemObject] = []
        for item in self.container_client.walk_blobs(
            name_starts_with=prefix, delimiter="/"
        ):
            if isinstance(item, BlobPrefix):
                directories.append(FileSystemFileReference(item.name.rstrip("/")))

        return directories

    @override
    def download_files(
        self,
        filepaths: list[FileSystemObject],
    ) -> list[FileObjectData]:
        downloaded_files: list[FileObjectData] = []
        assert self.service_client is not None and self.container_client is not None, (
            "call to download_files on uninitialized blob session"
        )

        for file_object in filepaths:
            if not isinstance(file_object, FileSystemFileReference):
                raise IncompatibleFileReferenceError()

            blob_client = self.container_client.get_blob_client(file_object.filepath)
            download_stream = blob_client.download_blob()
            file_data = download_stream.readall()
            downloaded_files.append(
                FileObjectData(
                    file_data=file_data,
                    file_IO=BytesIO(file_data),
                    filename=file_object.filename,
                    filepath=file_object.filepath,
                )
            )

        return downloaded_files

    def _move_blob(self, src_name: str, dest_name: str) -> None:
        assert self.container_client is not None, (
            "call to _move_blob on uninitialized blob session"
        )
        source_blob_client = self.container_client.get_blob_client(src_name)
        dest_blob_client = self.container_client.get_blob_client(dest_name)

        source_url = (
            f"{source_blob_client.url}?{self.config.credential.signature}"
            if isinstance(self.config.credential, AzureSasCredential)
            else source_blob_client.url
        )

        dest_blob_client.start_copy_from_url(source_url)
        source_blob_client.delete_blob()

    @override
    def move_files(self, file_mappings: list[FileTransfer]) -> None:
        assert self.service_client is not None and self.container_client is not None, (
            "call to move_files on uninitialized blob session"
        )

        for src_file, dest_file in file_mappings:
            if not isinstance(src_file, FileSystemFileReference) or not isinstance(
                dest_file, FileSystemFileReference
            ):
                raise IncompatibleFileReferenceError()

            self._move_blob(src_file.filepath, dest_file.filepath)

    @override
    def move_directory(
        self, src_dir: FileSystemObject, dest_dir: FileSystemObject
    ) -> None:
        if not isinstance(src_dir, FileSystemFileReference) or not isinstance(
            dest_dir, FileSystemFileReference
        ):
            raise IncompatibleFileReferenceError()

        assert self.service_client is not None and self.container_client is not None, (
            "call to move_directory on uninitialized blob session"
        )

        src_prefix = add_trailing_slash(prefix=src_dir.filepath)
        dest_prefix = add_trailing_slash(prefix=dest_dir.filepath)
        for blob in self.container_client.list_blobs(name_starts_with=src_prefix):
            dest_name = dest_prefix + blob.name[len(src_prefix) :]
            self._move_blob(blob.name, dest_name)

    @override
    def delete_files(self, filepaths: list[FileSystemObject]) -> None:
        assert self.service_client is not None and self.container_client is not None, (
            "call to delete_files on uninitialized blob session"
        )
        for file_object in filepaths:
            if not isinstance(file_object, FileSystemFileReference):
                raise IncompatibleFileReferenceError()

            blob_client = self.container_client.get_blob_client(file_object.filepath)
            blob_client.delete_blob()

    @override
    def upload_files(self, files: list[FileObjectData]) -> None:
        assert self.service_client is not None and self.container_client is not None, (
            "call to upload_files on uninitialized blob session"
        )
        for file_object in files:
            if file_object.filepath is None:
                raise IncompatibleFileReferenceError()

            self.container_client.upload_blob(
                name=file_object.filepath,
                data=file_object.file_data,
                metadata=file_object.metadata,
                content_settings=ContentSettings(content_type=file_object.mime_type),
            )
