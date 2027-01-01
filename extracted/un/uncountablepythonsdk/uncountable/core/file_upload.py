import asyncio
import mimetypes
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO
from pathlib import Path
from typing import Literal, assert_never

import aiohttp
import aiotus
import msgspec
import simplejson as json

from pkgs.serialization_util import serialize_for_storage
from uncountable.core.tls import resolve_aiohttp_verification
from uncountable.integration.telemetry import Logger, push_scope_optional
from uncountable.types import uploader_t

_CHUNK_SIZE = 5 * 1024 * 1024  # s3 requires 5MiB minimum
_PARSED_FILE_DATA_FILENAME = "parsed_file_data.json"
_PARSED_FILE_DATA_CONTENT_TYPE = "application/json"


class FileUploadType(StrEnum):
    MEDIA_FILE_UPLOAD = "MEDIA_FILE_UPLOAD"
    DATA_FILE_UPLOAD = "DATA_FILE_UPLOAD"
    UPLOADER_FILE_UPLOAD = "UPLOADER_FILE_UPLOAD"


@dataclass(kw_only=True)
class MediaFileUpload:
    """Upload file from a path on disk"""

    path: str
    type: Literal[FileUploadType.MEDIA_FILE_UPLOAD] = FileUploadType.MEDIA_FILE_UPLOAD


@dataclass(kw_only=True)
class DataFileUpload:
    data: BytesIO
    name: str
    type: Literal[FileUploadType.DATA_FILE_UPLOAD] = FileUploadType.DATA_FILE_UPLOAD


@dataclass(kw_only=True)
class UploaderFileUpload:
    parsed_file_data: list[uploader_t.ParsedFileData]
    type: Literal[FileUploadType.UPLOADER_FILE_UPLOAD] = (
        FileUploadType.UPLOADER_FILE_UPLOAD
    )


FileUpload = MediaFileUpload | DataFileUpload | UploaderFileUpload


@dataclass(kw_only=True)
class FileBytes:
    name: str
    bytes_data: BytesIO
    content_type: str | None


def _guess_content_type(*, file_name: str) -> str | None:
    content_type, encoding = mimetypes.MimeTypes().guess_type(file_name)
    if encoding is not None:
        return None
    return content_type


def _build_parsed_file_data_bytes(
    *, parsed_file_data: list[uploader_t.ParsedFileData]
) -> FileBytes:
    buffer = BytesIO()
    buffer.write(b'{"parsed_file_data": [')
    for index, file_data in enumerate(parsed_file_data):
        if index > 0:
            buffer.write(b", ")
        serialized_file_data = serialize_for_storage(file_data)
        buffer.write(json.dumps(serialized_file_data).encode("utf-8"))
    buffer.write(b"]}")
    buffer.seek(0)
    return FileBytes(
        name=_PARSED_FILE_DATA_FILENAME,
        bytes_data=buffer,
        content_type=_PARSED_FILE_DATA_CONTENT_TYPE,
    )


@contextmanager
def file_upload_data(file_upload: FileUpload) -> Generator[FileBytes, None, None]:
    match file_upload:
        case MediaFileUpload():
            file_name = Path(file_upload.path).name
            with open(file_upload.path, "rb") as f:
                yield FileBytes(
                    name=file_name,
                    bytes_data=BytesIO(f.read()),
                    content_type=_guess_content_type(file_name=file_name),
                )
        case DataFileUpload():
            yield FileBytes(
                name=file_upload.name,
                bytes_data=file_upload.data,
                content_type=_guess_content_type(file_name=file_upload.name),
            )
        case UploaderFileUpload():
            yield _build_parsed_file_data_bytes(
                parsed_file_data=file_upload.parsed_file_data
            )


@dataclass(kw_only=True)
class UploadedFile:
    name: str
    file_id: int


class UploadFailed(Exception):
    pass


class UploadRejected(msgspec.Struct, kw_only=True, frozen=True):
    message: str
    response_status: int | None


@dataclass(kw_only=True)
class _SentRequest:
    method: str
    url: str
    response_status: int | None


