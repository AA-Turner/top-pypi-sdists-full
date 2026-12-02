from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.buy_panel_licence_request import BuyPanelLicenceRequest
from ...models.error import Error
from ...models.panel_licence import PanelLicence
from ...types import Response


def _get_kwargs(
    *,
    body: BuyPanelLicenceRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/panels/licences",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PanelLicence | None:
    if response.status_code == 201:
        response_201 = PanelLicence.from_dict(response.json())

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
) -> Response[Error | PanelLicence]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BuyPanelLicenceRequest,
) -> Response[Error | PanelLicence]:
    """Buy a control-panel licence.

     ⛔ **This spends money at the supplier**, monthly, until the licence is released.

    ⭐ **On the customer's OWN machine the licence is bought immediately**, because the address is known
    at order time. On one of ours it is recorded `pending` and bought the moment the machine has an IP —
    Openprovider Plesk licences are IP-bound, and one bought before an address exists is bound to
    nothing and cannot be released.

    ⛔ Answers `422` when the account is not in good standing, when the product is not on sale, when a
    licence for the customer's own server arrives without its IP, or when an extension is ordered for a
    machine holding no matching base edition. Answers `503` when the supplier could not be reached — in
    which case the licence is recorded and reconciled automatically rather than silently lost. Requires
    `billing.payment.manage`.

    Args:
        body (BuyPanelLicenceRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLicence]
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
    body: BuyPanelLicenceRequest,
) -> Error | PanelLicence | None:
    """Buy a control-panel licence.

     ⛔ **This spends money at the supplier**, monthly, until the licence is released.

    ⭐ **On the customer's OWN machine the licence is bought immediately**, because the address is known
    at order time. On one of ours it is recorded `pending` and bought the moment the machine has an IP —
    Openprovider Plesk licences are IP-bound, and one bought before an address exists is bound to
    nothing and cannot be released.

    ⛔ Answers `422` when the account is not in good standing, when the product is not on sale, when a
    licence for the customer's own server arrives without its IP, or when an extension is ordered for a
    machine holding no matching base edition. Answers `503` when the supplier could not be reached — in
    which case the licence is recorded and reconciled automatically rather than silently lost. Requires
    `billing.payment.manage`.

    Args:
        body (BuyPanelLicenceRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLicence
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BuyPanelLicenceRequest,
) -> Response[Error | PanelLicence]:
    """Buy a control-panel licence.

     ⛔ **This spends money at the supplier**, monthly, until the licence is released.

    ⭐ **On the customer's OWN machine the licence is bought immediately**, because the address is known
    at order time. On one of ours it is recorded `pending` and bought the moment the machine has an IP —
    Openprovider Plesk licences are IP-bound, and one bought before an address exists is bound to
    nothing and cannot be released.

    ⛔ Answers `422` when the account is not in good standing, when the product is not on sale, when a
    licence for the customer's own server arrives without its IP, or when an extension is ordered for a
    machine holding no matching base edition. Answers `503` when the supplier could not be reached — in
    which case the licence is recorded and reconciled automatically rather than silently lost. Requires
    `billing.payment.manage`.

    Args:
        body (BuyPanelLicenceRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PanelLicence]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BuyPanelLicenceRequest,
) -> Error | PanelLicence | None:
    """Buy a control-panel licence.

     ⛔ **This spends money at the supplier**, monthly, until the licence is released.

    ⭐ **On the customer's OWN machine the licence is bought immediately**, because the address is known
    at order time. On one of ours it is recorded `pending` and bought the moment the machine has an IP —
    Openprovider Plesk licences are IP-bound, and one bought before an address exists is bound to
    nothing and cannot be released.

    ⛔ Answers `422` when the account is not in good standing, when the product is not on sale, when a
    licence for the customer's own server arrives without its IP, or when an extension is ordered for a
    machine holding no matching base edition. Answers `503` when the supplier could not be reached — in
    which case the licence is recorded and reconciled automatically rather than silently lost. Requires
    `billing.payment.manage`.

    Args:
        body (BuyPanelLicenceRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PanelLicence
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
