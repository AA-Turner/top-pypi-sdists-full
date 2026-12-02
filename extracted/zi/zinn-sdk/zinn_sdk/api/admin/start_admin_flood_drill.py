from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_flood_drill import AdminFloodDrill
from ...models.error import Error
from ...models.start_admin_flood_drill_body import StartAdminFloodDrillBody
from ...types import Response


def _get_kwargs(
    *,
    body: StartAdminFloodDrillBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/security/flood-drills",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminFloodDrill | Error | None:
    if response.status_code == 201:
        response_201 = AdminFloodDrill.from_dict(response.json())

        return response_201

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
) -> Response[AdminFloodDrill | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdminFloodDrillBody,
) -> Response[AdminFloodDrill | Error]:
    """Start a flood drill on one internal or test site (staff, audited).

     s1014 L04. Multiplies ONE site's measured request rate by `factor` (above 1, at most 50) for
    `minutes` (1-120), so the flood guard's whole path — protect, Under Attack read-back and re-assert,
    the customer lock, the e-mails, the lift — is proven at a few requests a second instead of loading a
    shared server. ⛔ Refused (`422` `refusal.security.floodDrillRefused`, audited
    `site.flood_drill_refused`) for any site outside one of our internal or test organisations. Ends by
    itself; listed in `listAdminFloodActions.drills` while it runs. Audited `site.flood_drill_started`
    with the staff actor. Requires staff + `hosting.cdn.manage`.

    Args:
        body (StartAdminFloodDrillBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFloodDrill | Error]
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
    body: StartAdminFloodDrillBody,
) -> AdminFloodDrill | Error | None:
    """Start a flood drill on one internal or test site (staff, audited).

     s1014 L04. Multiplies ONE site's measured request rate by `factor` (above 1, at most 50) for
    `minutes` (1-120), so the flood guard's whole path — protect, Under Attack read-back and re-assert,
    the customer lock, the e-mails, the lift — is proven at a few requests a second instead of loading a
    shared server. ⛔ Refused (`422` `refusal.security.floodDrillRefused`, audited
    `site.flood_drill_refused`) for any site outside one of our internal or test organisations. Ends by
    itself; listed in `listAdminFloodActions.drills` while it runs. Audited `site.flood_drill_started`
    with the staff actor. Requires staff + `hosting.cdn.manage`.

    Args:
        body (StartAdminFloodDrillBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFloodDrill | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdminFloodDrillBody,
) -> Response[AdminFloodDrill | Error]:
    """Start a flood drill on one internal or test site (staff, audited).

     s1014 L04. Multiplies ONE site's measured request rate by `factor` (above 1, at most 50) for
    `minutes` (1-120), so the flood guard's whole path — protect, Under Attack read-back and re-assert,
    the customer lock, the e-mails, the lift — is proven at a few requests a second instead of loading a
    shared server. ⛔ Refused (`422` `refusal.security.floodDrillRefused`, audited
    `site.flood_drill_refused`) for any site outside one of our internal or test organisations. Ends by
    itself; listed in `listAdminFloodActions.drills` while it runs. Audited `site.flood_drill_started`
    with the staff actor. Requires staff + `hosting.cdn.manage`.

    Args:
        body (StartAdminFloodDrillBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFloodDrill | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartAdminFloodDrillBody,
) -> AdminFloodDrill | Error | None:
    """Start a flood drill on one internal or test site (staff, audited).

     s1014 L04. Multiplies ONE site's measured request rate by `factor` (above 1, at most 50) for
    `minutes` (1-120), so the flood guard's whole path — protect, Under Attack read-back and re-assert,
    the customer lock, the e-mails, the lift — is proven at a few requests a second instead of loading a
    shared server. ⛔ Refused (`422` `refusal.security.floodDrillRefused`, audited
    `site.flood_drill_refused`) for any site outside one of our internal or test organisations. Ends by
    itself; listed in `listAdminFloodActions.drills` while it runs. Audited `site.flood_drill_started`
    with the staff actor. Requires staff + `hosting.cdn.manage`.

    Args:
        body (StartAdminFloodDrillBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFloodDrill | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
