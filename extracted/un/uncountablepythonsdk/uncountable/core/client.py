import base64
import datetime as dt
import functools
import pathlib
import re
import typing
import zipfile
from dataclasses import dataclass, field
from datetime import UTC, timedelta
from decimal import Decimal
from enum import StrEnum
from http import HTTPStatus
from io import BytesIO
from typing import override
from urllib.parse import unquote, urljoin, urlparse
from uuid import uuid4

import requests
import simplejson as json
from opentelemetry.sdk.resources import Attributes
from requests.exceptions import JSONDecodeError

from pkgs.argument_parser import CachedParser
from pkgs.serialization_util import JsonValue, serialize_for_api
from uncountable.core.environment import get_version
from uncountable.core.tls import resolve_requests_verification
from uncountable.integration.telemetry import Logger, push_scope_optional
from uncountable.types import download_file_t, fetch_listing_t
from uncountable.types.client_base import APIRequest, ClientMethods
from uncountable.types.client_config import ClientConfigOptions
from uncountable.types.client_config_t import RequestContext
from uncountable.types.request_headers_t import (
    InternalRequestHeaders,
    MetadataHeaders,
    VersionHeaders,
)

from .file_upload import (
    FileUpload,
    FileUploader,
    UploadedFile,
    UploadFailed,
    UploadRejected,
)
from .transient_retries import (
    TRANSIENT_BACKOFF_BASE_SECONDS,
    RequestObserver,
    send_with_observer,
    send_with_transient_retries,
)
from .types import (
    AuthDetailsAll,
    AuthDetailsApiKey,
    AuthDetailsBearerToken,
    AuthDetailsOAuth,
)

DT = typing.TypeVar("DT")


class EndpointMethod(StrEnum):
    DELETE = "DELETE"
    GET = "GET"
    POST = "POST"


@dataclass(kw_only=True)
class HTTPRequestBase:
    method: EndpointMethod
    url: str
    headers: dict[str, str]


@dataclass(kw_only=True)
class HTTPGetRequest(HTTPRequestBase):
    method: EndpointMethod = EndpointMethod.GET
    query_params: dict[str, str]


@dataclass(kw_only=True)
class HTTPPostRequest(HTTPRequestBase):
    method: EndpointMethod = EndpointMethod.POST
    body: str | dict[str, str]


HTTPRequest = HTTPPostRequest | HTTPGetRequest


class ClientConfig(ClientConfigOptions, kw_only=True):
    transform_request: typing.Callable[[requests.Request], requests.Request] | None = (
        None
    )
    logger: Logger | None = None
    request_context: RequestContext | None = None
    read_attempt_timeout_secs: int | None = None
    transient_retry_backoff_base_secs: int = TRANSIENT_BACKOFF_BASE_SECONDS
    parse_floats_as_decimal: bool = False
    request_observer: RequestObserver | None = None
    auth_details_refresh: typing.Callable[[], AuthDetailsAll] | None = None


OAUTH_REFRESH_WINDOW_SECONDS = 60 * 5
OAUTH_TOKEN_REQUEST_TIMEOUT_SECONDS = 30
OAUTH_TOKEN_PATH = "/token/get_bearer_token"
READ_POST_PATH_SUFFIX = f"/{fetch_listing_t.ENDPOINT_PATH}"

REQUEST_METADATA_MAX_BYTES = 2048
REQUEST_METADATA_TRUNCATED_KEY = "_truncated"
_AUTHENTICATION_FAILURE_STATUS = HTTPStatus.FORBIDDEN


def _is_repeatable_request(
    *, request: requests.PreparedRequest, timeout: float | None
) -> bool:
    assert request.url is not None
    path = urlparse(request.url).path
    if path.endswith(OAUTH_TOKEN_PATH):
        return True
    is_read = request.method == EndpointMethod.GET or path.endswith(
        READ_POST_PATH_SUFFIX
    )
    return is_read and timeout is None


