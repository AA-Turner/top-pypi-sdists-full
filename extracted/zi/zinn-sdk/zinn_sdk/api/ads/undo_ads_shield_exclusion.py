from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_shield_exclusion import AdsShieldExclusion
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    exclusion_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/shield/exclusions/{exclusion_id}/undo".format(
            exclusion_id=quote(str(exclusion_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsShieldExclusion | Error | None:
    if response.status_code == 202:
        response_202 = AdsShieldExclusion.from_dict(response.json())

        return response_202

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
) -> Response[AdsShieldExclusion | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    exclusion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsShieldExclusion | Error]:
    """Undo one click-shield exclusion (one click).

     Gated on `ads.manage` (IPROTATE, za-59). The person's click approves the removal of that one
    exclusion at Google (sent by the apply workflow, through the metered driver) and the exclusion is
    never proposed again for its campaign. Refused (422) when it is not at Google (`notApplied`), Google
    has not confirmed it yet (`notYetAtGoogle`), a removal is already on its way (`alreadyRemoving`) or
    it was applied more than 30 days ago (`refusal.adsconnect.undoExpired`, the same undo window as
    every Zinn® Ads change). The daily e-mail's Undo link for one exclusion runs this same path through
    `actOnAdsEmailLink`. A Microsoft website exclusion is removed from the campaign's list the same way;
    a Meta `listed` one only leaves the Zinn-held block list (nothing is sent to Meta) and is never
    listed again.

    Args:
        exclusion_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShieldExclusion | Error]
    """

    kwargs = _get_kwargs(
        exclusion_id=exclusion_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    exclusion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsShieldExclusion | Error | None:
    """Undo one click-shield exclusion (one click).

     Gated on `ads.manage` (IPROTATE, za-59). The person's click approves the removal of that one
    exclusion at Google (sent by the apply workflow, through the metered driver) and the exclusion is
    never proposed again for its campaign. Refused (422) when it is not at Google (`notApplied`), Google
    has not confirmed it yet (`notYetAtGoogle`), a removal is already on its way (`alreadyRemoving`) or
    it was applied more than 30 days ago (`refusal.adsconnect.undoExpired`, the same undo window as
    every Zinn® Ads change). The daily e-mail's Undo link for one exclusion runs this same path through
    `actOnAdsEmailLink`. A Microsoft website exclusion is removed from the campaign's list the same way;
    a Meta `listed` one only leaves the Zinn-held block list (nothing is sent to Meta) and is never
    listed again.

    Args:
        exclusion_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShieldExclusion | Error
    """

    return sync_detailed(
        exclusion_id=exclusion_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    exclusion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsShieldExclusion | Error]:
    """Undo one click-shield exclusion (one click).

     Gated on `ads.manage` (IPROTATE, za-59). The person's click approves the removal of that one
    exclusion at Google (sent by the apply workflow, through the metered driver) and the exclusion is
    never proposed again for its campaign. Refused (422) when it is not at Google (`notApplied`), Google
    has not confirmed it yet (`notYetAtGoogle`), a removal is already on its way (`alreadyRemoving`) or
    it was applied more than 30 days ago (`refusal.adsconnect.undoExpired`, the same undo window as
    every Zinn® Ads change). The daily e-mail's Undo link for one exclusion runs this same path through
    `actOnAdsEmailLink`. A Microsoft website exclusion is removed from the campaign's list the same way;
    a Meta `listed` one only leaves the Zinn-held block list (nothing is sent to Meta) and is never
    listed again.

    Args:
        exclusion_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsShieldExclusion | Error]
    """

    kwargs = _get_kwargs(
        exclusion_id=exclusion_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    exclusion_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsShieldExclusion | Error | None:
    """Undo one click-shield exclusion (one click).

     Gated on `ads.manage` (IPROTATE, za-59). The person's click approves the removal of that one
    exclusion at Google (sent by the apply workflow, through the metered driver) and the exclusion is
    never proposed again for its campaign. Refused (422) when it is not at Google (`notApplied`), Google
    has not confirmed it yet (`notYetAtGoogle`), a removal is already on its way (`alreadyRemoving`) or
    it was applied more than 30 days ago (`refusal.adsconnect.undoExpired`, the same undo window as
    every Zinn® Ads change). The daily e-mail's Undo link for one exclusion runs this same path through
    `actOnAdsEmailLink`. A Microsoft website exclusion is removed from the campaign's list the same way;
    a Meta `listed` one only leaves the Zinn-held block list (nothing is sent to Meta) and is never
    listed again.

    Args:
        exclusion_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsShieldExclusion | Error
    """

    return (
        await asyncio_detailed(
            exclusion_id=exclusion_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
