from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cms_target_probe_result import CmsTargetProbeResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cms-target/test".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CmsTargetProbeResult | Error | None:
    if response.status_code == 200:
        response_200 = CmsTargetProbeResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CmsTargetProbeResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CmsTargetProbeResult | Error]:
    """Check the credential actually works, against the real CMS.

     Contacts the site's CMS with the stored credential and records what happened. Gated on `links.edit`.

    ⭐ **This is what promotes a target from "configured" to "ready".** A preset we shipped from a
    vendor's documentation is a claim; a probe against the customer's own instance is a measurement, and
    nothing in the picker reads green until this has answered.

    ⛔ A failure here is a 200 carrying `reachable: false` and a reason, not an error status. "We could
    not reach it" is the answer to the question that was asked.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CmsTargetProbeResult | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CmsTargetProbeResult | Error | None:
    """Check the credential actually works, against the real CMS.

     Contacts the site's CMS with the stored credential and records what happened. Gated on `links.edit`.

    ⭐ **This is what promotes a target from "configured" to "ready".** A preset we shipped from a
    vendor's documentation is a claim; a probe against the customer's own instance is a measurement, and
    nothing in the picker reads green until this has answered.

    ⛔ A failure here is a 200 carrying `reachable: false` and a reason, not an error status. "We could
    not reach it" is the answer to the question that was asked.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CmsTargetProbeResult | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CmsTargetProbeResult | Error]:
    """Check the credential actually works, against the real CMS.

     Contacts the site's CMS with the stored credential and records what happened. Gated on `links.edit`.

    ⭐ **This is what promotes a target from "configured" to "ready".** A preset we shipped from a
    vendor's documentation is a claim; a probe against the customer's own instance is a measurement, and
    nothing in the picker reads green until this has answered.

    ⛔ A failure here is a 200 carrying `reachable: false` and a reason, not an error status. "We could
    not reach it" is the answer to the question that was asked.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CmsTargetProbeResult | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CmsTargetProbeResult | Error | None:
    """Check the credential actually works, against the real CMS.

     Contacts the site's CMS with the stored credential and records what happened. Gated on `links.edit`.

    ⭐ **This is what promotes a target from "configured" to "ready".** A preset we shipped from a
    vendor's documentation is a claim; a probe against the customer's own instance is a measurement, and
    nothing in the picker reads green until this has answered.

    ⛔ A failure here is a 200 carrying `reachable: false` and a reason, not an error status. "We could
    not reach it" is the answer to the question that was asked.

    Args:
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CmsTargetProbeResult | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
