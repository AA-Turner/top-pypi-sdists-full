from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_media_offload_objects_body import DeleteMediaOffloadObjectsBody
from ...models.delete_media_offload_objects_response_200 import DeleteMediaOffloadObjectsResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DeleteMediaOffloadObjectsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/media-offload/deletions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeleteMediaOffloadObjectsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DeleteMediaOffloadObjectsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeleteMediaOffloadObjectsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: DeleteMediaOffloadObjectsBody,
) -> Response[DeleteMediaOffloadObjectsResponse200 | Error]:
    """Delete this site's own offloaded files (the customer deleted them in WordPress).

     Called by the Zinn® Media Offload plugin with a bearer plugin token when the customer deletes a
    media file in WordPress, naming that attachment's object keys (the original and every generated
    size). This is how a customer frees space; nothing is deleted on Zinn®'s own initiative.

    Every key is the FULL object key, as the upload ticket named it, and must sit under this site's own
    storage folder (`<prefix>/...`). A key anywhere else (another site's or organisation's folder, the
    bucket root, the folder itself) refuses the whole request with `403` `KEY_OUTSIDE_SITE`, writes an
    audit row, and deletes nothing; it is never re-rooted. An empty key, a `.`/`..` segment, a leading
    `/`, a backslash, `%`, `*` or any other character outside the key alphabet is refused with `422`
    `INVALID_KEY` and nothing is deleted. There is no wildcard, listing or empty-the-bucket form. At
    most 100 keys per request (`422` `TOO_MANY_KEYS` with `max_keys`; the plugin sends smaller batches).
    Deleting a key that no longer exists succeeds, so a retry is safe. Works while uploads are refused
    at the storage cap, while offload is paused and while the account is not in good standing. Every
    call writes one audit row with the count and the site, never the file names. Usage, and so the cap,
    follows at the next measurement (within 24 hours).

    Args:
        body (DeleteMediaOffloadObjectsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteMediaOffloadObjectsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: DeleteMediaOffloadObjectsBody,
) -> DeleteMediaOffloadObjectsResponse200 | Error | None:
    """Delete this site's own offloaded files (the customer deleted them in WordPress).

     Called by the Zinn® Media Offload plugin with a bearer plugin token when the customer deletes a
    media file in WordPress, naming that attachment's object keys (the original and every generated
    size). This is how a customer frees space; nothing is deleted on Zinn®'s own initiative.

    Every key is the FULL object key, as the upload ticket named it, and must sit under this site's own
    storage folder (`<prefix>/...`). A key anywhere else (another site's or organisation's folder, the
    bucket root, the folder itself) refuses the whole request with `403` `KEY_OUTSIDE_SITE`, writes an
    audit row, and deletes nothing; it is never re-rooted. An empty key, a `.`/`..` segment, a leading
    `/`, a backslash, `%`, `*` or any other character outside the key alphabet is refused with `422`
    `INVALID_KEY` and nothing is deleted. There is no wildcard, listing or empty-the-bucket form. At
    most 100 keys per request (`422` `TOO_MANY_KEYS` with `max_keys`; the plugin sends smaller batches).
    Deleting a key that no longer exists succeeds, so a retry is safe. Works while uploads are refused
    at the storage cap, while offload is paused and while the account is not in good standing. Every
    call writes one audit row with the count and the site, never the file names. Usage, and so the cap,
    follows at the next measurement (within 24 hours).

    Args:
        body (DeleteMediaOffloadObjectsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteMediaOffloadObjectsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: DeleteMediaOffloadObjectsBody,
) -> Response[DeleteMediaOffloadObjectsResponse200 | Error]:
    """Delete this site's own offloaded files (the customer deleted them in WordPress).

     Called by the Zinn® Media Offload plugin with a bearer plugin token when the customer deletes a
    media file in WordPress, naming that attachment's object keys (the original and every generated
    size). This is how a customer frees space; nothing is deleted on Zinn®'s own initiative.

    Every key is the FULL object key, as the upload ticket named it, and must sit under this site's own
    storage folder (`<prefix>/...`). A key anywhere else (another site's or organisation's folder, the
    bucket root, the folder itself) refuses the whole request with `403` `KEY_OUTSIDE_SITE`, writes an
    audit row, and deletes nothing; it is never re-rooted. An empty key, a `.`/`..` segment, a leading
    `/`, a backslash, `%`, `*` or any other character outside the key alphabet is refused with `422`
    `INVALID_KEY` and nothing is deleted. There is no wildcard, listing or empty-the-bucket form. At
    most 100 keys per request (`422` `TOO_MANY_KEYS` with `max_keys`; the plugin sends smaller batches).
    Deleting a key that no longer exists succeeds, so a retry is safe. Works while uploads are refused
    at the storage cap, while offload is paused and while the account is not in good standing. Every
    call writes one audit row with the count and the site, never the file names. Usage, and so the cap,
    follows at the next measurement (within 24 hours).

    Args:
        body (DeleteMediaOffloadObjectsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeleteMediaOffloadObjectsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: DeleteMediaOffloadObjectsBody,
) -> DeleteMediaOffloadObjectsResponse200 | Error | None:
    """Delete this site's own offloaded files (the customer deleted them in WordPress).

     Called by the Zinn® Media Offload plugin with a bearer plugin token when the customer deletes a
    media file in WordPress, naming that attachment's object keys (the original and every generated
    size). This is how a customer frees space; nothing is deleted on Zinn®'s own initiative.

    Every key is the FULL object key, as the upload ticket named it, and must sit under this site's own
    storage folder (`<prefix>/...`). A key anywhere else (another site's or organisation's folder, the
    bucket root, the folder itself) refuses the whole request with `403` `KEY_OUTSIDE_SITE`, writes an
    audit row, and deletes nothing; it is never re-rooted. An empty key, a `.`/`..` segment, a leading
    `/`, a backslash, `%`, `*` or any other character outside the key alphabet is refused with `422`
    `INVALID_KEY` and nothing is deleted. There is no wildcard, listing or empty-the-bucket form. At
    most 100 keys per request (`422` `TOO_MANY_KEYS` with `max_keys`; the plugin sends smaller batches).
    Deleting a key that no longer exists succeeds, so a retry is safe. Works while uploads are refused
    at the storage cap, while offload is paused and while the account is not in good standing. Every
    call writes one audit row with the count and the site, never the file names. Usage, and so the cap,
    follows at the next measurement (within 24 hours).

    Args:
        body (DeleteMediaOffloadObjectsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeleteMediaOffloadObjectsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
