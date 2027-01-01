from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.operation_failed import OperationFailed
from ...models.payload_too_large import PayloadTooLarge
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unsupported_media_type import UnsupportedMediaType
from ...models.write_result import WriteResult
from ...types import UNSET, Response


def _get_kwargs(
    session_id: str,
    *,
    path: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sessions/{session_id}/files/upload".format(
            session_id=quote(str(session_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    if response.status_code == 200:

        def _parse_response_200(data: object) -> OperationFailed | WriteResult:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = WriteResult.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = OperationFailed.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = PayloadTooLarge.from_dict(response.json())

        return response_413

    if response.status_code == 415:
        response_415 = UnsupportedMediaType.from_dict(response.json())

        return response_415

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    """Uploads a whole file of any type, making its folders: the body is its
    bytes, 10 MiB at most. The last write wins. The agents service's runtime
    stores with it the files people send with their messages (docs/adr/0003),
    under `attachments/`, which no other operation writes (`read_only`,
    docs/adr/0005); no model is given it.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A path relative to `/mnt`, where the jail holds the resources
            (`root/campaigns/c1/brief.md`) the session's own folder (`session/notes.md`) and its
            attachments, read-only (`attachments/<id>/brief.pdf`): one that leads outside them is
            refused (`outside_resources`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | OperationFailed | WriteResult | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Uploads a whole file of any type, making its folders: the body is its
    bytes, 10 MiB at most. The last write wins. The agents service's runtime
    stores with it the files people send with their messages (docs/adr/0003),
    under `attachments/`, which no other operation writes (`read_only`,
    docs/adr/0005); no model is given it.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A path relative to `/mnt`, where the jail holds the resources
            (`root/campaigns/c1/brief.md`) the session's own folder (`session/notes.md`) and its
            attachments, read-only (`attachments/<id>/brief.pdf`): one that leads outside them is
            refused (`outside_resources`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | OperationFailed | WriteResult | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
    """

    return sync_detailed(
        session_id=session_id,
        client=client,
        path=path,
    ).parsed


async def asyncio_detailed(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Response[
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
]:
    """Uploads a whole file of any type, making its folders: the body is its
    bytes, 10 MiB at most. The last write wins. The agents service's runtime
    stores with it the files people send with their messages (docs/adr/0003),
    under `attachments/`, which no other operation writes (`read_only`,
    docs/adr/0005); no model is given it.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A path relative to `/mnt`, where the jail holds the resources
            (`root/campaigns/c1/brief.md`) the session's own folder (`session/notes.md`) and its
            attachments, read-only (`attachments/<id>/brief.pdf`): one that leads outside them is
            refused (`outside_resources`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | OperationFailed | WriteResult | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | OperationFailed
    | WriteResult
    | PayloadTooLarge
    | ServerError
    | Unauthorized
    | UnsupportedMediaType
    | None
):
    """Uploads a whole file of any type, making its folders: the body is its
    bytes, 10 MiB at most. The last write wins. The agents service's runtime
    stores with it the files people send with their messages (docs/adr/0003),
    under `attachments/`, which no other operation writes (`read_only`,
    docs/adr/0005); no model is given it.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A path relative to `/mnt`, where the jail holds the resources
            (`root/campaigns/c1/brief.md`) the session's own folder (`session/notes.md`) and its
            attachments, read-only (`attachments/<id>/brief.pdf`): one that leads outside them is
            refused (`outside_resources`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | OperationFailed | WriteResult | PayloadTooLarge | ServerError | Unauthorized | UnsupportedMediaType
    """

    return (
        await asyncio_detailed(
            session_id=session_id,
            client=client,
            path=path,
        )
    ).parsed
