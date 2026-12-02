from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_addon_switch_body import SetAddonSwitchBody
from ...models.set_addon_switch_response_200 import SetAddonSwitchResponse200
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: SetAddonSwitchBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/addon-switches/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetAddonSwitchResponse200 | None:
    if response.status_code == 200:
        response_200 = SetAddonSwitchResponse200.from_dict(response.json())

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
) -> Response[Error | SetAddonSwitchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAddonSwitchBody,
) -> Response[Error | SetAddonSwitchResponse200]:
    """Launch an add-on, or set who may try it before launch (staff).

     Sets `enabled` and/or `pilot_org_ids` (at most 50 organisation ids). Turning a switch on sends
    nothing to anybody: it only makes the add-on visible in the catalogue, the panel and the purchase
    door. Every change is audited (`extras.addon_switch.set`) and stamped with who and when. A code that
    has no launch switch is `404`. Requires `billing.entitlement.manage`.

    Args:
        code (str):
        body (SetAddonSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAddonSwitchResponse200]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAddonSwitchBody,
) -> Error | SetAddonSwitchResponse200 | None:
    """Launch an add-on, or set who may try it before launch (staff).

     Sets `enabled` and/or `pilot_org_ids` (at most 50 organisation ids). Turning a switch on sends
    nothing to anybody: it only makes the add-on visible in the catalogue, the panel and the purchase
    door. Every change is audited (`extras.addon_switch.set`) and stamped with who and when. A code that
    has no launch switch is `404`. Requires `billing.entitlement.manage`.

    Args:
        code (str):
        body (SetAddonSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAddonSwitchResponse200
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAddonSwitchBody,
) -> Response[Error | SetAddonSwitchResponse200]:
    """Launch an add-on, or set who may try it before launch (staff).

     Sets `enabled` and/or `pilot_org_ids` (at most 50 organisation ids). Turning a switch on sends
    nothing to anybody: it only makes the add-on visible in the catalogue, the panel and the purchase
    door. Every change is audited (`extras.addon_switch.set`) and stamped with who and when. A code that
    has no launch switch is `404`. Requires `billing.entitlement.manage`.

    Args:
        code (str):
        body (SetAddonSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAddonSwitchResponse200]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: SetAddonSwitchBody,
) -> Error | SetAddonSwitchResponse200 | None:
    """Launch an add-on, or set who may try it before launch (staff).

     Sets `enabled` and/or `pilot_org_ids` (at most 50 organisation ids). Turning a switch on sends
    nothing to anybody: it only makes the add-on visible in the catalogue, the panel and the purchase
    door. Every change is audited (`extras.addon_switch.set`) and stamped with who and when. A code that
    has no launch switch is `404`. Requires `billing.entitlement.manage`.

    Args:
        code (str):
        body (SetAddonSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAddonSwitchResponse200
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
