from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.local_listings_details import LocalListingsDetails
from ...models.local_listings_job import LocalListingsJob
from ...types import Response


def _get_kwargs(
    job_id: UUID,
    *,
    body: LocalListingsDetails,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/local-listings/{job_id}/details".format(
            job_id=quote(str(job_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LocalListingsJob | None:
    if response.status_code == 200:
        response_200 = LocalListingsJob.from_dict(response.json())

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
) -> Response[Error | LocalListingsJob]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LocalListingsDetails,
) -> Response[Error | LocalListingsJob]:
    """Send (or correct, until staff confirm) the business details and category.

     Refused with `422` and a field code (`business_name_required`, `address1_required`, `city_required`,
    `postcode_required`, `country_required`, `telephone_required`, `country_invalid`,
    `telephone_invalid`, `website_url_invalid`, `not_waiting_for_details`).

    Args:
        job_id (UUID):
        body (LocalListingsDetails):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalListingsJob]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LocalListingsDetails,
) -> Error | LocalListingsJob | None:
    """Send (or correct, until staff confirm) the business details and category.

     Refused with `422` and a field code (`business_name_required`, `address1_required`, `city_required`,
    `postcode_required`, `country_required`, `telephone_required`, `country_invalid`,
    `telephone_invalid`, `website_url_invalid`, `not_waiting_for_details`).

    Args:
        job_id (UUID):
        body (LocalListingsDetails):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalListingsJob
    """

    return sync_detailed(
        job_id=job_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LocalListingsDetails,
) -> Response[Error | LocalListingsJob]:
    """Send (or correct, until staff confirm) the business details and category.

     Refused with `422` and a field code (`business_name_required`, `address1_required`, `city_required`,
    `postcode_required`, `country_required`, `telephone_required`, `country_invalid`,
    `telephone_invalid`, `website_url_invalid`, `not_waiting_for_details`).

    Args:
        job_id (UUID):
        body (LocalListingsDetails):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LocalListingsJob]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LocalListingsDetails,
) -> Error | LocalListingsJob | None:
    """Send (or correct, until staff confirm) the business details and category.

     Refused with `422` and a field code (`business_name_required`, `address1_required`, `city_required`,
    `postcode_required`, `country_required`, `telephone_required`, `country_invalid`,
    `telephone_invalid`, `website_url_invalid`, `not_waiting_for_details`).

    Args:
        job_id (UUID):
        body (LocalListingsDetails):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LocalListingsJob
    """

    return (
        await asyncio_detailed(
            job_id=job_id,
            client=client,
            body=body,
        )
    ).parsed
