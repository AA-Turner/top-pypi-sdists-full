from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_extra_vendor_cost_body import SetExtraVendorCostBody
from ...models.set_extra_vendor_cost_response_200 import SetExtraVendorCostResponse200
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: SetExtraVendorCostBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/extras/vendor-costs/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetExtraVendorCostResponse200 | None:
    if response.status_code == 200:
        response_200 = SetExtraVendorCostResponse200.from_dict(response.json())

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
) -> Response[Error | SetExtraVendorCostResponse200]:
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
    body: SetExtraVendorCostBody,
) -> Response[Error | SetExtraVendorCostResponse200]:
    """Record, change or clear what one add-on costs us (staff).

     Requires staff + `billing.entitlement.manage`. Audit-logged with the actor, the old value, the new
    value and the reason.

    The amount and its currency move together, which is why this is a `PUT` and not a `PATCH`: a cost
    with no currency is a number rather than a price, and the model refuses the pair. Send
    `vendor_cost_minor: null` **on its own** to clear a cost and put the add-on back on the grace ladder
    — a recorded figure is a claim about a supplier contract frozen at the moment it was typed, and
    contracts get renegotiated.

    Refused for a one-off add-on: it has no renewal to decline, so a cost on it would decide nothing,
    and a field that accepts a value it never reads is how an operator comes to believe a row is
    protected.

    Args:
        code (str):
        body (SetExtraVendorCostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetExtraVendorCostResponse200]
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
    body: SetExtraVendorCostBody,
) -> Error | SetExtraVendorCostResponse200 | None:
    """Record, change or clear what one add-on costs us (staff).

     Requires staff + `billing.entitlement.manage`. Audit-logged with the actor, the old value, the new
    value and the reason.

    The amount and its currency move together, which is why this is a `PUT` and not a `PATCH`: a cost
    with no currency is a number rather than a price, and the model refuses the pair. Send
    `vendor_cost_minor: null` **on its own** to clear a cost and put the add-on back on the grace ladder
    — a recorded figure is a claim about a supplier contract frozen at the moment it was typed, and
    contracts get renegotiated.

    Refused for a one-off add-on: it has no renewal to decline, so a cost on it would decide nothing,
    and a field that accepts a value it never reads is how an operator comes to believe a row is
    protected.

    Args:
        code (str):
        body (SetExtraVendorCostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetExtraVendorCostResponse200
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
    body: SetExtraVendorCostBody,
) -> Response[Error | SetExtraVendorCostResponse200]:
    """Record, change or clear what one add-on costs us (staff).

     Requires staff + `billing.entitlement.manage`. Audit-logged with the actor, the old value, the new
    value and the reason.

    The amount and its currency move together, which is why this is a `PUT` and not a `PATCH`: a cost
    with no currency is a number rather than a price, and the model refuses the pair. Send
    `vendor_cost_minor: null` **on its own** to clear a cost and put the add-on back on the grace ladder
    — a recorded figure is a claim about a supplier contract frozen at the moment it was typed, and
    contracts get renegotiated.

    Refused for a one-off add-on: it has no renewal to decline, so a cost on it would decide nothing,
    and a field that accepts a value it never reads is how an operator comes to believe a row is
    protected.

    Args:
        code (str):
        body (SetExtraVendorCostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetExtraVendorCostResponse200]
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
    body: SetExtraVendorCostBody,
) -> Error | SetExtraVendorCostResponse200 | None:
    """Record, change or clear what one add-on costs us (staff).

     Requires staff + `billing.entitlement.manage`. Audit-logged with the actor, the old value, the new
    value and the reason.

    The amount and its currency move together, which is why this is a `PUT` and not a `PATCH`: a cost
    with no currency is a number rather than a price, and the model refuses the pair. Send
    `vendor_cost_minor: null` **on its own** to clear a cost and put the add-on back on the grace ladder
    — a recorded figure is a claim about a supplier contract frozen at the moment it was typed, and
    contracts get renegotiated.

    Refused for a one-off add-on: it has no renewal to decline, so a cost on it would decide nothing,
    and a field that accepts a value it never reads is how an operator comes to believe a row is
    protected.

    Args:
        code (str):
        body (SetExtraVendorCostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetExtraVendorCostResponse200
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
