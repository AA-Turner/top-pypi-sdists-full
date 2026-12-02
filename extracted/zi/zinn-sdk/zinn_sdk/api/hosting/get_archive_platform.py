from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.archive_platform import ArchivePlatform
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    *,
    domain: str,
    day: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["domain"] = domain

    params["day"] = day

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-imports/platform",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ArchivePlatform | Error | None:
    if response.status_code == 200:
        response_200 = ArchivePlatform.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ArchivePlatform.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ArchivePlatform | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
    day: str,
) -> Response[ArchivePlatform | Error]:
    """What the archived site was built on, and what a restore can recover.

     ⚖️ **Owner ruling 2026-09-08.** A web-archive capture holds rendered HTML and nothing else — no
    database, no PHP, no administrator — so a Joomla, Drupal or Magento site cannot be restored *as*
    that application. This endpoint says what the archive was, so the restore form can state plainly,
    **before the customer commits**, what they get back (`gains`) and what is gone (`losses`). Every
    value is a machine code the client localises; the engine composes no sentences (they could only ever
    be English). ⛔ A cached read, like `/v1/site-imports/snapshots`, and for a related but different
    reason: one home-page fetch measured 1.13 s live on 2026-09-08, which is affordable once and not
    affordable per viewer of a shared aged-domain list. A miss starts a durable probe and answers `202`
    with `state: "pending"`; poll it. `state` has the same four values as the snapshot index and they
    are not interchangeable. Requires `sites.view`.

    Args:
        domain (str):
        day (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchivePlatform | Error]
    """

    kwargs = _get_kwargs(
        domain=domain,
        day=day,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
    day: str,
) -> ArchivePlatform | Error | None:
    """What the archived site was built on, and what a restore can recover.

     ⚖️ **Owner ruling 2026-09-08.** A web-archive capture holds rendered HTML and nothing else — no
    database, no PHP, no administrator — so a Joomla, Drupal or Magento site cannot be restored *as*
    that application. This endpoint says what the archive was, so the restore form can state plainly,
    **before the customer commits**, what they get back (`gains`) and what is gone (`losses`). Every
    value is a machine code the client localises; the engine composes no sentences (they could only ever
    be English). ⛔ A cached read, like `/v1/site-imports/snapshots`, and for a related but different
    reason: one home-page fetch measured 1.13 s live on 2026-09-08, which is affordable once and not
    affordable per viewer of a shared aged-domain list. A miss starts a durable probe and answers `202`
    with `state: "pending"`; poll it. `state` has the same four values as the snapshot index and they
    are not interchangeable. Requires `sites.view`.

    Args:
        domain (str):
        day (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchivePlatform | Error
    """

    return sync_detailed(
        client=client,
        domain=domain,
        day=day,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
    day: str,
) -> Response[ArchivePlatform | Error]:
    """What the archived site was built on, and what a restore can recover.

     ⚖️ **Owner ruling 2026-09-08.** A web-archive capture holds rendered HTML and nothing else — no
    database, no PHP, no administrator — so a Joomla, Drupal or Magento site cannot be restored *as*
    that application. This endpoint says what the archive was, so the restore form can state plainly,
    **before the customer commits**, what they get back (`gains`) and what is gone (`losses`). Every
    value is a machine code the client localises; the engine composes no sentences (they could only ever
    be English). ⛔ A cached read, like `/v1/site-imports/snapshots`, and for a related but different
    reason: one home-page fetch measured 1.13 s live on 2026-09-08, which is affordable once and not
    affordable per viewer of a shared aged-domain list. A miss starts a durable probe and answers `202`
    with `state: "pending"`; poll it. `state` has the same four values as the snapshot index and they
    are not interchangeable. Requires `sites.view`.

    Args:
        domain (str):
        day (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchivePlatform | Error]
    """

    kwargs = _get_kwargs(
        domain=domain,
        day=day,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain: str,
    day: str,
) -> ArchivePlatform | Error | None:
    """What the archived site was built on, and what a restore can recover.

     ⚖️ **Owner ruling 2026-09-08.** A web-archive capture holds rendered HTML and nothing else — no
    database, no PHP, no administrator — so a Joomla, Drupal or Magento site cannot be restored *as*
    that application. This endpoint says what the archive was, so the restore form can state plainly,
    **before the customer commits**, what they get back (`gains`) and what is gone (`losses`). Every
    value is a machine code the client localises; the engine composes no sentences (they could only ever
    be English). ⛔ A cached read, like `/v1/site-imports/snapshots`, and for a related but different
    reason: one home-page fetch measured 1.13 s live on 2026-09-08, which is affordable once and not
    affordable per viewer of a shared aged-domain list. A miss starts a durable probe and answers `202`
    with `state: "pending"`; poll it. `state` has the same four values as the snapshot index and they
    are not interchangeable. Requires `sites.view`.

    Args:
        domain (str):
        day (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchivePlatform | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            domain=domain,
            day=day,
        )
    ).parsed
