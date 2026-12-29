from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_visibility_audit_body import RunVisibilityAuditBody
from ...models.run_visibility_audit_response_200 import RunVisibilityAuditResponse200
from ...models.run_visibility_audit_response_202 import RunVisibilityAuditResponse202
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: RunVisibilityAuditBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/visibility/targets/{target_id}/run".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202 | None:
    if response.status_code == 200:
        response_200 = RunVisibilityAuditResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = RunVisibilityAuditResponse202.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RunVisibilityAuditBody,
) -> Response[Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202]:
    """Run an audit now.

     Starts an on-demand audit and returns `202` with a workflow id. While a run of the same kind is open
    for this domain, the same question again returns `202` with that run, and another question (another
    market, page or phrase) is refused with `409`: nothing is started and nothing is charged. The
    scheduled audit is included in the add-on; an on-demand run **spends Zinn® credits**, and the
    request is refused with `403` when the balance will not cover it.

    This is asynchronous by necessity, not by preference: one AI-visibility audit is a dozen provider
    calls and some answer engines take minutes. Poll the audit list for the result.

    The workflow id is deterministic per target and product, so pressing the button twice while a run is
    in flight costs one audit rather than two. A run after a finished one always starts.

    Rank tracking, product data and reputation measure only what the customer has supplied, so they are
    refused with `422` — before anything is spent — until the target has at least one search phrase,
    product or confirmed review profile respectively.

    A run a metered SEO allowance pays for — a site audit, a backlink refresh, a keyword list, a domain
    report, or a link-watch check — spends that allowance and **no credit**; once the month's allowance
    is used it is refused with `422` naming the allowance and the day it resets (see
    `VisibilityPlan.allowances`).

    Keyword research with no `page_url` reports the phrases the whole site is found for; with a
    `page_url` on the watched domain it reports the phrases that one page is found for (the audit
    summary's `basis` is `site` or `page`). A page on another host, or a `page_url` on any other kind,
    is refused with `422` before anything is spent.

    A domain report or competitors run that repeats a question answered by a complete run in the last 14
    days (same market and rival) answers `200` with that run instead of starting a new one, so asking
    twice never pays the data supplier twice.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunVisibilityAuditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RunVisibilityAuditBody,
) -> Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202 | None:
    """Run an audit now.

     Starts an on-demand audit and returns `202` with a workflow id. While a run of the same kind is open
    for this domain, the same question again returns `202` with that run, and another question (another
    market, page or phrase) is refused with `409`: nothing is started and nothing is charged. The
    scheduled audit is included in the add-on; an on-demand run **spends Zinn® credits**, and the
    request is refused with `403` when the balance will not cover it.

    This is asynchronous by necessity, not by preference: one AI-visibility audit is a dozen provider
    calls and some answer engines take minutes. Poll the audit list for the result.

    The workflow id is deterministic per target and product, so pressing the button twice while a run is
    in flight costs one audit rather than two. A run after a finished one always starts.

    Rank tracking, product data and reputation measure only what the customer has supplied, so they are
    refused with `422` — before anything is spent — until the target has at least one search phrase,
    product or confirmed review profile respectively.

    A run a metered SEO allowance pays for — a site audit, a backlink refresh, a keyword list, a domain
    report, or a link-watch check — spends that allowance and **no credit**; once the month's allowance
    is used it is refused with `422` naming the allowance and the day it resets (see
    `VisibilityPlan.allowances`).

    Keyword research with no `page_url` reports the phrases the whole site is found for; with a
    `page_url` on the watched domain it reports the phrases that one page is found for (the audit
    summary's `basis` is `site` or `page`). A page on another host, or a `page_url` on any other kind,
    is refused with `422` before anything is spent.

    A domain report or competitors run that repeats a question answered by a complete run in the last 14
    days (same market and rival) answers `200` with that run instead of starting a new one, so asking
    twice never pays the data supplier twice.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunVisibilityAuditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RunVisibilityAuditBody,
) -> Response[Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202]:
    """Run an audit now.

     Starts an on-demand audit and returns `202` with a workflow id. While a run of the same kind is open
    for this domain, the same question again returns `202` with that run, and another question (another
    market, page or phrase) is refused with `409`: nothing is started and nothing is charged. The
    scheduled audit is included in the add-on; an on-demand run **spends Zinn® credits**, and the
    request is refused with `403` when the balance will not cover it.

    This is asynchronous by necessity, not by preference: one AI-visibility audit is a dozen provider
    calls and some answer engines take minutes. Poll the audit list for the result.

    The workflow id is deterministic per target and product, so pressing the button twice while a run is
    in flight costs one audit rather than two. A run after a finished one always starts.

    Rank tracking, product data and reputation measure only what the customer has supplied, so they are
    refused with `422` — before anything is spent — until the target has at least one search phrase,
    product or confirmed review profile respectively.

    A run a metered SEO allowance pays for — a site audit, a backlink refresh, a keyword list, a domain
    report, or a link-watch check — spends that allowance and **no credit**; once the month's allowance
    is used it is refused with `422` naming the allowance and the day it resets (see
    `VisibilityPlan.allowances`).

    Keyword research with no `page_url` reports the phrases the whole site is found for; with a
    `page_url` on the watched domain it reports the phrases that one page is found for (the audit
    summary's `basis` is `site` or `page`). A page on another host, or a `page_url` on any other kind,
    is refused with `422` before anything is spent.

    A domain report or competitors run that repeats a question answered by a complete run in the last 14
    days (same market and rival) answers `200` with that run instead of starting a new one, so asking
    twice never pays the data supplier twice.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunVisibilityAuditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: RunVisibilityAuditBody,
) -> Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202 | None:
    """Run an audit now.

     Starts an on-demand audit and returns `202` with a workflow id. While a run of the same kind is open
    for this domain, the same question again returns `202` with that run, and another question (another
    market, page or phrase) is refused with `409`: nothing is started and nothing is charged. The
    scheduled audit is included in the add-on; an on-demand run **spends Zinn® credits**, and the
    request is refused with `403` when the balance will not cover it.

    This is asynchronous by necessity, not by preference: one AI-visibility audit is a dozen provider
    calls and some answer engines take minutes. Poll the audit list for the result.

    The workflow id is deterministic per target and product, so pressing the button twice while a run is
    in flight costs one audit rather than two. A run after a finished one always starts.

    Rank tracking, product data and reputation measure only what the customer has supplied, so they are
    refused with `422` — before anything is spent — until the target has at least one search phrase,
    product or confirmed review profile respectively.

    A run a metered SEO allowance pays for — a site audit, a backlink refresh, a keyword list, a domain
    report, or a link-watch check — spends that allowance and **no credit**; once the month's allowance
    is used it is refused with `422` naming the allowance and the day it resets (see
    `VisibilityPlan.allowances`).

    Keyword research with no `page_url` reports the phrases the whole site is found for; with a
    `page_url` on the watched domain it reports the phrases that one page is found for (the audit
    summary's `basis` is `site` or `page`). A page on another host, or a `page_url` on any other kind,
    is refused with `422` before anything is spent.

    A domain report or competitors run that repeats a question answered by a complete run in the last 14
    days (same market and rival) answers `200` with that run instead of starting a new one, so asking
    twice never pays the data supplier twice.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunVisibilityAuditBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunVisibilityAuditResponse200 | RunVisibilityAuditResponse202
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
