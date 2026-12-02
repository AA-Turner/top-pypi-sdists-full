from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.known_fix import KnownFix
from ...models.record_known_fix_body import RecordKnownFixBody
from ...types import Response


def _get_kwargs(
    *,
    body: RecordKnownFixBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ops/known-fixes",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KnownFix | None:
    if response.status_code == 201:
        response_201 = KnownFix.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | KnownFix]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordKnownFixBody,
) -> Response[Error | KnownFix]:
    """Record that a morning-log-review signature is fixed, or is noise.

     docs/946 G15. `sig` is the 12-character id shown against an item in a morning log
    review digest (`#/digests`, kind `log_review`). A `fixed` signature that appears again
    after this moment is reported as RECURRED — an alarm at the top of the next review; a
    `noise` signature is skipped with no model call. Audited (`ops.known_fix.recorded`).
    A write: staff with `fleet.manage` only (a reader with `ops.deploys.read` alone gets 403).

    Args:
        body (RecordKnownFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KnownFix]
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
    client: AuthenticatedClient | Client,
    body: RecordKnownFixBody,
) -> Error | KnownFix | None:
    """Record that a morning-log-review signature is fixed, or is noise.

     docs/946 G15. `sig` is the 12-character id shown against an item in a morning log
    review digest (`#/digests`, kind `log_review`). A `fixed` signature that appears again
    after this moment is reported as RECURRED — an alarm at the top of the next review; a
    `noise` signature is skipped with no model call. Audited (`ops.known_fix.recorded`).
    A write: staff with `fleet.manage` only (a reader with `ops.deploys.read` alone gets 403).

    Args:
        body (RecordKnownFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KnownFix
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordKnownFixBody,
) -> Response[Error | KnownFix]:
    """Record that a morning-log-review signature is fixed, or is noise.

     docs/946 G15. `sig` is the 12-character id shown against an item in a morning log
    review digest (`#/digests`, kind `log_review`). A `fixed` signature that appears again
    after this moment is reported as RECURRED — an alarm at the top of the next review; a
    `noise` signature is skipped with no model call. Audited (`ops.known_fix.recorded`).
    A write: staff with `fleet.manage` only (a reader with `ops.deploys.read` alone gets 403).

    Args:
        body (RecordKnownFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KnownFix]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RecordKnownFixBody,
) -> Error | KnownFix | None:
    """Record that a morning-log-review signature is fixed, or is noise.

     docs/946 G15. `sig` is the 12-character id shown against an item in a morning log
    review digest (`#/digests`, kind `log_review`). A `fixed` signature that appears again
    after this moment is reported as RECURRED — an alarm at the top of the next review; a
    `noise` signature is skipped with no model call. Audited (`ops.known_fix.recorded`).
    A write: staff with `fleet.manage` only (a reader with `ops.deploys.read` alone gets 403).

    Args:
        body (RecordKnownFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KnownFix
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
