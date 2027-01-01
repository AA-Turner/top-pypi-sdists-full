from collections.abc import Iterator
from datetime import datetime
from typing import Literal, Protocol

import msgspec

from .file_type_utils import FileSystemFileReference


class FileListingEntry(msgspec.Struct, kw_only=True, frozen=True):
    file_reference: FileSystemFileReference
    modified_at: datetime


class FileReadWithinLimit(msgspec.Struct, kw_only=True, frozen=True):
    file_data: bytes
    kind: Literal["within_limit"] = "within_limit"


class FileReadOverLimit(msgspec.Struct, kw_only=True, frozen=True):
    kind: Literal["over_limit"] = "over_limit"


type FileReadResult = FileReadWithinLimit | FileReadOverLimit


def build_file_read_result(*, file_data: bytes, max_bytes: int) -> FileReadResult:
    if len(file_data) > max_bytes:
        return FileReadOverLimit()
    return FileReadWithinLimit(file_data=file_data)


class BoundedFileSource(Protocol):
    def list_file_pages(
        self, directory: FileSystemFileReference, *, page_size: int
    ) -> Iterator[tuple[FileListingEntry, ...]]: ...

    def read_file_bounded(
        self, file_reference: FileSystemFileReference, *, max_bytes: int
    ) -> FileReadResult: ...
