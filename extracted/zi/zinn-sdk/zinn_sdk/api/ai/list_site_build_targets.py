from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_maker_target_list import SiteMakerTargetList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["search"] = search

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/site-builds/targets",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMakerTargetList | None:
    if response.status_code == 200:
        response_200 = SiteMakerTargetList.from_dict(response.json())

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
) -> Response[Error | SiteMakerTargetList]:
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
    search: str | Unset = UNSET,
) -> Response[Error | SiteMakerTargetList]:
    """Where a draft can be published, and what is already on each destination.

     Lists every site the caller may deploy to, and — the part that did not exist before — **what is
    already there**. Publishing used to take a site id with no way to discover which ids were valid, and
    no way to learn that a destination had a live business on it.

    `occupancy` is the field to read, never `known_files`:

    * `empty` — nothing is deployed. Publishing here destroys nothing.
    * `ours` — we published the current contents ourselves, from an earlier draft.
    * `occupied` — something is there and we can read it, because the site has a connected repository.
    * `unknown` — something may be there and we **cannot** read it. This is deliberately not reported as
    `empty`: an empty destination is precisely the one where overwriting is safe, so the two must never
    collapse. A destination we cannot read offers `replace` only, and the customer is told to connect a
    repository if they want to add to it instead.

    `allowed_dispositions` is advisory — the screen uses it to decide which buttons to show, and the
    engine re-derives it when a publication is started. A client that offers a disposition this list
    omits is refused with `disposition_not_available`.

    `publishable` (s1014 L57): a **static** site on our own fleet needs no repository — the publication
    workflow places the draft in its document root itself, through the same host-pull seam the web
    archive restore uses. A static site that is still being set up is `publishable: false` with a
    `refusal` saying so, until it is active. A WordPress or PHP site on our fleet still needs a
    connected repository. Starting a publication on a destination this list marks unpublishable is
    refused up front with `not_publishable` (no row, no backup).

    Requires `hosting.deploy.manage`, even though this only reads: the list is "places you may publish
    to", and offering a destination the caller cannot use both answers the wrong question and discloses
    sites they may only view.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerTargetList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        search=search,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> Error | SiteMakerTargetList | None:
    """Where a draft can be published, and what is already on each destination.

     Lists every site the caller may deploy to, and — the part that did not exist before — **what is
    already there**. Publishing used to take a site id with no way to discover which ids were valid, and
    no way to learn that a destination had a live business on it.

    `occupancy` is the field to read, never `known_files`:

    * `empty` — nothing is deployed. Publishing here destroys nothing.
    * `ours` — we published the current contents ourselves, from an earlier draft.
    * `occupied` — something is there and we can read it, because the site has a connected repository.
    * `unknown` — something may be there and we **cannot** read it. This is deliberately not reported as
    `empty`: an empty destination is precisely the one where overwriting is safe, so the two must never
    collapse. A destination we cannot read offers `replace` only, and the customer is told to connect a
    repository if they want to add to it instead.

    `allowed_dispositions` is advisory — the screen uses it to decide which buttons to show, and the
    engine re-derives it when a publication is started. A client that offers a disposition this list
    omits is refused with `disposition_not_available`.

    `publishable` (s1014 L57): a **static** site on our own fleet needs no repository — the publication
    workflow places the draft in its document root itself, through the same host-pull seam the web
    archive restore uses. A static site that is still being set up is `publishable: false` with a
    `refusal` saying so, until it is active. A WordPress or PHP site on our fleet still needs a
    connected repository. Starting a publication on a destination this list marks unpublishable is
    refused up front with `not_publishable` (no row, no backup).

    Requires `hosting.deploy.manage`, even though this only reads: the list is "places you may publish
    to", and offering a destination the caller cannot use both answers the wrong question and discloses
    sites they may only view.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerTargetList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        search=search,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> Response[Error | SiteMakerTargetList]:
    """Where a draft can be published, and what is already on each destination.

     Lists every site the caller may deploy to, and — the part that did not exist before — **what is
    already there**. Publishing used to take a site id with no way to discover which ids were valid, and
    no way to learn that a destination had a live business on it.

    `occupancy` is the field to read, never `known_files`:

    * `empty` — nothing is deployed. Publishing here destroys nothing.
    * `ours` — we published the current contents ourselves, from an earlier draft.
    * `occupied` — something is there and we can read it, because the site has a connected repository.
    * `unknown` — something may be there and we **cannot** read it. This is deliberately not reported as
    `empty`: an empty destination is precisely the one where overwriting is safe, so the two must never
    collapse. A destination we cannot read offers `replace` only, and the customer is told to connect a
    repository if they want to add to it instead.

    `allowed_dispositions` is advisory — the screen uses it to decide which buttons to show, and the
    engine re-derives it when a publication is started. A client that offers a disposition this list
    omits is refused with `disposition_not_available`.

    `publishable` (s1014 L57): a **static** site on our own fleet needs no repository — the publication
    workflow places the draft in its document root itself, through the same host-pull seam the web
    archive restore uses. A static site that is still being set up is `publishable: false` with a
    `refusal` saying so, until it is active. A WordPress or PHP site on our fleet still needs a
    connected repository. Starting a publication on a destination this list marks unpublishable is
    refused up front with `not_publishable` (no row, no backup).

    Requires `hosting.deploy.manage`, even though this only reads: the list is "places you may publish
    to", and offering a destination the caller cannot use both answers the wrong question and discloses
    sites they may only view.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerTargetList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        search=search,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    search: str | Unset = UNSET,
) -> Error | SiteMakerTargetList | None:
    """Where a draft can be published, and what is already on each destination.

     Lists every site the caller may deploy to, and — the part that did not exist before — **what is
    already there**. Publishing used to take a site id with no way to discover which ids were valid, and
    no way to learn that a destination had a live business on it.

    `occupancy` is the field to read, never `known_files`:

    * `empty` — nothing is deployed. Publishing here destroys nothing.
    * `ours` — we published the current contents ourselves, from an earlier draft.
    * `occupied` — something is there and we can read it, because the site has a connected repository.
    * `unknown` — something may be there and we **cannot** read it. This is deliberately not reported as
    `empty`: an empty destination is precisely the one where overwriting is safe, so the two must never
    collapse. A destination we cannot read offers `replace` only, and the customer is told to connect a
    repository if they want to add to it instead.

    `allowed_dispositions` is advisory — the screen uses it to decide which buttons to show, and the
    engine re-derives it when a publication is started. A client that offers a disposition this list
    omits is refused with `disposition_not_available`.

    `publishable` (s1014 L57): a **static** site on our own fleet needs no repository — the publication
    workflow places the draft in its document root itself, through the same host-pull seam the web
    archive restore uses. A static site that is still being set up is `publishable: false` with a
    `refusal` saying so, until it is active. A WordPress or PHP site on our fleet still needs a
    connected repository. Starting a publication on a destination this list marks unpublishable is
    refused up front with `not_publishable` (no row, no backup).

    Requires `hosting.deploy.manage`, even though this only reads: the list is "places you may publish
    to", and offering a destination the caller cannot use both answers the wrong question and discloses
    sites they may only view.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        search (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerTargetList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            search=search,
        )
    ).parsed
