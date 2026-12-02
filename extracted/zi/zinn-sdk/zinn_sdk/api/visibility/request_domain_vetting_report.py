from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_vet_request import DomainVetRequest
from ...models.domain_vet_requested import DomainVetRequested
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainVetRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domain-vetting/reports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainVetRequested | Error | None:
    if response.status_code == 200:
        response_200 = DomainVetRequested.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = DomainVetRequested.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainVetRequested | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainVetRequest,
) -> Response[DomainVetRequested | Error]:
    """Vet a domain — spends one report credit.

     Starts a pre-purchase report on `domain` for the search market `location_code` (default `2840`, the
    United States). One report credit is taken when the report is created and the report is built in the
    background (poll `GET /v1/domain-vetting/reports/{report_id}`). A report where nothing could be
    read, or one the account's standing no longer allows by the time it runs, gives its credit back.
    Asking again about the same domain and market inside `reuse_days` returns the existing report with
    `200` and costs nothing.

    Refused with `403` when the organisation holds no credit or is not in good standing, `422` for
    something that is not a domain or a market we read, and `503` when reports cannot be started right
    now — in every refusal no credit is taken.

    Args:
        body (DomainVetRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainVetRequested | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: DomainVetRequest,
) -> DomainVetRequested | Error | None:
    """Vet a domain — spends one report credit.

     Starts a pre-purchase report on `domain` for the search market `location_code` (default `2840`, the
    United States). One report credit is taken when the report is created and the report is built in the
    background (poll `GET /v1/domain-vetting/reports/{report_id}`). A report where nothing could be
    read, or one the account's standing no longer allows by the time it runs, gives its credit back.
    Asking again about the same domain and market inside `reuse_days` returns the existing report with
    `200` and costs nothing.

    Refused with `403` when the organisation holds no credit or is not in good standing, `422` for
    something that is not a domain or a market we read, and `503` when reports cannot be started right
    now — in every refusal no credit is taken.

    Args:
        body (DomainVetRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainVetRequested | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainVetRequest,
) -> Response[DomainVetRequested | Error]:
    """Vet a domain — spends one report credit.

     Starts a pre-purchase report on `domain` for the search market `location_code` (default `2840`, the
    United States). One report credit is taken when the report is created and the report is built in the
    background (poll `GET /v1/domain-vetting/reports/{report_id}`). A report where nothing could be
    read, or one the account's standing no longer allows by the time it runs, gives its credit back.
    Asking again about the same domain and market inside `reuse_days` returns the existing report with
    `200` and costs nothing.

    Refused with `403` when the organisation holds no credit or is not in good standing, `422` for
    something that is not a domain or a market we read, and `503` when reports cannot be started right
    now — in every refusal no credit is taken.

    Args:
        body (DomainVetRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainVetRequested | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainVetRequest,
) -> DomainVetRequested | Error | None:
    """Vet a domain — spends one report credit.

     Starts a pre-purchase report on `domain` for the search market `location_code` (default `2840`, the
    United States). One report credit is taken when the report is created and the report is built in the
    background (poll `GET /v1/domain-vetting/reports/{report_id}`). A report where nothing could be
    read, or one the account's standing no longer allows by the time it runs, gives its credit back.
    Asking again about the same domain and market inside `reuse_days` returns the existing report with
    `200` and costs nothing.

    Refused with `403` when the organisation holds no credit or is not in good standing, `422` for
    something that is not a domain or a market we read, and `503` when reports cannot be started right
    now — in every refusal no credit is taken.

    Args:
        body (DomainVetRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainVetRequested | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