def _serialize_request_metadata(attributes: dict[str, JsonValue]) -> str:
    # Best-effort fit metadata into REQUEST_METADATA_MAX_BYTES. Values are
    # passed through as JsonValue so nested structure is preserved on the wire
    # (Datadog parses nested objects into a hierarchy). If the full payload
    # fits, send it as-is; otherwise drop entries until it fits and mark the
    # payload as truncated so the consumer knows data is missing.
    serialized = json.dumps(attributes)
    if len(serialized.encode("utf-8")) <= REQUEST_METADATA_MAX_BYTES:
        return serialized
    truncated: dict[str, JsonValue] = {REQUEST_METADATA_TRUNCATED_KEY: True}
    for key, value in attributes.items():
        if key == REQUEST_METADATA_TRUNCATED_KEY:
            continue
        candidate: dict[str, JsonValue] = {**truncated, key: value}
        if len(json.dumps(candidate).encode("utf-8")) > REQUEST_METADATA_MAX_BYTES:
            break
        truncated = candidate
    return json.dumps(truncated)


class APIResponseError(Exception):
    status_code: int
    message: str
    extra_details: dict[str, JsonValue] | None

    def __init__(
        self,
        status_code: int,
        message: str,
        extra_details: dict[str, JsonValue] | None,
        request_id: str,
    ) -> None:
        super().__init__(status_code, message, extra_details)
        self.status_code = status_code
        self.message = message
        self.extra_details = extra_details
        self.request_id = request_id

    @classmethod
    def construct_error(
        cls,
        status_code: int,
        extra_details: dict[str, JsonValue] | None,
        request_id: str,
    ) -> "APIResponseError":
        message: str
        match status_code:
            case 403:
                message = "unexpected: unauthorized"
            case 410:
                message = "unexpected: not found"
            case 400:
                message = "unexpected: bad arguments"
            case 501:
                message = "unexpected: unimplemented"
            case 504:
                message = "unexpected: timeout"
            case 404:
                message = "not found"
            case 409:
                message = "bad arguments"
            case 422:
                message = "unprocessable"
            case _:
                message = "unknown error"
        return APIResponseError(
            status_code=status_code,
            message=message,
            extra_details=extra_details,
            request_id=request_id,
        )

    @override
    def __str__(self) -> str:
        details_obj = {
            "request_id": self.request_id,
            "status_code": self.status_code,
            "extra_details": self.extra_details,
        }
        details = json.dumps(details_obj)
        return f"API response error ({self.status_code}): '{self.message}'. Details: {details}"


class SDKError(Exception):
    message: str
    request_id: str

    def __init__(self, message: str, *, request_id: str) -> None:
        super().__init__(message)
        self.message = message
        self.request_id = request_id

    @override
    def __str__(self) -> str:
        return f"internal SDK error (request id {self.request_id}), please contact Uncountable support: {self.message}"


@dataclass(kw_only=True)
class OAuthBearerTokenCache:
    token: str = field(repr=False)
    expires_at: dt.datetime


@dataclass(kw_only=True)
class GetOauthBearerTokenData:
    access_token: str = field(repr=False)
    expires_in: int
    token_type: str
    scope: str


oauth_bearer_token_data_parser = CachedParser(GetOauthBearerTokenData)


@dataclass
class DownloadedFile:
    name: str
    size: int
    data: BytesIO


DownloadedFiles = list[DownloadedFile]


