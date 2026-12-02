from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_platform_transfer import StaffPlatformTransfer
from ...models.staff_platform_transfer_update import StaffPlatformTransferUpdate
from ...types import Response


def _get_kwargs(
    transfer_id: UUID,
    *,
    body: StaffPlatformTransferUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/platform-transfers/{transfer_id}".format(
            transfer_id=quote(str(transfer_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffPlatformTransfer | None:
    if response.status_code == 200:
        response_200 = StaffPlatformTransfer.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffPlatformTransfer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffPlatformTransferUpdate,
) -> Response[Error | StaffPlatformTransfer]:
    """Advance, assign or tick the SEO checks on a transfer (staff).

     Every field is optional and only the ones present are applied, so two people editing different
    fields cannot overwrite each other with defaults.

    **The SEO checks are applied before the status**, so ticking the last box and completing in one
    request works. Completion is REFUSED while any check is outstanding, and a ticked `redirects_mapped`
    with a zero `redirect_count` counts as outstanding — a tick-box alone cannot tell "mapped 4,000
    URLs" from "ticked it". The `422` names which checks are missing.

    Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        body (StaffPlatformTransferUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffPlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffPlatformTransferUpdate,
) -> Error | StaffPlatformTransfer | None:
    """Advance, assign or tick the SEO checks on a transfer (staff).

     Every field is optional and only the ones present are applied, so two people editing different
    fields cannot overwrite each other with defaults.

    **The SEO checks are applied before the status**, so ticking the last box and completing in one
    request works. Completion is REFUSED while any check is outstanding, and a ticked `redirects_mapped`
    with a zero `redirect_count` counts as outstanding — a tick-box alone cannot tell "mapped 4,000
    URLs" from "ticked it". The `422` names which checks are missing.

    Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        body (StaffPlatformTransferUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffPlatformTransfer
    """

    return sync_detailed(
        transfer_id=transfer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffPlatformTransferUpdate,
) -> Response[Error | StaffPlatformTransfer]:
    """Advance, assign or tick the SEO checks on a transfer (staff).

     Every field is optional and only the ones present are applied, so two people editing different
    fields cannot overwrite each other with defaults.

    **The SEO checks are applied before the status**, so ticking the last box and completing in one
    request works. Completion is REFUSED while any check is outstanding, and a ticked `redirects_mapped`
    with a zero `redirect_count` counts as outstanding — a tick-box alone cannot tell "mapped 4,000
    URLs" from "ticked it". The `422` names which checks are missing.

    Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        body (StaffPlatformTransferUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffPlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StaffPlatformTransferUpdate,
) -> Error | StaffPlatformTransfer | None:
    """Advance, assign or tick the SEO checks on a transfer (staff).

     Every field is optional and only the ones present are applied, so two people editing different
    fields cannot overwrite each other with defaults.

    **The SEO checks are applied before the status**, so ticking the last box and completing in one
    request works. Completion is REFUSED while any check is outstanding, and a ticked `redirects_mapped`
    with a zero `redirect_count` counts as outstanding — a tick-box alone cannot tell "mapped 4,000
    URLs" from "ticked it". The `422` names which checks are missing.

    Requires `extras.fulfil`.

    Args:
        transfer_id (UUID):
        body (StaffPlatformTransferUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffPlatformTransfer
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            client=client,
            body=body,
        )
    ).parsed
