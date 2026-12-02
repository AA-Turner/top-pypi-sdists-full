from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    emailaddress: str | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["emailaddress"] = emailaddress

    params["domain"] = domain

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/mail/config-v1.1.xml",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Response[Error | str]:
    """Thunderbird auto-setup (discovery).

     The Mozilla `clientConfig` document for a domain, so Thunderbird configures itself from the address
    alone. Unauthenticated by protocol. It is about the **provider**, not the mailbox, and contains no
    address at all — which is what makes it safe to serve to an anonymous caller. `?domain=` is accepted
    as well as `?emailaddress=`, because Thunderbird's MX-derived lookup arrives with no address and
    that is the route needing no record in the customer's own zone.

    Args:
        emailaddress (str | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        emailaddress=emailaddress,
        domain=domain,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Error | str | None:
    """Thunderbird auto-setup (discovery).

     The Mozilla `clientConfig` document for a domain, so Thunderbird configures itself from the address
    alone. Unauthenticated by protocol. It is about the **provider**, not the mailbox, and contains no
    address at all — which is what makes it safe to serve to an anonymous caller. `?domain=` is accepted
    as well as `?emailaddress=`, because Thunderbird's MX-derived lookup arrives with no address and
    that is the route needing no record in the customer's own zone.

    Args:
        emailaddress (str | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        emailaddress=emailaddress,
        domain=domain,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Response[Error | str]:
    """Thunderbird auto-setup (discovery).

     The Mozilla `clientConfig` document for a domain, so Thunderbird configures itself from the address
    alone. Unauthenticated by protocol. It is about the **provider**, not the mailbox, and contains no
    address at all — which is what makes it safe to serve to an anonymous caller. `?domain=` is accepted
    as well as `?emailaddress=`, because Thunderbird's MX-derived lookup arrives with no address and
    that is the route needing no record in the customer's own zone.

    Args:
        emailaddress (str | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        emailaddress=emailaddress,
        domain=domain,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
    domain: str | Unset = UNSET,
) -> Error | str | None:
    """Thunderbird auto-setup (discovery).

     The Mozilla `clientConfig` document for a domain, so Thunderbird configures itself from the address
    alone. Unauthenticated by protocol. It is about the **provider**, not the mailbox, and contains no
    address at all — which is what makes it safe to serve to an anonymous caller. `?domain=` is accepted
    as well as `?emailaddress=`, because Thunderbird's MX-derived lookup arrives with no address and
    that is the route needing no record in the customer's own zone.

    Args:
        emailaddress (str | Unset):
        domain (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            client=client,
            emailaddress=emailaddress,
            domain=domain,
        )
    ).parsed
