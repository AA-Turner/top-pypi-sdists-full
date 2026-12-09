from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    shortlist_id: str,
    site_uid: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/guest-post-shortlists/{shortlist_id}/sites/{site_uid}".format(
            shortlist_id=quote(str(shortlist_id), safe=""),
            site_uid=quote(str(site_uid), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    shortlist_id: str,
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Save a site to a shortlist (idempotent).

     ANS-132 slice 3. Only a site a signed-in buyer may see can be saved (404 otherwise).

    Args:
        shortlist_id (str):
        site_uid (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
        site_uid=site_uid,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    shortlist_id: str,
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Save a site to a shortlist (idempotent).

     ANS-132 slice 3. Only a site a signed-in buyer may see can be saved (404 otherwise).

    Args:
        shortlist_id (str):
        site_uid (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        shortlist_id=shortlist_id,
        site_uid=site_uid,
        client=client,
    ).parsed


async def asyncio_detailed(
    shortlist_id: str,
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Save a site to a shortlist (idempotent).

     ANS-132 slice 3. Only a site a signed-in buyer may see can be saved (404 otherwise).

    Args:
        shortlist_id (str):
        site_uid (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        shortlist_id=shortlist_id,
        site_uid=site_uid,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    shortlist_id: str,
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Save a site to a shortlist (idempotent).

     ANS-132 slice 3. Only a site a signed-in buyer may see can be saved (404 otherwise).

    Args:
        shortlist_id (str):
        site_uid (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            shortlist_id=shortlist_id,
            site_uid=site_uid,
            client=client,
        )
    ).parsed