class _LastSentRequestRecorder:
    last_sent_request: _SentRequest | None

    def __init__(self) -> None:
        self.last_sent_request = None

    async def __call__(
        self, request: aiohttp.ClientRequest, handler: aiohttp.ClientHandlerType
    ) -> aiohttp.ClientResponse:
        sent_request = _SentRequest(
            method=request.method, url=str(request.url), response_status=None
        )
        self.last_sent_request = sent_request
        response = await handler(request)
        sent_request.response_status = response.status
        return response


def _upload_failed_message(
    *, file_name: str, last_sent_request: _SentRequest | None
) -> str:
    if last_sent_request is None:
        return f"Failed to upload: {file_name}"
    outcome = (
        "got no response"
        if last_sent_request.response_status is None
        else f"returned {last_sent_request.response_status}"
    )
    return (
        f"Failed to upload: {file_name}: last request {last_sent_request.method}"
        f" {last_sent_request.url} {outcome}"
    )


class FileUploader:
    _base_url: str
    _app_base_url: str
    _allow_insecure_tls: bool

    def __init__(
        self,
        *,
        base_url: str,
        allow_insecure_tls: bool = False,
        logger: Logger | None = None,
        app_base_url: str | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._app_base_url = (
            app_base_url.rstrip("/") if app_base_url is not None else self._base_url
        )
        self._allow_insecure_tls = allow_insecure_tls
        self._logger = logger

    async def _upload_file(
        self, *, file_upload: FileUpload, auth_headers: dict[str, str]
    ) -> UploadedFile | UploadRejected:
        creation_url = f"{self._app_base_url}/api/external/file_upload/files"
        tls_verification = resolve_aiohttp_verification(
            allow_insecure_tls=self._allow_insecure_tls
        )
        last_sent_request_recorder = _LastSentRequestRecorder()
        async with (
            aiohttp.ClientSession(
                headers={"Origin": self._base_url, **auth_headers},
                middlewares=[last_sent_request_recorder],
            ) as session,
        ):
            attributes = {}
            match file_upload:
                case MediaFileUpload():
                    attributes["file_path"] = file_upload.path
                case DataFileUpload():
                    attributes["file_name"] = file_upload.name
                case UploaderFileUpload():
                    attributes["file_name"] = _PARSED_FILE_DATA_FILENAME
                case _:
                    assert_never(file_upload)
            with push_scope_optional(
                self._logger, "upload_file", attributes=attributes
            ):
                if self._logger is not None:
                    self._logger.log_debug("Uploading file", attributes=attributes)
                with file_upload_data(file_upload) as file_bytes:
                    file_bytes.bytes_data.seek(0)
                    if file_bytes.bytes_data.read(1) == b"":
                        raise UploadFailed(
                            f"Failed to upload empty file: {file_bytes.name}"
                        )
                    file_bytes.bytes_data.seek(0)
                    upload_metadata = {"filename": file_bytes.name.encode()}
                    if file_bytes.content_type is not None:
                        upload_metadata["filetype"] = file_bytes.content_type.encode()
                    location = await aiotus.upload(
                        creation_url,
                        file_bytes.bytes_data,
                        upload_metadata,
                        client_session=session,
                        config=aiotus.RetryConfiguration(ssl=tls_verification),
                        chunksize=_CHUNK_SIZE,
                    )
                    if location is None:
                        last_sent_request = last_sent_request_recorder.last_sent_request
                        return UploadRejected(
                            message=_upload_failed_message(
                                file_name=file_bytes.name,
                                last_sent_request=last_sent_request,
                            ),
                            response_status=None
                            if last_sent_request is None
                            else last_sent_request.response_status,
                        )
                    return UploadedFile(
                        name=file_bytes.name, file_id=int(location.path.split("/")[-1])
                    )

    def upload_file(
        self, *, file_upload: FileUpload, auth_headers: dict[str, str]
    ) -> UploadedFile | UploadRejected:
        return asyncio.run(
            self._upload_file(file_upload=file_upload, auth_headers=auth_headers)
        )
