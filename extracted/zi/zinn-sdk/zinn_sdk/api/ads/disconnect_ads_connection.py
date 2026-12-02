from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.disconnect_ads_connection_response_200 import DisconnectAdsConnectionResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/disconnect".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DisconnectAdsConnectionResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DisconnectAdsConnectionResponse200.from_dict(response.json())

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
) -> Response[DisconnectAdsConnectionResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DisconnectAdsConnectionResponse200 | Error]:
    """Disconnect an ad account; its token and all its data are deleted.

     Gated on `ads.manage`; audit actions `ads.connection_disconnect` and (once a revoke is final)
    `ads.grant_revoke`. Our copy of the token is forgotten and every row of the account's data is
    deleted (`deleted` counts rows per table). za-97: when this was the LAST live connection, in any
    organisation, made with that person's sign-in, the grant is revoked at the network too (Google,
    Meta, X); a network revoke withdraws the person's WHOLE grant to our app, so it is never sent while
    another connection still uses it (Q475). `revoke` says what happened: `revoked`, `already_invalid`
    (nothing left there), `retrying` (the network did not answer; retried on Temporal, never blocking
    the disconnect) or `kept` with its `reason` — `shared` (another connection uses the sign-in, or the
    same person is choosing accounts on the picker right now: the revoke then waits and goes ahead only
    if that picker is abandoned with nothing picked), `unsupported` (Microsoft, Pinterest: no revoke we
    may call) or `unconfirmed` (we could not prove no other connection uses it); `remove_url` is the
    network's own page where the person can remove Zinn® Ads themselves.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DisconnectAdsConnectionResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DisconnectAdsConnectionResponse200 | Error | None:
    """Disconnect an ad account; its token and all its data are deleted.

     Gated on `ads.manage`; audit actions `ads.connection_disconnect` and (once a revoke is final)
    `ads.grant_revoke`. Our copy of the token is forgotten and every row of the account's data is
    deleted (`deleted` counts rows per table). za-97: when this was the LAST live connection, in any
    organisation, made with that person's sign-in, the grant is revoked at the network too (Google,
    Meta, X); a network revoke withdraws the person's WHOLE grant to our app, so it is never sent while
    another connection still uses it (Q475). `revoke` says what happened: `revoked`, `already_invalid`
    (nothing left there), `retrying` (the network did not answer; retried on Temporal, never blocking
    the disconnect) or `kept` with its `reason` — `shared` (another connection uses the sign-in, or the
    same person is choosing accounts on the picker right now: the revoke then waits and goes ahead only
    if that picker is abandoned with nothing picked), `unsupported` (Microsoft, Pinterest: no revoke we
    may call) or `unconfirmed` (we could not prove no other connection uses it); `remove_url` is the
    network's own page where the person can remove Zinn® Ads themselves.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DisconnectAdsConnectionResponse200 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DisconnectAdsConnectionResponse200 | Error]:
    """Disconnect an ad account; its token and all its data are deleted.

     Gated on `ads.manage`; audit actions `ads.connection_disconnect` and (once a revoke is final)
    `ads.grant_revoke`. Our copy of the token is forgotten and every row of the account's data is
    deleted (`deleted` counts rows per table). za-97: when this was the LAST live connection, in any
    organisation, made with that person's sign-in, the grant is revoked at the network too (Google,
    Meta, X); a network revoke withdraws the person's WHOLE grant to our app, so it is never sent while
    another connection still uses it (Q475). `revoke` says what happened: `revoked`, `already_invalid`
    (nothing left there), `retrying` (the network did not answer; retried on Temporal, never blocking
    the disconnect) or `kept` with its `reason` — `shared` (another connection uses the sign-in, or the
    same person is choosing accounts on the picker right now: the revoke then waits and goes ahead only
    if that picker is abandoned with nothing picked), `unsupported` (Microsoft, Pinterest: no revoke we
    may call) or `unconfirmed` (we could not prove no other connection uses it); `remove_url` is the
    network's own page where the person can remove Zinn® Ads themselves.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DisconnectAdsConnectionResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DisconnectAdsConnectionResponse200 | Error | None:
    """Disconnect an ad account; its token and all its data are deleted.

     Gated on `ads.manage`; audit actions `ads.connection_disconnect` and (once a revoke is final)
    `ads.grant_revoke`. Our copy of the token is forgotten and every row of the account's data is
    deleted (`deleted` counts rows per table). za-97: when this was the LAST live connection, in any
    organisation, made with that person's sign-in, the grant is revoked at the network too (Google,
    Meta, X); a network revoke withdraws the person's WHOLE grant to our app, so it is never sent while
    another connection still uses it (Q475). `revoke` says what happened: `revoked`, `already_invalid`
    (nothing left there), `retrying` (the network did not answer; retried on Temporal, never blocking
    the disconnect) or `kept` with its `reason` — `shared` (another connection uses the sign-in, or the
    same person is choosing accounts on the picker right now: the revoke then waits and goes ahead only
    if that picker is abandoned with nothing picked), `unsupported` (Microsoft, Pinterest: no revoke we
    may call) or `unconfirmed` (we could not prove no other connection uses it); `remove_url` is the
    network's own page where the person can remove Zinn® Ads themselves.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DisconnectAdsConnectionResponse200 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
