from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_client_portal_change import AdsClientPortalChange
from ...models.decide_ads_change_on_client_portal_action import DecideAdsChangeOnClientPortalAction
from ...models.decide_ads_change_on_client_portal_body import DecideAdsChangeOnClientPortalBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
    change_id: UUID,
    action: DecideAdsChangeOnClientPortalAction,
    *,
    body: DecideAdsChangeOnClientPortalBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-approvals/{token}/changes/{change_id}/{action}".format(
            token=quote(str(token), safe=""),
            change_id=quote(str(change_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsClientPortalChange | Error | None:
    if response.status_code == 200:
        response_200 = AdsClientPortalChange.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = AdsClientPortalChange.from_dict(response.json())

        return response_202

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
) -> Response[AdsClientPortalChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    change_id: UUID,
    action: DecideAdsChangeOnClientPortalAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsChangeOnClientPortalBody,
) -> Response[AdsClientPortalChange | Error]:
    """The agency's client approves or rejects one pending change. Unauthenticated.

     Token-authorised like the page. `name` is required (1-80 characters, plain text, else `badName`);
    `reason` up to 500 (else `badReason`) and required to reject (`reasonRequired`). Runs the same
    decision as `decideAdsChange`: `approve` starts the send (202) and the kill switch, the spend
    ceilings and the account's good standing can still refuse it; `reject` answers 200. A change that is
    not pending on the link's org answers `404`. Audit action `ads.change_<action>` on the client org
    with `metadata.via = client_portal`, the link, the name and the reason.

    Args:
        token (str):
        change_id (UUID):
        action (DecideAdsChangeOnClientPortalAction):
        body (DecideAdsChangeOnClientPortalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientPortalChange | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        change_id=change_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    change_id: UUID,
    action: DecideAdsChangeOnClientPortalAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsChangeOnClientPortalBody,
) -> AdsClientPortalChange | Error | None:
    """The agency's client approves or rejects one pending change. Unauthenticated.

     Token-authorised like the page. `name` is required (1-80 characters, plain text, else `badName`);
    `reason` up to 500 (else `badReason`) and required to reject (`reasonRequired`). Runs the same
    decision as `decideAdsChange`: `approve` starts the send (202) and the kill switch, the spend
    ceilings and the account's good standing can still refuse it; `reject` answers 200. A change that is
    not pending on the link's org answers `404`. Audit action `ads.change_<action>` on the client org
    with `metadata.via = client_portal`, the link, the name and the reason.

    Args:
        token (str):
        change_id (UUID):
        action (DecideAdsChangeOnClientPortalAction):
        body (DecideAdsChangeOnClientPortalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientPortalChange | Error
    """

    return sync_detailed(
        token=token,
        change_id=change_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    change_id: UUID,
    action: DecideAdsChangeOnClientPortalAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsChangeOnClientPortalBody,
) -> Response[AdsClientPortalChange | Error]:
    """The agency's client approves or rejects one pending change. Unauthenticated.

     Token-authorised like the page. `name` is required (1-80 characters, plain text, else `badName`);
    `reason` up to 500 (else `badReason`) and required to reject (`reasonRequired`). Runs the same
    decision as `decideAdsChange`: `approve` starts the send (202) and the kill switch, the spend
    ceilings and the account's good standing can still refuse it; `reject` answers 200. A change that is
    not pending on the link's org answers `404`. Audit action `ads.change_<action>` on the client org
    with `metadata.via = client_portal`, the link, the name and the reason.

    Args:
        token (str):
        change_id (UUID):
        action (DecideAdsChangeOnClientPortalAction):
        body (DecideAdsChangeOnClientPortalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsClientPortalChange | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        change_id=change_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    change_id: UUID,
    action: DecideAdsChangeOnClientPortalAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideAdsChangeOnClientPortalBody,
) -> AdsClientPortalChange | Error | None:
    """The agency's client approves or rejects one pending change. Unauthenticated.

     Token-authorised like the page. `name` is required (1-80 characters, plain text, else `badName`);
    `reason` up to 500 (else `badReason`) and required to reject (`reasonRequired`). Runs the same
    decision as `decideAdsChange`: `approve` starts the send (202) and the kill switch, the spend
    ceilings and the account's good standing can still refuse it; `reject` answers 200. A change that is
    not pending on the link's org answers `404`. Audit action `ads.change_<action>` on the client org
    with `metadata.via = client_portal`, the link, the name and the reason.

    Args:
        token (str):
        change_id (UUID):
        action (DecideAdsChangeOnClientPortalAction):
        body (DecideAdsChangeOnClientPortalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsClientPortalChange | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            change_id=change_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
