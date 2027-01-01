from collections.abc import Iterator
from io import BytesIO
from typing import NotRequired, Self, TypedDict, override

from boto3.session import Session
from mypy_boto3_s3.service_resource import Bucket

from pkgs.filesystem_utils.file_type_utils import (
    FileObjectData,
    FileSystemFileReference,
    FileSystemObject,
    FileSystemS3Config,
    FileTransfer,
    IncompatibleFileReferenceError,
)

from .bounded_file_source import (
    BoundedFileSource,
    FileListingEntry,
    FileReadResult,
    build_file_read_result,
)
from .directory_prefix import add_trailing_slash
from .filesystem_session import FileSystemSession


class _ListObjectsV2Parameters(TypedDict):
    Bucket: str
    Prefix: str
    Delimiter: str
    MaxKeys: int
    ContinuationToken: NotRequired[str]


class S3Session(FileSystemSession, BoundedFileSource):
    config: FileSystemS3Config

    def __init__(self, s3_config: FileSystemS3Config) -> None:
        super().__init__()
        self.config = s3_config

    @override
    def start(self) -> None:
        session = Session(region_name=self.config.region_name)
        s3_resource = session.resource(
            service_name="s3",
            endpoint_url=self.config.endpoint_url,
            aws_access_key_id=self.config.access_key_id,
            aws_secret_access_key=self.config.secret_access_key,
            aws_session_token=self.config.session_token,
        )

        self.bucket: Bucket | None = s3_resource.Bucket(self.config.bucket_name)

    @override
    def __enter__(self) -> Self:
        self.start()
        return self

    @override
    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.bucket = None

    @override
    def list_files(
        self,
        dir_path: FileSystemObject,
        *,
        recursive: bool = False,
        valid_extensions: list[str] | None = None,
    ) -> list[FileSystemObject]:
        """List S3 objects under the given directory, optionally recursively and filtered by file extension."""
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()

        assert self.bucket is not None, "call to list_files on uninitialized s3 session"

        prefix = add_trailing_slash(prefix=dir_path.filepath)

        filesystem_references: list[FileSystemObject] = []

        if recursive:
            object_keys = (obj.key for obj in self.bucket.objects.filter(Prefix=prefix))
        else:
            paginator = self.bucket.meta.client.get_paginator("list_objects_v2")
            object_keys = (
                obj_dict["Key"]
                for page in paginator.paginate(
                    Bucket=self.bucket.name, Prefix=prefix, Delimiter="/"
                )
                for obj_dict in page.get("Contents", [])
            )

        for obj_key in object_keys:
            if obj_key == prefix:
                continue
            if valid_extensions is None or any(
                obj_key.endswith(ext) for ext in valid_extensions
            ):
                filesystem_references.append(FileSystemFileReference(obj_key))

        return filesystem_references

    @override
    def list_file_pages(
        self, directory: FileSystemFileReference, *, page_size: int
    ) -> Iterator[tuple[FileListingEntry, ...]]:
        assert self.bucket is not None, (
            "call to list_file_pages on uninitialized s3 session"
        )

        prefix = add_trailing_slash(prefix=directory.filepath)
        continuation_token: str | None = None
        while True:
            request_parameters: _ListObjectsV2Parameters = {
                "Bucket": self.bucket.name,
                "Prefix": prefix,
                "Delimiter": "/",
                "MaxKeys": page_size,
            }
            if continuation_token is not None:
                request_parameters["ContinuationToken"] = continuation_token
            response = self.bucket.meta.client.list_objects_v2(**request_parameters)
            entries = tuple(
                FileListingEntry(
                    file_reference=FileSystemFileReference(object_dict["Key"]),
                    modified_at=object_dict["LastModified"],
                )
                for object_dict in response.get("Contents", [])
                if object_dict["Key"] != prefix
            )
            if entries:
                yield entries
            if not response.get("IsTruncated", False):
                return
            continuation_token = response["NextContinuationToken"]

    @override
    def list_directories(self, dir_path: FileSystemObject) -> list[FileSystemObject]:
        if not isinstance(dir_path, FileSystemFileReference):
            raise IncompatibleFileReferenceError()

        assert self.bucket is not None, (
            "call to list_directories on uninitialized s3 session"
        )

        prefix = add_trailing_slash(prefix=dir_path.filepath)
        paginator = self.bucket.meta.client.get_paginator("list_objects_v2")

        directories: list[FileSystemObject] = []
        for page in paginator.paginate(
            Bucket=self.bucket.name, Prefix=prefix, Delimiter="/"
        ):
            for common_prefix in page.get("CommonPrefixes", []):
                directories.append(
                    FileSystemFileReference(common_prefix["Prefix"].rstrip("/"))
                )

        return directories

    @override
    def download_files(
        self,
        filepaths: list[FileSystemObject],
    ) -> list[FileObjectData]:
        downloaded_files: list[FileObjectData] = []
        assert self.bucket is not None, (
            "call to download_files on uninitialized s3 session"
        )

        for file_object in filepaths:
            if not isinstance(file_object, FileSystemFileReference):
                raise IncompatibleFileReferenceError()
            s3_file_obj = self.bucket.Object(file_object.filepath)
            response = s3_file_obj.get()
            file_obj_bytes = response["Body"].read()
            downloaded_files.append(
                FileObjectData(
                    file_data=file_obj_bytes,
                    file_IO=BytesIO(file_obj_bytes),
                    filename=file_object.filename,
                    filepath=file_object.filepath,
                )
            )

        return downloaded_files

    @override
    def read_file_bounded(
        self, file_reference: FileSystemFileReference, *, max_bytes: int
    ) -> FileReadResult:
        assert self.bucket is not None, (
            "call to read_file_bounded on uninitialized s3 session"
        )

        s3_object = self.bucket.Object(file_reference.filepath)
        if s3_object.content_length == 0:
            return build_file_read_result(file_data=b"", max_bytes=max_bytes)

        response = s3_object.get(Range=f"bytes=0-{max_bytes}")
        return build_file_read_result(
            file_data=response["Body"].read(), max_bytes=max_bytes
        )

    def _move_object(self, src_key: str, dest_key: str) -> None:
        assert self.bucket is not None, (
            "call to _move_object on uninitialized s3 session"
        )
        self.bucket.Object(dest_key).copy_from(
            CopySource={
                "Bucket": self.bucket.name,
                "Key": src_key,
            }
        )
        self.bucket.Object(src_key).delete()

    @override
    def move_files(self, file_mappings: list[FileTransfer]) -> None:
        assert self.bucket is not None, "call to move_files on uninitialized s3 session"

        for src_file, dest_file in file_mappings:
            if not isinstance(src_file, FileSystemFileReference) or not isinstance(
                dest_file, FileSystemFileReference
            ):
                raise IncompatibleFileReferenceError()
            self._move_object(src_file.filepath, dest_file.filepath)

    @override
    def move_directory(
        self, src_dir: FileSystemObject, dest_dir: FileSystemObject
    ) -> None:
        if not isinstance(src_dir, FileSystemFileReference) or not isinstance(
            dest_dir, FileSystemFileReference
        ):
            raise IncompatibleFileReferenceError()

        assert self.bucket is not None, (
            "call to move_directory on uninitialized s3 session"
        )

        src_prefix = add_trailing_slash(prefix=src_dir.filepath)
        dest_prefix = add_trailing_slash(prefix=dest_dir.filepath)
        for obj in self.bucket.objects.filter(Prefix=src_prefix):
            dest_key = dest_prefix + obj.key[len(src_prefix) :]
            self._move_object(obj.key, dest_key)