class Client(ClientMethods):
    _parser_map: typing.ClassVar[dict[type, CachedParser]] = {}
    _auth_details: AuthDetailsAll
    _base_url: str
    _file_uploader: FileUploader
    _cfg: ClientConfig
    _oauth_bearer_token_cache: OAuthBearerTokenCache | None = None
    _session: requests.Session

    def __init__(
        self,
        *,
        base_url: str,
        auth_details: AuthDetailsAll,
        config: ClientConfig | None = None,
        app_base_url: str | None = None,
    ):
        self._auth_details = auth_details
        self._base_url = base_url
        self._cfg = config or ClientConfig()
        self._session = requests.Session()
        self._session.verify = resolve_requests_verification(
            allow_insecure_tls=self._cfg.allow_insecure_tls
        )
        self._file_uploader = FileUploader(
            base_url=app_base_url if app_base_url is not None else self._base_url,
            allow_insecure_tls=self._cfg.allow_insecure_tls,
            logger=self._cfg.logger,
            app_base_url=app_base_url,
        )

    @classmethod
    def _validate_response_status(
        cls, response: requests.Response, request_id: str
    ) -> None:
        if response.status_code < 200 or response.status_code > 299:
            extra_details: dict[str, JsonValue] | None = None
            try:
                data = response.json()
                extra_details = data
            except JSONDecodeError:
                extra_details = {
                    "body": response.text,
                }
            raise APIResponseError.construct_error(
                status_code=response.status_code,
                extra_details=extra_details,
                request_id=request_id,
            )

    def _get_response_json(
        self, response: requests.Response, request_id: str
    ) -> dict[str, JsonValue]:
        self._validate_response_status(response, request_id)
        try:
            parse_float = Decimal if self._cfg.parse_floats_as_decimal else float
            return typing.cast(
                dict[str, JsonValue], response.json(parse_float=parse_float)
            )
        except JSONDecodeError as e:
            raise SDKError("unable to process response", request_id=request_id) from e

    def _send_request(
        self,
        request: requests.Request,
        *,
        timeout: float | None = None,
    ) -> requests.Response:
        if self._cfg.extra_headers is not None:
            request.headers = {**request.headers, **self._cfg.extra_headers}
        if self._cfg.transform_request is not None:
            request = self._cfg.transform_request(request)
        prepared_request = request.prepare()
        if not _is_repeatable_request(request=prepared_request, timeout=timeout):
            return send_with_observer(
                send=functools.partial(
                    self._session.send, prepared_request, timeout=timeout
                ),
                observer=self._cfg.request_observer,
            )
        send = functools.partial(
            self._session.send,
            prepared_request,
            timeout=self._cfg.read_attempt_timeout_secs if timeout is None else timeout,
        )
        return send_with_transient_retries(
            send=send,
            logger=self._cfg.logger,
            backoff_base_secs=self._cfg.transient_retry_backoff_base_secs,
            observer=self._cfg.request_observer,
        )

    def _refreshed_auth_details_for_rejection(
        self, *, response_status: int | None
    ) -> AuthDetailsAll | None:
        if (
            response_status != _AUTHENTICATION_FAILURE_STATUS
            or self._cfg.auth_details_refresh is None
        ):
            return None
        return self._cfg.auth_details_refresh()

    def _send_request_with_auth_refresh(
        self,
        *,
        request: requests.Request,
        refreshed_request: typing.Callable[[], requests.Request],
        timeout: float | None,
    ) -> requests.Response:
        response = self._send_request(request, timeout=timeout)
        refreshed_auth_details = self._refreshed_auth_details_for_rejection(
            response_status=response.status_code
        )
        if refreshed_auth_details is None:
            return response
        self._auth_details = refreshed_auth_details
        return self._send_request(refreshed_request(), timeout=timeout)

    def _build_requests_request(self, http_request: HTTPRequest) -> requests.Request:
        match http_request:
            case HTTPGetRequest():
                request = requests.Request("GET", http_request.url)
                request.params = http_request.query_params
            case HTTPPostRequest():
                request = requests.Request(http_request.method, http_request.url)
                request.data = http_request.body
            case _:
                typing.assert_never(http_request)
        request.headers = http_request.headers
        return request

    @override
    def do_request(self, *, api_request: APIRequest, return_type: type[DT]) -> DT:
        request_id = str(uuid4())
        http_request = self._build_http_request(
            api_request=api_request, request_id=request_id
        )
        request = self._build_requests_request(http_request)
        attributes: Attributes = {
            "method": http_request.method,
            "endpoint": api_request.endpoint,
            "request_id": request_id,
        }
        with push_scope_optional(self._cfg.logger, "api_call", attributes=attributes):
            if self._cfg.logger is not None:
                self._cfg.logger.log_debug(api_request.endpoint, attributes=attributes)
            timeout = (
                api_request.request_options.timeout_secs
                if api_request.request_options is not None
                else None
            )
            if self._cfg.request_observer is not None:
                self._cfg.request_observer.logical_request_started()
            response = self._send_request_with_auth_refresh(
                request=request,
                refreshed_request=lambda: self._build_requests_request(
                    self._build_http_request(
                        api_request=api_request, request_id=request_id
                    )
                ),
                timeout=timeout,
            )
            if self._cfg.logger is not None:
                self._cfg.logger.set_span_attribute(
                    "http.status_code", response.status_code
                )
        response_data = self._get_response_json(response, request_id=request_id)
        cached_parser = self._get_cached_parser(return_type)
        try:
            data = response_data["data"]
            return cached_parser.parse_api(data)
        except (ValueError, JSONDecodeError, KeyError) as e:
            raise SDKError("unable to process response", request_id=request_id) from e

    def _get_cached_parser(self, data_type: type[DT]) -> CachedParser[DT]:
        if data_type not in self._parser_map:
            self._parser_map[data_type] = CachedParser(data_type)
        return self._parser_map[data_type]

    def _get_oauth_bearer_token(self, *, oauth_details: AuthDetailsOAuth) -> str:
        if (
            self._oauth_bearer_token_cache is None
            or (
                self._oauth_bearer_token_cache.expires_at - dt.datetime.now(tz=UTC)
            ).total_seconds()
            < OAUTH_REFRESH_WINDOW_SECONDS
        ):
            refresh_url = urljoin(self._base_url, OAUTH_TOKEN_PATH)
            request = requests.Request("POST", refresh_url)
            request.data = {
                "client_secret": oauth_details.refresh_token,
                "scope": oauth_details.scope,
                "grant_type": "client_credentials",
            }
            if self._cfg.request_observer is not None:
                self._cfg.request_observer.logical_request_started()
            response = self._send_request(
                request, timeout=OAUTH_TOKEN_REQUEST_TIMEOUT_SECONDS
            )
            data = self._get_response_json(response, request_id=str(uuid4()))
            token_data = oauth_bearer_token_data_parser.parse_storage(data)
            self._oauth_bearer_token_cache = OAuthBearerTokenCache(
                token=token_data.access_token,
                expires_at=dt.datetime.now(tz=UTC)
                + timedelta(seconds=token_data.expires_in),
            )

        return self._oauth_bearer_token_cache.token

    def _build_auth_headers(self) -> dict[str, str]:
        match self._auth_details:
            case AuthDetailsApiKey():
                encoded = base64.standard_b64encode(
                    f"{self._auth_details.api_id}:{self._auth_details.api_secret_key}".encode()
                ).decode("utf-8")
                return {"Authorization": f"Basic {encoded}"}
            case AuthDetailsOAuth():
                token = self._get_oauth_bearer_token(oauth_details=self._auth_details)
                return {"Authorization": f"Bearer {token}"}
            case AuthDetailsBearerToken():
                return {"Authorization": f"Bearer {self._auth_details.token}"}
        typing.assert_never(self._auth_details)

    def _build_http_request(
        self, *, api_request: APIRequest, request_id: str
    ) -> HTTPRequest:
        headers = self._build_auth_headers()
        headers[InternalRequestHeaders.REQUEST_ID] = request_id
        headers[VersionHeaders.UNC_SDK_VERSION] = get_version()
        if self._cfg.logger is not None:
            attributes = self._cfg.logger.get_attributes()
            if len(attributes) > 0:
                headers[MetadataHeaders.METADATA] = _serialize_request_metadata(
                    attributes
                )
        if self._cfg.request_context is not None:
            if self._cfg.request_context.user_locale is not None:
                headers["X-User-Locale"] = self._cfg.request_context.user_locale
            if self._cfg.request_context.user_timezone is not None:
                headers["X-User-Timezone"] = self._cfg.request_context.user_timezone
        method = api_request.method.lower()
        data = {"data": json.dumps(serialize_for_api(api_request.args))}
        match method:
            case "get":
                return HTTPGetRequest(
                    method=EndpointMethod.GET,
                    url=urljoin(self._base_url, api_request.endpoint),
                    query_params=data,
                    headers=headers,
                )
            case "post":
                return HTTPPostRequest(
                    method=EndpointMethod.POST,
                    url=urljoin(self._base_url, api_request.endpoint),
                    body=data,
                    headers=headers,
                )
            case "delete":
                return HTTPPostRequest(
                    method=EndpointMethod.DELETE,
                    url=urljoin(self._base_url, api_request.endpoint),
                    body=data,
                    headers=headers,
                )
            case _:
                raise ValueError(f"unsupported request method: {method}")

    def _get_downloaded_filename(self, *, cd: str | None) -> str:
        if not cd:
            return "Unknown"

        fname = re.findall(r"filename\*=UTF-8''(.+)", cd)
        if fname:
            return unquote(fname[0])

        fname = re.findall(r'filename="?(.+)"?', cd)
        if fname:
            return str(fname[0].strip('"'))

        return "Unknown"

    def download_files(
        self, *, file_query: download_file_t.FileDownloadQuery
    ) -> DownloadedFiles:
        """Download a file from uncountable."""
        request_id = str(uuid4())
        api_request = APIRequest(
            method=download_file_t.ENDPOINT_METHOD,
            endpoint=download_file_t.ENDPOINT_PATH,
            args=download_file_t.Arguments(
                file_query=file_query,
            ),
        )
        http_request = self._build_http_request(
            api_request=api_request, request_id=request_id
        )
        assert isinstance(http_request, HTTPGetRequest)
        if self._cfg.request_observer is not None:
            self._cfg.request_observer.logical_request_started()
        response = self._send_request_with_auth_refresh(
            request=self._build_requests_request(http_request),
            refreshed_request=lambda: self._build_requests_request(
                self._build_http_request(api_request=api_request, request_id=request_id)
            ),
            timeout=None,
        )

        if response.status_code == 404:
            return []

        self._validate_response_status(response, request_id)

        content = response.content
        content_disposition = response.headers.get("Content-Disposition", None)
        file_download_type = response.headers.get(
            download_file_t.UNC_FILE_DOWNLOAD_TYPE_HEADER, None
        )
        if file_download_type == download_file_t.FileDownloadType.ARCHIVE:
            archive = zipfile.ZipFile(BytesIO(content))
            files: list[DownloadedFile] = []

            for filepath in archive.namelist():
                with archive.open(filepath, "r") as f:
                    filename = pathlib.Path(filepath).name
                    read_file = f.read()
                    files.append(
                        DownloadedFile(
                            name=filename,
                            size=len(read_file),
                            data=BytesIO(read_file),
                        )
                    )
            return files

        return [
            DownloadedFile(
                name=self._get_downloaded_filename(cd=content_disposition),
                size=len(content),
                data=BytesIO(content),
            )
        ]

    def _upload_file_with_auth_refresh(
        self, *, file_upload: FileUpload
    ) -> UploadedFile:
        result = self._file_uploader.upload_file(
            file_upload=file_upload, auth_headers=self._build_auth_headers()
        )
        if isinstance(result, UploadRejected):
            refreshed_auth_details = self._refreshed_auth_details_for_rejection(
                response_status=result.response_status
            )
            if refreshed_auth_details is not None:
                self._auth_details = refreshed_auth_details
                result = self._file_uploader.upload_file(
                    file_upload=file_upload, auth_headers=self._build_auth_headers()
                )
        match result:
            case UploadedFile():
                return result
            case UploadRejected():
                raise UploadFailed(result.message)
            case _:
                typing.assert_never(result)

    def upload_files(self, *, file_uploads: list[FileUpload]) -> list[UploadedFile]:
        """Upload files to uncountable, returning file ids that are usable with other SDK operations."""
        return [
            self._upload_file_with_auth_refresh(file_upload=file_upload)
            for file_upload in file_uploads
        ]
