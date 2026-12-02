from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.report_managed_care_body import ReportManagedCareBody
from ...models.report_managed_care_response_200 import ReportManagedCareResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReportManagedCareBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/care/report",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportManagedCareResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportManagedCareResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 410:
        response_410 = Error.from_dict(response.json())

        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReportManagedCareResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportManagedCareBody,
) -> Response[Error | ReportManagedCareResponse200]:
    """A cared machine's own patch report (machine-to-engine).

     SERVERCARE-r2 (docs/1321). Called by the care agent's timer on the customer's machine, never by a
    person. The `Authorization: Bearer <token>` header carries the per-machine token minted at connect
    (stored as a digest only); there is no session. `401` for an unknown token, `410 CARE_ENDED` once
    care is removed (the agent uninstalls itself). Throttled `care-report` 60/min.

    Args:
        body (ReportManagedCareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportManagedCareResponse200]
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
    body: ReportManagedCareBody,
) -> Error | ReportManagedCareResponse200 | None:
    """A cared machine's own patch report (machine-to-engine).

     SERVERCARE-r2 (docs/1321). Called by the care agent's timer on the customer's machine, never by a
    person. The `Authorization: Bearer <token>` header carries the per-machine token minted at connect
    (stored as a digest only); there is no session. `401` for an unknown token, `410 CARE_ENDED` once
    care is removed (the agent uninstalls itself). Throttled `care-report` 60/min.

    Args:
        body (ReportManagedCareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportManagedCareResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportManagedCareBody,
) -> Response[Error | ReportManagedCareResponse200]:
    """A cared machine's own patch report (machine-to-engine).

     SERVERCARE-r2 (docs/1321). Called by the care agent's timer on the customer's machine, never by a
    person. The `Authorization: Bearer <token>` header carries the per-machine token minted at connect
    (stored as a digest only); there is no session. `401` for an unknown token, `410 CARE_ENDED` once
    care is removed (the agent uninstalls itself). Throttled `care-report` 60/min.

    Args:
        body (ReportManagedCareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportManagedCareResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportManagedCareBody,
) -> Error | ReportManagedCareResponse200 | None:
    """A cared machine's own patch report (machine-to-engine).

     SERVERCARE-r2 (docs/1321). Called by the care agent's timer on the customer's machine, never by a
    person. The `Authorization: Bearer <token>` header carries the per-machine token minted at connect
    (stored as a digest only); there is no session. `401` for an unknown token, `410 CARE_ENDED` once
    care is removed (the agent uninstalls itself). Throttled `care-report` 60/min.

    Args:
        body (ReportManagedCareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportManagedCareResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
