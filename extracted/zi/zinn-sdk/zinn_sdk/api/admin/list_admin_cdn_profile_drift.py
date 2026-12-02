from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_profile_drift_page import AdminCdnProfileDriftPage
from ...models.error import Error
from ...models.list_admin_cdn_profile_drift_state import ListAdminCdnProfileDriftState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminCdnProfileDriftState | Unset = ListAdminCdnProfileDriftState.DRIFTED,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/cdn/profile-drift",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnProfileDriftPage | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnProfileDriftPage.from_dict(response.json())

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
) -> Response[AdminCdnProfileDriftPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminCdnProfileDriftState | Unset = ListAdminCdnProfileDriftState.DRIFTED,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminCdnProfileDriftPage | Error]:
    """What the automatic CDN settings check found, per site (staff).

     P6e-027 (docs/19 §5.6e). Every site with a CDN has its settings read at the provider about every six
    hours, read only; drift on a site that is not opted in to automatic re-apply is recorded and left as
    found. `state=drifted` (default) lists those sites with the keys that differ; `unknown` the sites
    whose provider could not be read; `zone_elsewhere` the sites whose CDN account answered that it
    holds no zone for them (the site points at another account, or its zone is gone: DAY-0881);
    `unchecked` the sites never checked or not checked for two days (the `ZinnCdnProfileNotChecked`
    population). `counts` gives all four whatever the filter; an unknown `state` reads as `drifted`.
    Paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnProfileDriftState | Unset):  Default:
            ListAdminCdnProfileDriftState.DRIFTED.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnProfileDriftPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminCdnProfileDriftState | Unset = ListAdminCdnProfileDriftState.DRIFTED,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminCdnProfileDriftPage | Error | None:
    """What the automatic CDN settings check found, per site (staff).

     P6e-027 (docs/19 §5.6e). Every site with a CDN has its settings read at the provider about every six
    hours, read only; drift on a site that is not opted in to automatic re-apply is recorded and left as
    found. `state=drifted` (default) lists those sites with the keys that differ; `unknown` the sites
    whose provider could not be read; `zone_elsewhere` the sites whose CDN account answered that it
    holds no zone for them (the site points at another account, or its zone is gone: DAY-0881);
    `unchecked` the sites never checked or not checked for two days (the `ZinnCdnProfileNotChecked`
    population). `counts` gives all four whatever the filter; an unknown `state` reads as `drifted`.
    Paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnProfileDriftState | Unset):  Default:
            ListAdminCdnProfileDriftState.DRIFTED.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnProfileDriftPage | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminCdnProfileDriftState | Unset = ListAdminCdnProfileDriftState.DRIFTED,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminCdnProfileDriftPage | Error]:
    """What the automatic CDN settings check found, per site (staff).

     P6e-027 (docs/19 §5.6e). Every site with a CDN has its settings read at the provider about every six
    hours, read only; drift on a site that is not opted in to automatic re-apply is recorded and left as
    found. `state=drifted` (default) lists those sites with the keys that differ; `unknown` the sites
    whose provider could not be read; `zone_elsewhere` the sites whose CDN account answered that it
    holds no zone for them (the site points at another account, or its zone is gone: DAY-0881);
    `unchecked` the sites never checked or not checked for two days (the `ZinnCdnProfileNotChecked`
    population). `counts` gives all four whatever the filter; an unknown `state` reads as `drifted`.
    Paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnProfileDriftState | Unset):  Default:
            ListAdminCdnProfileDriftState.DRIFTED.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnProfileDriftPage | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminCdnProfileDriftState | Unset = ListAdminCdnProfileDriftState.DRIFTED,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminCdnProfileDriftPage | Error | None:
    """What the automatic CDN settings check found, per site (staff).

     P6e-027 (docs/19 §5.6e). Every site with a CDN has its settings read at the provider about every six
    hours, read only; drift on a site that is not opted in to automatic re-apply is recorded and left as
    found. `state=drifted` (default) lists those sites with the keys that differ; `unknown` the sites
    whose provider could not be read; `zone_elsewhere` the sites whose CDN account answered that it
    holds no zone for them (the site points at another account, or its zone is gone: DAY-0881);
    `unchecked` the sites never checked or not checked for two days (the `ZinnCdnProfileNotChecked`
    population). `counts` gives all four whatever the filter; an unknown `state` reads as `drifted`.
    Paged by `limit` (≤ 200) and `offset`. Requires staff + `sites.view`.

    Args:
        state (ListAdminCdnProfileDriftState | Unset):  Default:
            ListAdminCdnProfileDriftState.DRIFTED.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnProfileDriftPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
