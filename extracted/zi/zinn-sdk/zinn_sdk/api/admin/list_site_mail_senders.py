from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mail_sender_list import SiteMailSenderList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/site-senders",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMailSenderList | None:
    if response.status_code == 200:
        response_200 = SiteMailSenderList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMailSenderList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Response[Error | SiteMailSenderList]:
    """Every site's website-mail identity on the relay (staff).

     Each PHP site on our fleet sends its WordPress / PHP `mail()` through our relay as its own identity
    (G12, docs/947): the relay account, the mode (`own` = the site's domain is on our relay and `From:`
    is kept; `platform` = sent as the platform domain with `Reply-To:`), whether the box last PROVED the
    credential, and the relay's delivered/refused counts. Blocked and failing identities first; `q`
    matches a site domain or an identity address; at most 500 rows, `total` counts all matches. Requires
    staff + `platform.mail_relay.manage`.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderList]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Error | SiteMailSenderList | None:
    """Every site's website-mail identity on the relay (staff).

     Each PHP site on our fleet sends its WordPress / PHP `mail()` through our relay as its own identity
    (G12, docs/947): the relay account, the mode (`own` = the site's domain is on our relay and `From:`
    is kept; `platform` = sent as the platform domain with `Reply-To:`), whether the box last PROVED the
    credential, and the relay's delivered/refused counts. Blocked and failing identities first; `q`
    matches a site domain or an identity address; at most 500 rows, `total` counts all matches. Requires
    staff + `platform.mail_relay.manage`.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderList
    """

    return sync_detailed(
        client=client,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Response[Error | SiteMailSenderList]:
    """Every site's website-mail identity on the relay (staff).

     Each PHP site on our fleet sends its WordPress / PHP `mail()` through our relay as its own identity
    (G12, docs/947): the relay account, the mode (`own` = the site's domain is on our relay and `From:`
    is kept; `platform` = sent as the platform domain with `Reply-To:`), whether the box last PROVED the
    credential, and the relay's delivered/refused counts. Blocked and failing identities first; `q`
    matches a site domain or an identity address; at most 500 rows, `total` counts all matches. Requires
    staff + `platform.mail_relay.manage`.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSenderList]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
) -> Error | SiteMailSenderList | None:
    """Every site's website-mail identity on the relay (staff).

     Each PHP site on our fleet sends its WordPress / PHP `mail()` through our relay as its own identity
    (G12, docs/947): the relay account, the mode (`own` = the site's domain is on our relay and `From:`
    is kept; `platform` = sent as the platform domain with `Reply-To:`), whether the box last PROVED the
    credential, and the relay's delivered/refused counts. Blocked and failing identities first; `q`
    matches a site domain or an identity address; at most 500 rows, `total` counts all matches. Requires
    staff + `platform.mail_relay.manage`.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSenderList
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
        )
    ).parsed
