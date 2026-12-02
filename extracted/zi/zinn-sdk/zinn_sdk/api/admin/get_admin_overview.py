from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_overview import AdminOverview
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/overview",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminOverview | Error | None:
    if response.status_code == 200:
        response_200 = AdminOverview.from_dict(response.json())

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
) -> Response[AdminOverview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminOverview | Error]:
    """Platform overview KPIs + fleet/provisioning/pipeline panels.

     The staff dashboard's top-level counts (customers, active sites, MRR, fleet health, provisioning-in-
    flight) plus the fleet, recent-provisioning and translation-pipeline panels.

    `recent_provisioning` is the same feed as `listAdminProvisioning`, capped to the panel's size.
    Unlike that endpoint it **degrades to an empty list** rather than returning `503` when the workflow
    store is unreachable: this response also carries customers, MRR, fleet health and the pipeline, and
    one unreachable dependency must not black out the platform's landing screen. Use
    `listAdminProvisioning` when the distinction between "idle" and "unknown" matters. Requires staff +
    `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOverview | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminOverview | Error | None:
    """Platform overview KPIs + fleet/provisioning/pipeline panels.

     The staff dashboard's top-level counts (customers, active sites, MRR, fleet health, provisioning-in-
    flight) plus the fleet, recent-provisioning and translation-pipeline panels.

    `recent_provisioning` is the same feed as `listAdminProvisioning`, capped to the panel's size.
    Unlike that endpoint it **degrades to an empty list** rather than returning `503` when the workflow
    store is unreachable: this response also carries customers, MRR, fleet health and the pipeline, and
    one unreachable dependency must not black out the platform's landing screen. Use
    `listAdminProvisioning` when the distinction between "idle" and "unknown" matters. Requires staff +
    `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOverview | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminOverview | Error]:
    """Platform overview KPIs + fleet/provisioning/pipeline panels.

     The staff dashboard's top-level counts (customers, active sites, MRR, fleet health, provisioning-in-
    flight) plus the fleet, recent-provisioning and translation-pipeline panels.

    `recent_provisioning` is the same feed as `listAdminProvisioning`, capped to the panel's size.
    Unlike that endpoint it **degrades to an empty list** rather than returning `503` when the workflow
    store is unreachable: this response also carries customers, MRR, fleet health and the pipeline, and
    one unreachable dependency must not black out the platform's landing screen. Use
    `listAdminProvisioning` when the distinction between "idle" and "unknown" matters. Requires staff +
    `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOverview | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminOverview | Error | None:
    """Platform overview KPIs + fleet/provisioning/pipeline panels.

     The staff dashboard's top-level counts (customers, active sites, MRR, fleet health, provisioning-in-
    flight) plus the fleet, recent-provisioning and translation-pipeline panels.

    `recent_provisioning` is the same feed as `listAdminProvisioning`, capped to the panel's size.
    Unlike that endpoint it **degrades to an empty list** rather than returning `503` when the workflow
    store is unreachable: this response also carries customers, MRR, fleet health and the pipeline, and
    one unreachable dependency must not black out the platform's landing screen. Use
    `listAdminProvisioning` when the distinction between "idle" and "unknown" matters. Requires staff +
    `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOverview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
