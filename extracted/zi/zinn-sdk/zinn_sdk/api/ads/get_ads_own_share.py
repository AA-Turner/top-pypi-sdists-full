from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_own_share import AdsOwnShare
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "get",
        "url": "/v1/ads/own-share",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsOwnShare | Error | None:
    if response.status_code == 200:
        response_200 = AdsOwnShare.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsOwnShare | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsOwnShare | Error]:
    """What this company learned across its own ad accounts, and the sharing setting.

     Gated on `ads.view`. Read from our own rows (no network call). A company is a client organisation
    and its own descendant orgs; sibling clients under an agency or reseller are separate businesses,
    and an agency's own accounts share only among themselves, never with its clients. Learning is shared
    only inside the company, never with another customer. `learned` holds, per kind (negative,
    placement, ip, term, keyword, country, adcopy), the count and the strongest few, each with the
    account it was learned in, for the whole company of the org asked about (an org the caller may see).
    `shared_changes` counts the shared changes by status. The sharing runs daily on the `zinn-ads-own-
    share` Temporal schedule (docs/1006 §OWNSHARE).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOwnShare | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsOwnShare | Error | None:
    """What this company learned across its own ad accounts, and the sharing setting.

     Gated on `ads.view`. Read from our own rows (no network call). A company is a client organisation
    and its own descendant orgs; sibling clients under an agency or reseller are separate businesses,
    and an agency's own accounts share only among themselves, never with its clients. Learning is shared
    only inside the company, never with another customer. `learned` holds, per kind (negative,
    placement, ip, term, keyword, country, adcopy), the count and the strongest few, each with the
    account it was learned in, for the whole company of the org asked about (an org the caller may see).
    `shared_changes` counts the shared changes by status. The sharing runs daily on the `zinn-ads-own-
    share` Temporal schedule (docs/1006 §OWNSHARE).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOwnShare | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AdsOwnShare | Error]:
    """What this company learned across its own ad accounts, and the sharing setting.

     Gated on `ads.view`. Read from our own rows (no network call). A company is a client organisation
    and its own descendant orgs; sibling clients under an agency or reseller are separate businesses,
    and an agency's own accounts share only among themselves, never with its clients. Learning is shared
    only inside the company, never with another customer. `learned` holds, per kind (negative,
    placement, ip, term, keyword, country, adcopy), the count and the strongest few, each with the
    account it was learned in, for the whole company of the org asked about (an org the caller may see).
    `shared_changes` counts the shared changes by status. The sharing runs daily on the `zinn-ads-own-
    share` Temporal schedule (docs/1006 §OWNSHARE).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOwnShare | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AdsOwnShare | Error | None:
    """What this company learned across its own ad accounts, and the sharing setting.

     Gated on `ads.view`. Read from our own rows (no network call). A company is a client organisation
    and its own descendant orgs; sibling clients under an agency or reseller are separate businesses,
    and an agency's own accounts share only among themselves, never with its clients. Learning is shared
    only inside the company, never with another customer. `learned` holds, per kind (negative,
    placement, ip, term, keyword, country, adcopy), the count and the strongest few, each with the
    account it was learned in, for the whole company of the org asked about (an org the caller may see).
    `shared_changes` counts the shared changes by status. The sharing runs daily on the `zinn-ads-own-
    share` Temporal schedule (docs/1006 §OWNSHARE).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOwnShare | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
