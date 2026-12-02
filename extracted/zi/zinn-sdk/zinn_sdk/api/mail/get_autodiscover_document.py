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
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["emailaddress"] = emailaddress

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/autodiscover/autodiscover.xml",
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
) -> Response[Error | str]:
    """Outlook auto-setup (discovery).

     The POX Autodiscover response for an address, so Outlook configures itself from the e-mail address
    alone. Unauthenticated by protocol. Answers only for domains whose mailboxes are ours and active;
    everything else is `404`, including a domain we do not host and one whose mail is with Google or
    Microsoft — one answer for every reason, so this cannot be walked as a list of our customers'
    domains. Everything in the response is already published in that domain's own DNS.

    Args:
        emailaddress (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        emailaddress=emailaddress,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
) -> Error | str | None:
    """Outlook auto-setup (discovery).

     The POX Autodiscover response for an address, so Outlook configures itself from the e-mail address
    alone. Unauthenticated by protocol. Answers only for domains whose mailboxes are ours and active;
    everything else is `404`, including a domain we do not host and one whose mail is with Google or
    Microsoft — one answer for every reason, so this cannot be walked as a list of our customers'
    domains. Everything in the response is already published in that domain's own DNS.

    Args:
        emailaddress (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        client=client,
        emailaddress=emailaddress,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
) -> Response[Error | str]:
    """Outlook auto-setup (discovery).

     The POX Autodiscover response for an address, so Outlook configures itself from the e-mail address
    alone. Unauthenticated by protocol. Answers only for domains whose mailboxes are ours and active;
    everything else is `404`, including a domain we do not host and one whose mail is with Google or
    Microsoft — one answer for every reason, so this cannot be walked as a list of our customers'
    domains. Everything in the response is already published in that domain's own DNS.

    Args:
        emailaddress (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        emailaddress=emailaddress,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    emailaddress: str | Unset = UNSET,
) -> Error | str | None:
    """Outlook auto-setup (discovery).

     The POX Autodiscover response for an address, so Outlook configures itself from the e-mail address
    alone. Unauthenticated by protocol. Answers only for domains whose mailboxes are ours and active;
    everything else is `404`, including a domain we do not host and one whose mail is with Google or
    Microsoft — one answer for every reason, so this cannot be walked as a list of our customers'
    domains. Everything in the response is already published in that domain's own DNS.

    Args:
        emailaddress (str | Unset):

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
        )
    ).parsed
