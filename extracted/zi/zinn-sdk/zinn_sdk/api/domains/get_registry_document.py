from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/registry-documents/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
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
) -> Response[Error]:
    """One holder document, for the registry. Unauthenticated; the token is the key.

     The link our verification team hands the registrar after approving a case. The token is 256 random
    bits, stored only as a hash, valid for 7 days, and dead as soon as the case closes or staff re-issue
    links. Every fetch is audit-logged. Any invalid, expired or revoked token answers the same `404`.
    Served as a download (`Content-Disposition: attachment`, `nosniff`, a sandboxing CSP).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One holder document, for the registry. Unauthenticated; the token is the key.

     The link our verification team hands the registrar after approving a case. The token is 256 random
    bits, stored only as a hash, valid for 7 days, and dead as soon as the case closes or staff re-issue
    links. Every fetch is audit-logged. Any invalid, expired or revoked token answers the same `404`.
    Served as a download (`Content-Disposition: attachment`, `nosniff`, a sandboxing CSP).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """One holder document, for the registry. Unauthenticated; the token is the key.

     The link our verification team hands the registrar after approving a case. The token is 256 random
    bits, stored only as a hash, valid for 7 days, and dead as soon as the case closes or staff re-issue
    links. Every fetch is audit-logged. Any invalid, expired or revoked token answers the same `404`.
    Served as a download (`Content-Disposition: attachment`, `nosniff`, a sandboxing CSP).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """One holder document, for the registry. Unauthenticated; the token is the key.

     The link our verification team hands the registrar after approving a case. The token is 256 random
    bits, stored only as a hash, valid for 7 days, and dead as soon as the case closes or staff re-issue
    links. Every fetch is audit-logged. Any invalid, expired or revoked token answers the same `404`.
    Served as a download (`Content-Disposition: attachment`, `nosniff`, a sandboxing CSP).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
