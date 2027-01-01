"""Files a connector uploads with a row: where they are kept, how an upload is received, and when a file is no longer needed.

Chunks arrive one upload at a time; when the last one arrives, and the size is as announced, the file is moved into
`files/storage/<schema>/<table>/<path>`. Each component of the path is escaped, so a `..` cannot leave the directory.
"""
import os
import tempfile
from typing import Optional

from fivetran_connector_sdk_core.errors import SdkException

STORAGE_DIR = "storage"


# `..` and `.` are renamed so that a path component cannot climb out of the directory.
_RENAMED_COMPONENTS = {"..": "__dotdot__", ".": "__dot__"}


def resolve_path(directory: str, schema: str, table: str, file_path: str) -> str:
    """Where a file lives; raises `ValueError` if the result would not be inside `directory`."""
    path = directory
    for raw in (schema, table, file_path):
        for component in raw.replace("\\", "/").split("/"):
            if component:
                path = os.path.join(path, _RENAMED_COMPONENTS.get(component, component))
    root = os.path.normpath(directory)
    if os.path.commonpath([root, os.path.normpath(path)]) != root:
        raise ValueError(f"Resolved upload path {os.path.normpath(path)} escapes configured directory {root}")
    return path


class _Upload:
    def __init__(self, key: tuple, directory: str, schema: str, expected: Optional[int]):
        self.key = key
        self.expected = expected
        self.received = 0
        _, table, file_path = key
        try:
            self.target = resolve_path(directory, schema, table, file_path)
            os.makedirs(os.path.dirname(self.target), exist_ok=True)
            fd, self.temp = tempfile.mkstemp(dir=os.path.dirname(self.target), prefix=os.path.basename(self.target), suffix=".tmp")
        except (OSError, ValueError) as e:
            raise SdkException(f"File upload failed for file: {file_path}") from e
        self.out = os.fdopen(fd, "wb")

    def write(self, data: bytes):
        self.out.write(data)
        self.received += len(data)

    def complete(self):
        if self.expected is not None and self.received != self.expected:
            self.abort()
            raise SdkException(f"File upload received {self.received} bytes for file: {self.key[2]}, "
                               f"expected {self.expected} bytes.")
        try:
            self.out.close()
            os.replace(self.temp, self.target)
        except OSError as e:
            self.abort()
            raise SdkException(f"File upload failed for file: {self.key[2]}") from e

    def abort(self):
        try:
            self.out.close()
        finally:
            if os.path.exists(self.temp):
                os.unlink(self.temp)


class FileStore:
    def __init__(self, files_dir: str):
        self.directory = os.path.join(files_dir, STORAGE_DIR)
        self.active: Optional[_Upload] = None
        self.completed = 0

    def chunk(self, schema: str, storage_name: str, file_path: str, data: bytes, is_last: bool,
              expected: Optional[int]) -> Optional[str]:
        """Receives a chunk of a file of a table of `schema`; returns where the file was stored if this chunk completed it."""
        key = (schema, storage_name, file_path)
        if self.active is not None and self.active.key != key:
            self.abort()
            raise SdkException("Multiple file uploads detected. Only one file upload can be active at a time.")
        if self.active is None:
            if not file_path or file_path.endswith("/"):
                raise SdkException("File upload path must include a file name.")
            if expected is not None and expected < 0:
                raise SdkException("File upload expected bytes must not be negative.")
            self.active = _Upload(key, self.directory, schema, expected)
        if data:
            self.active.write(data)
        if is_last:
            upload, self.active = self.active, None
            upload.complete()
            self.completed += 1
            return upload.target
        return None

    def abort(self):
        """The sync ended while a file was only partly received."""
        active, self.active = self.active, None
        if active is not None:
            active.abort()
