from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_mail_brand import ResellerMailBrand
from ...models.reseller_mail_brand_input import ResellerMailBrandInput
from ...types import Response


def _get_kwargs(
    *,
    body: ResellerMailBrandInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/mail/reseller-brand",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerMailBrand | None:
    if response.status_code == 200:
        response_200 = ResellerMailBrand.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerMailBrand]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerMailBrandInput,
) -> Response[Error | ResellerMailBrand]:
    """Set the mail hostnames this reseller's mail carries.

     Requires `mail.manage`. Every field is a public hostname — there is no credential here, because the
    relay authenticates the mailbox rather than the brand.

    ⭐ **This is what makes hosted mail sellable by a white-label reseller.** With their own `mx1.` /
    `imap.` / `smtp.` / `webmail.` names in front of the relay, nothing published on a client's zone and
    nothing handed to a client's mail app carries the platform's name — so the product can be offered
    without the leak that previously required withholding it.

    ⛔ **A partially-filled brand is saved and does not enable anything.** `configured` is all-or-
    nothing: a brand with an MX and no webmail host would publish the reseller's MX and then send their
    client to somebody else's webmail, which is the leak arriving through the mechanism built to close
    it.

    Args:
        body (ResellerMailBrandInput): A reseller's own mail hostnames. Every field is public DNS
            — there is no credential here, because the relay authenticates the mailbox rather than the
            brand.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerMailBrand]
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
    body: ResellerMailBrandInput,
) -> Error | ResellerMailBrand | None:
    """Set the mail hostnames this reseller's mail carries.

     Requires `mail.manage`. Every field is a public hostname — there is no credential here, because the
    relay authenticates the mailbox rather than the brand.

    ⭐ **This is what makes hosted mail sellable by a white-label reseller.** With their own `mx1.` /
    `imap.` / `smtp.` / `webmail.` names in front of the relay, nothing published on a client's zone and
    nothing handed to a client's mail app carries the platform's name — so the product can be offered
    without the leak that previously required withholding it.

    ⛔ **A partially-filled brand is saved and does not enable anything.** `configured` is all-or-
    nothing: a brand with an MX and no webmail host would publish the reseller's MX and then send their
    client to somebody else's webmail, which is the leak arriving through the mechanism built to close
    it.

    Args:
        body (ResellerMailBrandInput): A reseller's own mail hostnames. Every field is public DNS
            — there is no credential here, because the relay authenticates the mailbox rather than the
            brand.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerMailBrand
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerMailBrandInput,
) -> Response[Error | ResellerMailBrand]:
    """Set the mail hostnames this reseller's mail carries.

     Requires `mail.manage`. Every field is a public hostname — there is no credential here, because the
    relay authenticates the mailbox rather than the brand.

    ⭐ **This is what makes hosted mail sellable by a white-label reseller.** With their own `mx1.` /
    `imap.` / `smtp.` / `webmail.` names in front of the relay, nothing published on a client's zone and
    nothing handed to a client's mail app carries the platform's name — so the product can be offered
    without the leak that previously required withholding it.

    ⛔ **A partially-filled brand is saved and does not enable anything.** `configured` is all-or-
    nothing: a brand with an MX and no webmail host would publish the reseller's MX and then send their
    client to somebody else's webmail, which is the leak arriving through the mechanism built to close
    it.

    Args:
        body (ResellerMailBrandInput): A reseller's own mail hostnames. Every field is public DNS
            — there is no credential here, because the relay authenticates the mailbox rather than the
            brand.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerMailBrand]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerMailBrandInput,
) -> Error | ResellerMailBrand | None:
    """Set the mail hostnames this reseller's mail carries.

     Requires `mail.manage`. Every field is a public hostname — there is no credential here, because the
    relay authenticates the mailbox rather than the brand.

    ⭐ **This is what makes hosted mail sellable by a white-label reseller.** With their own `mx1.` /
    `imap.` / `smtp.` / `webmail.` names in front of the relay, nothing published on a client's zone and
    nothing handed to a client's mail app carries the platform's name — so the product can be offered
    without the leak that previously required withholding it.

    ⛔ **A partially-filled brand is saved and does not enable anything.** `configured` is all-or-
    nothing: a brand with an MX and no webmail host would publish the reseller's MX and then send their
    client to somebody else's webmail, which is the leak arriving through the mechanism built to close
    it.

    Args:
        body (ResellerMailBrandInput): A reseller's own mail hostnames. Every field is public DNS
            — there is no credential here, because the relay authenticates the mailbox rather than the
            brand.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerMailBrand
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
