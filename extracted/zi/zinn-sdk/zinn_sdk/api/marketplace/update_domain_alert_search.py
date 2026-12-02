from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_domain_alert_search_body import UpdateDomainAlertSearchBody
from ...models.update_domain_alert_search_response_200 import UpdateDomainAlertSearchResponse200
from ...types import Response


def _get_kwargs(
    search_id: UUID,
    *,
    body: UpdateDomainAlertSearchBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/domain-alerts/searches/{search_id}".format(
            search_id=quote(str(search_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateDomainAlertSearchResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateDomainAlertSearchResponse200.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateDomainAlertSearchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateDomainAlertSearchBody,
) -> Response[Error | UpdateDomainAlertSearchResponse200]:
    """Rename, pause or resume a saved search.

     `active: false` pauses (kept, not counted). `active: true` resumes it within the allowance (`422`
    past it) and takes a fresh baseline, so domains added while it was paused are not announced.

    Args:
        search_id (UUID):
        body (UpdateDomainAlertSearchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateDomainAlertSearchResponse200]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateDomainAlertSearchBody,
) -> Error | UpdateDomainAlertSearchResponse200 | None:
    """Rename, pause or resume a saved search.

     `active: false` pauses (kept, not counted). `active: true` resumes it within the allowance (`422`
    past it) and takes a fresh baseline, so domains added while it was paused are not announced.

    Args:
        search_id (UUID):
        body (UpdateDomainAlertSearchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateDomainAlertSearchResponse200
    """

    return sync_detailed(
        search_id=search_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateDomainAlertSearchBody,
) -> Response[Error | UpdateDomainAlertSearchResponse200]:
    """Rename, pause or resume a saved search.

     `active: false` pauses (kept, not counted). `active: true` resumes it within the allowance (`422`
    past it) and takes a fresh baseline, so domains added while it was paused are not announced.

    Args:
        search_id (UUID):
        body (UpdateDomainAlertSearchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateDomainAlertSearchResponse200]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    search_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateDomainAlertSearchBody,
) -> Error | UpdateDomainAlertSearchResponse200 | None:
    """Rename, pause or resume a saved search.

     `active: false` pauses (kept, not counted). `active: true` resumes it within the allowance (`422`
    past it) and takes a fresh baseline, so domains added while it was paused are not announced.

    Args:
        search_id (UUID):
        body (UpdateDomainAlertSearchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateDomainAlertSearchResponse200
    """

    return (
        await asyncio_detailed(
            search_id=search_id,
            client=client,
            body=body,
        )
    ).parsed
