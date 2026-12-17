from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_fix_applied_request import PartnerSiteFixAppliedRequest
from ...models.partner_site_fix_run import PartnerSiteFixRun
from ...types import Response


def _get_kwargs(
    run_id: UUID,
    *,
    body: PartnerSiteFixAppliedRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/site-fix/runs/{run_id}/applied".format(
            run_id=quote(str(run_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteFixRun | None:
    if response.status_code == 200:
        response_200 = PartnerSiteFixRun.from_dict(response.json())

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
) -> Response[Error | PartnerSiteFixRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixAppliedRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerSiteFixRun]:
    """Report whether V1 applied a planned site-fix run.

     V1 only. `ok: true` (the plan is on the site and the public page is healthy) starts the after-crawl;
    the run ends `done` with `score_after`. `ok: false` records `rolled_back` with `error`. Only a
    `planned` run moves; a repeat report changes nothing. Signed with the context `v1-site-fix.`.
    Requires `partner.domains`.

    Args:
        run_id (UUID):
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixAppliedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteFixRun]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixAppliedRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerSiteFixRun | None:
    """Report whether V1 applied a planned site-fix run.

     V1 only. `ok: true` (the plan is on the site and the public page is healthy) starts the after-crawl;
    the run ends `done` with `score_after`. `ok: false` records `rolled_back` with `error`. Only a
    `planned` run moves; a repeat report changes nothing. Signed with the context `v1-site-fix.`.
    Requires `partner.domains`.

    Args:
        run_id (UUID):
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixAppliedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteFixRun
    """

    return sync_detailed(
        run_id=run_id,
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixAppliedRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[Error | PartnerSiteFixRun]:
    """Report whether V1 applied a planned site-fix run.

     V1 only. `ok: true` (the plan is on the site and the public page is healthy) starts the after-crawl;
    the run ends `done` with `score_after`. `ok: false` records `rolled_back` with `error`. Only a
    `planned` run moves; a repeat report changes nothing. Signed with the context `v1-site-fix.`.
    Requires `partner.domains`.

    Args:
        run_id (UUID):
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixAppliedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteFixRun]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteFixAppliedRequest,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Error | PartnerSiteFixRun | None:
    """Report whether V1 applied a planned site-fix run.

     V1 only. `ok: true` (the plan is on the site and the public page is healthy) starts the after-crawl;
    the run ends `done` with `score_after`. `ok: false` records `rolled_back` with `error`. Only a
    `planned` run moves; a repeat report changes nothing. Signed with the context `v1-site-fix.`.
    Requires `partner.domains`.

    Args:
        run_id (UUID):
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (PartnerSiteFixAppliedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteFixRun
    """

    return (
        await asyncio_detailed(
            run_id=run_id,
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
