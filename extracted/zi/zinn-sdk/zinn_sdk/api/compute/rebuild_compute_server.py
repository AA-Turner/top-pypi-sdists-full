from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_rebuild_request import ComputeRebuildRequest
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeRebuildRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/rebuild".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[ComputeServer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeRebuildRequest,
) -> Response[ComputeServer | Error]:
    """Reinstall a server's operating system.

     ⛔⛔ **Destructive: everything on the disk is erased and cannot be recovered.** The machine comes back
    on a fresh image, so the answer carries `power_state: rebooting` and a client polls from there.

    Three guards, and none of them is optional. The caller needs `sites.delete` rather than the key that
    merely spends money — `dev` may commit the organisation to a billable resource without being trusted
    to destroy data, so this is deliberately **not** the key `resizeComputeServer` uses. The typed
    confirmation is re-checked **server-side**, because a dialog a client owns is a dialog an API caller
    skips: `confirm` must equal the server's `name` exactly, compared case-sensitively after surrounding
    whitespace, and anything else is `422`. And the action is audit-logged **before** the provider is
    called and left in place whatever happens, because an audit row written only on success leaves no
    trace of an attempted wipe that errored halfway — precisely the event an investigation is looking
    for.

    ⛔ **`503` is the expected answer today, and it is honest.** No adapter currently advertises rebuild:
    a usable one needs the provider's own operating-system list, and an OS token we guessed would wipe a
    customer's machine and reinstall the wrong thing. It is a `503` rather than a `422` because it is
    **our** gap, and a customer told "invalid input" for a control nobody wired would retype the same
    thing for ever. `404` for a server that is not the caller's; `422` for an empty `operating_system`
    or a machine that is not `active`. Requires `sites.view` **and** `sites.delete`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRebuildRequest): ⛔ **Destructive.** `confirm` must be the server's exact
            name. It is checked server-side, not merely in a dialog: a confirmation a client alone
            enforces is a confirmation an API caller skips, and this one reinstalls the operating
            system over everything on the disk.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeRebuildRequest,
) -> ComputeServer | Error | None:
    """Reinstall a server's operating system.

     ⛔⛔ **Destructive: everything on the disk is erased and cannot be recovered.** The machine comes back
    on a fresh image, so the answer carries `power_state: rebooting` and a client polls from there.

    Three guards, and none of them is optional. The caller needs `sites.delete` rather than the key that
    merely spends money — `dev` may commit the organisation to a billable resource without being trusted
    to destroy data, so this is deliberately **not** the key `resizeComputeServer` uses. The typed
    confirmation is re-checked **server-side**, because a dialog a client owns is a dialog an API caller
    skips: `confirm` must equal the server's `name` exactly, compared case-sensitively after surrounding
    whitespace, and anything else is `422`. And the action is audit-logged **before** the provider is
    called and left in place whatever happens, because an audit row written only on success leaves no
    trace of an attempted wipe that errored halfway — precisely the event an investigation is looking
    for.

    ⛔ **`503` is the expected answer today, and it is honest.** No adapter currently advertises rebuild:
    a usable one needs the provider's own operating-system list, and an OS token we guessed would wipe a
    customer's machine and reinstall the wrong thing. It is a `503` rather than a `422` because it is
    **our** gap, and a customer told "invalid input" for a control nobody wired would retype the same
    thing for ever. `404` for a server that is not the caller's; `422` for an empty `operating_system`
    or a machine that is not `active`. Requires `sites.view` **and** `sites.delete`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRebuildRequest): ⛔ **Destructive.** `confirm` must be the server's exact
            name. It is checked server-side, not merely in a dialog: a confirmation a client alone
            enforces is a confirmation an API caller skips, and this one reinstalls the operating
            system over everything on the disk.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeRebuildRequest,
) -> Response[ComputeServer | Error]:
    """Reinstall a server's operating system.

     ⛔⛔ **Destructive: everything on the disk is erased and cannot be recovered.** The machine comes back
    on a fresh image, so the answer carries `power_state: rebooting` and a client polls from there.

    Three guards, and none of them is optional. The caller needs `sites.delete` rather than the key that
    merely spends money — `dev` may commit the organisation to a billable resource without being trusted
    to destroy data, so this is deliberately **not** the key `resizeComputeServer` uses. The typed
    confirmation is re-checked **server-side**, because a dialog a client owns is a dialog an API caller
    skips: `confirm` must equal the server's `name` exactly, compared case-sensitively after surrounding
    whitespace, and anything else is `422`. And the action is audit-logged **before** the provider is
    called and left in place whatever happens, because an audit row written only on success leaves no
    trace of an attempted wipe that errored halfway — precisely the event an investigation is looking
    for.

    ⛔ **`503` is the expected answer today, and it is honest.** No adapter currently advertises rebuild:
    a usable one needs the provider's own operating-system list, and an OS token we guessed would wipe a
    customer's machine and reinstall the wrong thing. It is a `503` rather than a `422` because it is
    **our** gap, and a customer told "invalid input" for a control nobody wired would retype the same
    thing for ever. `404` for a server that is not the caller's; `422` for an empty `operating_system`
    or a machine that is not `active`. Requires `sites.view` **and** `sites.delete`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRebuildRequest): ⛔ **Destructive.** `confirm` must be the server's exact
            name. It is checked server-side, not merely in a dialog: a confirmation a client alone
            enforces is a confirmation an API caller skips, and this one reinstalls the operating
            system over everything on the disk.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeRebuildRequest,
) -> ComputeServer | Error | None:
    """Reinstall a server's operating system.

     ⛔⛔ **Destructive: everything on the disk is erased and cannot be recovered.** The machine comes back
    on a fresh image, so the answer carries `power_state: rebooting` and a client polls from there.

    Three guards, and none of them is optional. The caller needs `sites.delete` rather than the key that
    merely spends money — `dev` may commit the organisation to a billable resource without being trusted
    to destroy data, so this is deliberately **not** the key `resizeComputeServer` uses. The typed
    confirmation is re-checked **server-side**, because a dialog a client owns is a dialog an API caller
    skips: `confirm` must equal the server's `name` exactly, compared case-sensitively after surrounding
    whitespace, and anything else is `422`. And the action is audit-logged **before** the provider is
    called and left in place whatever happens, because an audit row written only on success leaves no
    trace of an attempted wipe that errored halfway — precisely the event an investigation is looking
    for.

    ⛔ **`503` is the expected answer today, and it is honest.** No adapter currently advertises rebuild:
    a usable one needs the provider's own operating-system list, and an OS token we guessed would wipe a
    customer's machine and reinstall the wrong thing. It is a `503` rather than a `422` because it is
    **our** gap, and a customer told "invalid input" for a control nobody wired would retype the same
    thing for ever. `404` for a server that is not the caller's; `422` for an empty `operating_system`
    or a machine that is not `active`. Requires `sites.view` **and** `sites.delete`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeRebuildRequest): ⛔ **Destructive.** `confirm` must be the server's exact
            name. It is checked server-side, not merely in a dialog: a confirmation a client alone
            enforces is a confirmation an API caller skips, and this one reinstalls the operating
            system over everything on the disk.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
