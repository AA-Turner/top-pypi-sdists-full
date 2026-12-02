from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adoption_orgs import AdoptionOrgs
from ...models.error import Error
from ...models.list_admin_adoption_feature_orgs_state import ListAdminAdoptionFeatureOrgsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    key: str,
    *,
    window_days: int | Unset = 30,
    state: ListAdminAdoptionFeatureOrgsState | Unset = UNSET,
    line: str | Unset = UNSET,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["window_days"] = window_days

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["line"] = line

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/adoption/features/{key}/orgs".format(
            key=quote(str(key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdoptionOrgs | Error | None:
    if response.status_code == 200:
        response_200 = AdoptionOrgs.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdoptionOrgs | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
    state: ListAdminAdoptionFeatureOrgsState | Unset = UNSET,
    line: str | Unset = UNSET,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
) -> Response[AdoptionOrgs | Error]:
    """The organisations behind one feature's adoption number.

     The drill down. Requires staff + **`customer.view`**, deliberately a different key from the summary
    above: this response NAMES CUSTOMERS, and `analytics.view` exists precisely so somebody measuring
    product uptake need not be able to do that.

    Each row carries `active_days`, `lifetime` and `last_used_at` alongside `state`, so a reader who
    disagrees with a classification can see the evidence that produced it rather than having to trust
    the bucket.

    Args:
        key (str):
        window_days (int | Unset):  Default: 30.
        state (ListAdminAdoptionFeatureOrgsState | Unset):
        line (str | Unset):
        limit (int | Unset):  Default: 100.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptionOrgs | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        window_days=window_days,
        state=state,
        line=line,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
    state: ListAdminAdoptionFeatureOrgsState | Unset = UNSET,
    line: str | Unset = UNSET,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
) -> AdoptionOrgs | Error | None:
    """The organisations behind one feature's adoption number.

     The drill down. Requires staff + **`customer.view`**, deliberately a different key from the summary
    above: this response NAMES CUSTOMERS, and `analytics.view` exists precisely so somebody measuring
    product uptake need not be able to do that.

    Each row carries `active_days`, `lifetime` and `last_used_at` alongside `state`, so a reader who
    disagrees with a classification can see the evidence that produced it rather than having to trust
    the bucket.

    Args:
        key (str):
        window_days (int | Unset):  Default: 30.
        state (ListAdminAdoptionFeatureOrgsState | Unset):
        line (str | Unset):
        limit (int | Unset):  Default: 100.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptionOrgs | Error
    """

    return sync_detailed(
        key=key,
        client=client,
        window_days=window_days,
        state=state,
        line=line,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
    state: ListAdminAdoptionFeatureOrgsState | Unset = UNSET,
    line: str | Unset = UNSET,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
) -> Response[AdoptionOrgs | Error]:
    """The organisations behind one feature's adoption number.

     The drill down. Requires staff + **`customer.view`**, deliberately a different key from the summary
    above: this response NAMES CUSTOMERS, and `analytics.view` exists precisely so somebody measuring
    product uptake need not be able to do that.

    Each row carries `active_days`, `lifetime` and `last_used_at` alongside `state`, so a reader who
    disagrees with a classification can see the evidence that produced it rather than having to trust
    the bucket.

    Args:
        key (str):
        window_days (int | Unset):  Default: 30.
        state (ListAdminAdoptionFeatureOrgsState | Unset):
        line (str | Unset):
        limit (int | Unset):  Default: 100.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptionOrgs | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        window_days=window_days,
        state=state,
        line=line,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 30,
    state: ListAdminAdoptionFeatureOrgsState | Unset = UNSET,
    line: str | Unset = UNSET,
    limit: int | Unset = 100,
    offset: int | Unset = 0,
) -> AdoptionOrgs | Error | None:
    """The organisations behind one feature's adoption number.

     The drill down. Requires staff + **`customer.view`**, deliberately a different key from the summary
    above: this response NAMES CUSTOMERS, and `analytics.view` exists precisely so somebody measuring
    product uptake need not be able to do that.

    Each row carries `active_days`, `lifetime` and `last_used_at` alongside `state`, so a reader who
    disagrees with a classification can see the evidence that produced it rather than having to trust
    the bucket.

    Args:
        key (str):
        window_days (int | Unset):  Default: 30.
        state (ListAdminAdoptionFeatureOrgsState | Unset):
        line (str | Unset):
        limit (int | Unset):  Default: 100.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptionOrgs | Error
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            window_days=window_days,
            state=state,
            line=line,
            limit=limit,
            offset=offset,
        )
    ).parsed
