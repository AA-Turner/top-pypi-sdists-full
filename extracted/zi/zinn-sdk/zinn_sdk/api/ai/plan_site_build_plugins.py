from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_maker_plugin_plan_envelope import SiteMakerPluginPlanEnvelope
from ...types import Response


def _get_kwargs(
    site_build_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/plugin-plan".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMakerPluginPlanEnvelope | None:
    if response.status_code == 200:
        response_200 = SiteMakerPluginPlanEnvelope.from_dict(response.json())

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
) -> Response[Error | SiteMakerPluginPlanEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMakerPluginPlanEnvelope]:
    """Which plugins this generated site needs, and a custom one if it needs that.

     Chooses plugins for the generated site from a curated set, and writes one small WordPress plugin
    when the site needs behaviour no listed plugin provides.

    Generated PHP is **scanned before it is packaged**, not before it is installed: dynamic execution,
    shell access, remote includes, direct filesystem writes, unescaped request data and hand-built SQL
    are refused outright, and a plugin that fails never becomes an archive at all. When that happens the
    reason appears in `notes` — a scan that silently dropped its subject would be indistinguishable from
    a scan that found nothing.

    Slugs the model proposes that are not in the curated set are dropped and **counted** in `rejected`
    rather than passed through.

    The generated plugin's source is deliberately not returned. It is real PHP that has passed the scan;
    handing it to a client invites an edited copy to be posted back on a path that believes it was
    scanned. Ask for it at publish time with `include_generated_plugin`, and it is regenerated and re-
    scanned there.

    Spends AI credit and is metered under the `site_builder` surface, on the one AI meter. Requires
    `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPluginPlanEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMakerPluginPlanEnvelope | None:
    """Which plugins this generated site needs, and a custom one if it needs that.

     Chooses plugins for the generated site from a curated set, and writes one small WordPress plugin
    when the site needs behaviour no listed plugin provides.

    Generated PHP is **scanned before it is packaged**, not before it is installed: dynamic execution,
    shell access, remote includes, direct filesystem writes, unescaped request data and hand-built SQL
    are refused outright, and a plugin that fails never becomes an archive at all. When that happens the
    reason appears in `notes` — a scan that silently dropped its subject would be indistinguishable from
    a scan that found nothing.

    Slugs the model proposes that are not in the curated set are dropped and **counted** in `rejected`
    rather than passed through.

    The generated plugin's source is deliberately not returned. It is real PHP that has passed the scan;
    handing it to a client invites an edited copy to be posted back on a path that believes it was
    scanned. Ask for it at publish time with `include_generated_plugin`, and it is regenerated and re-
    scanned there.

    Spends AI credit and is metered under the `site_builder` surface, on the one AI meter. Requires
    `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPluginPlanEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMakerPluginPlanEnvelope]:
    """Which plugins this generated site needs, and a custom one if it needs that.

     Chooses plugins for the generated site from a curated set, and writes one small WordPress plugin
    when the site needs behaviour no listed plugin provides.

    Generated PHP is **scanned before it is packaged**, not before it is installed: dynamic execution,
    shell access, remote includes, direct filesystem writes, unescaped request data and hand-built SQL
    are refused outright, and a plugin that fails never becomes an archive at all. When that happens the
    reason appears in `notes` — a scan that silently dropped its subject would be indistinguishable from
    a scan that found nothing.

    Slugs the model proposes that are not in the curated set are dropped and **counted** in `rejected`
    rather than passed through.

    The generated plugin's source is deliberately not returned. It is real PHP that has passed the scan;
    handing it to a client invites an edited copy to be posted back on a path that believes it was
    scanned. Ask for it at publish time with `include_generated_plugin`, and it is regenerated and re-
    scanned there.

    Spends AI credit and is metered under the `site_builder` surface, on the one AI meter. Requires
    `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMakerPluginPlanEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMakerPluginPlanEnvelope | None:
    """Which plugins this generated site needs, and a custom one if it needs that.

     Chooses plugins for the generated site from a curated set, and writes one small WordPress plugin
    when the site needs behaviour no listed plugin provides.

    Generated PHP is **scanned before it is packaged**, not before it is installed: dynamic execution,
    shell access, remote includes, direct filesystem writes, unescaped request data and hand-built SQL
    are refused outright, and a plugin that fails never becomes an archive at all. When that happens the
    reason appears in `notes` — a scan that silently dropped its subject would be indistinguishable from
    a scan that found nothing.

    Slugs the model proposes that are not in the curated set are dropped and **counted** in `rejected`
    rather than passed through.

    The generated plugin's source is deliberately not returned. It is real PHP that has passed the scan;
    handing it to a client invites an edited copy to be posted back on a path that believes it was
    scanned. Ask for it at publish time with `include_generated_plugin`, and it is regenerated and re-
    scanned there.

    Spends AI credit and is metered under the `site_builder` surface, on the one AI meter. Requires
    `sites.create`.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMakerPluginPlanEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
        )
    ).parsed
