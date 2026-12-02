from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoice_checkout import AgencyInvoiceCheckout
from ...models.checkout_agency_invoice_portal_body import CheckoutAgencyInvoicePortalBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    body: CheckoutAgencyInvoicePortalBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency-invoicing/portal/{token}/checkout".format(
            token=quote(str(token), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoiceCheckout | Error | None:
    if response.status_code == 200:
        response_200 = AgencyInvoiceCheckout.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[AgencyInvoiceCheckout | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutAgencyInvoicePortalBody | Unset = UNSET,
) -> Response[AgencyInvoiceCheckout | Error]:
    """Start a payment on the AGENCY's own gateway. Unauthenticated.

     ⛔⛔ The money settles into the **agency's** merchant account and never touches Zinn®'s balance. An
    agency with no connected gateway gets a `409` — there is no fallback, because there is no
    relationship under which we could take money for a document our name is nowhere near. Returns a
    `client_token` for a browser SDK, a `redirect_url` for an approval or hosted-invoice rail, or a
    completed capture.

    Args:
        token (str):
        body (CheckoutAgencyInvoicePortalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceCheckout | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutAgencyInvoicePortalBody | Unset = UNSET,
) -> AgencyInvoiceCheckout | Error | None:
    """Start a payment on the AGENCY's own gateway. Unauthenticated.

     ⛔⛔ The money settles into the **agency's** merchant account and never touches Zinn®'s balance. An
    agency with no connected gateway gets a `409` — there is no fallback, because there is no
    relationship under which we could take money for a document our name is nowhere near. Returns a
    `client_token` for a browser SDK, a `redirect_url` for an approval or hosted-invoice rail, or a
    completed capture.

    Args:
        token (str):
        body (CheckoutAgencyInvoicePortalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceCheckout | Error
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutAgencyInvoicePortalBody | Unset = UNSET,
) -> Response[AgencyInvoiceCheckout | Error]:
    """Start a payment on the AGENCY's own gateway. Unauthenticated.

     ⛔⛔ The money settles into the **agency's** merchant account and never touches Zinn®'s balance. An
    agency with no connected gateway gets a `409` — there is no fallback, because there is no
    relationship under which we could take money for a document our name is nowhere near. Returns a
    `client_token` for a browser SDK, a `redirect_url` for an approval or hosted-invoice rail, or a
    completed capture.

    Args:
        token (str):
        body (CheckoutAgencyInvoicePortalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceCheckout | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CheckoutAgencyInvoicePortalBody | Unset = UNSET,
) -> AgencyInvoiceCheckout | Error | None:
    """Start a payment on the AGENCY's own gateway. Unauthenticated.

     ⛔⛔ The money settles into the **agency's** merchant account and never touches Zinn®'s balance. An
    agency with no connected gateway gets a `409` — there is no fallback, because there is no
    relationship under which we could take money for a document our name is nowhere near. Returns a
    `client_token` for a browser SDK, a `redirect_url` for an approval or hosted-invoice rail, or a
    completed capture.

    Args:
        token (str):
        body (CheckoutAgencyInvoicePortalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceCheckout | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
