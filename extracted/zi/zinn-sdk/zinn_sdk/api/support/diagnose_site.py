from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.diagnose_site_body import DiagnoseSiteBody
from ...models.error import Error
from ...models.site_diagnosis import SiteDiagnosis
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: DiagnoseSiteBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/diagnose".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteDiagnosis | None:
    if response.status_code == 200:
        response_200 = SiteDiagnosis.from_dict(response.json())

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
) -> Response[Error | SiteDiagnosis]:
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
    body: DiagnoseSiteBody | Unset = UNSET,
) -> Response[Error | SiteDiagnosis]:
    """Run the support AI against one site — check it, fix what is fixable, record the rest.

     Runs every diagnostic probe against the named site: whether it is being throttled by its plan's LVE
    limits (the cause of `508 Resource Limit Is Reached`), whether a `php.ini` value is below what the
    plan already allows, whether it runs a retired PHP version, and how much of its disk allowance is
    used.

    Remedies on the platform's named safe list are then applied — audit-logged and reversible — and
    everything that cannot be fixed becomes a **recommendation** the customer and staff can both see.

    ⛔⛔ **A remedy can never grant a limit the plan does not include.** Every one runs through the same
    customer-band service a person would use, and an application that moved what the site is entitled to
    is refused rather than reported as applied.

    ⛔ `complete` is `false` and `blind_probes` names what could not be read. "We found nothing wrong"
    and "we could not look" are different answers and the client must render them differently. Requires
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiagnoseSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDiagnosis]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DiagnoseSiteBody | Unset = UNSET,
) -> Error | SiteDiagnosis | None:
    """Run the support AI against one site — check it, fix what is fixable, record the rest.

     Runs every diagnostic probe against the named site: whether it is being throttled by its plan's LVE
    limits (the cause of `508 Resource Limit Is Reached`), whether a `php.ini` value is below what the
    plan already allows, whether it runs a retired PHP version, and how much of its disk allowance is
    used.

    Remedies on the platform's named safe list are then applied — audit-logged and reversible — and
    everything that cannot be fixed becomes a **recommendation** the customer and staff can both see.

    ⛔⛔ **A remedy can never grant a limit the plan does not include.** Every one runs through the same
    customer-band service a person would use, and an application that moved what the site is entitled to
    is refused rather than reported as applied.

    ⛔ `complete` is `false` and `blind_probes` names what could not be read. "We found nothing wrong"
    and "we could not look" are different answers and the client must render them differently. Requires
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiagnoseSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDiagnosis
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DiagnoseSiteBody | Unset = UNSET,
) -> Response[Error | SiteDiagnosis]:
    """Run the support AI against one site — check it, fix what is fixable, record the rest.

     Runs every diagnostic probe against the named site: whether it is being throttled by its plan's LVE
    limits (the cause of `508 Resource Limit Is Reached`), whether a `php.ini` value is below what the
    plan already allows, whether it runs a retired PHP version, and how much of its disk allowance is
    used.

    Remedies on the platform's named safe list are then applied — audit-logged and reversible — and
    everything that cannot be fixed becomes a **recommendation** the customer and staff can both see.

    ⛔⛔ **A remedy can never grant a limit the plan does not include.** Every one runs through the same
    customer-band service a person would use, and an application that moved what the site is entitled to
    is refused rather than reported as applied.

    ⛔ `complete` is `false` and `blind_probes` names what could not be read. "We found nothing wrong"
    and "we could not look" are different answers and the client must render them differently. Requires
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiagnoseSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDiagnosis]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DiagnoseSiteBody | Unset = UNSET,
) -> Error | SiteDiagnosis | None:
    """Run the support AI against one site — check it, fix what is fixable, record the rest.

     Runs every diagnostic probe against the named site: whether it is being throttled by its plan's LVE
    limits (the cause of `508 Resource Limit Is Reached`), whether a `php.ini` value is below what the
    plan already allows, whether it runs a retired PHP version, and how much of its disk allowance is
    used.

    Remedies on the platform's named safe list are then applied — audit-logged and reversible — and
    everything that cannot be fixed becomes a **recommendation** the customer and staff can both see.

    ⛔⛔ **A remedy can never grant a limit the plan does not include.** Every one runs through the same
    customer-band service a person would use, and an application that moved what the site is entitled to
    is refused rather than reported as applied.

    ⛔ `complete` is `false` and `blind_probes` names what could not be read. "We found nothing wrong"
    and "we could not look" are different answers and the client must render them differently. Requires
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DiagnoseSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDiagnosis
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
