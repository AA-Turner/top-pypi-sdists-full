from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_domain_vetting_reports_response_200 import ListDomainVettingReportsResponse200
from ...models.list_domain_vetting_reports_sort import ListDomainVettingReportsSort
from ...models.list_domain_vetting_reports_status import ListDomainVettingReportsStatus
from ...models.list_domain_vetting_reports_verdict import ListDomainVettingReportsVerdict
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    verdict: ListDomainVettingReportsVerdict | Unset = UNSET,
    status: ListDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ListDomainVettingReportsSort | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    json_verdict: str | Unset = UNSET
    if not isinstance(verdict, Unset):
        json_verdict = verdict.value

    params["verdict"] = json_verdict

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["min_score"] = min_score

    params["max_score"] = max_score

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domain-vetting/reports",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDomainVettingReportsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDomainVettingReportsResponse200.from_dict(response.json())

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
) -> Response[Error | ListDomainVettingReportsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    verdict: ListDomainVettingReportsVerdict | Unset = UNSET,
    status: ListDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ListDomainVettingReportsSort | Unset = UNSET,
) -> Response[Error | ListDomainVettingReportsResponse200]:
    """Your domain vetting reports, filtered and sorted.

     Up to 200 of the organisation's reports (V1 parity), newest first unless `sort` says otherwise. A
    free read of stored rows.

    Args:
        q (str | Unset):
        verdict (ListDomainVettingReportsVerdict | Unset):
        status (ListDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ListDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDomainVettingReportsResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
        verdict=verdict,
        status=status,
        min_score=min_score,
        max_score=max_score,
        sort=sort,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    verdict: ListDomainVettingReportsVerdict | Unset = UNSET,
    status: ListDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ListDomainVettingReportsSort | Unset = UNSET,
) -> Error | ListDomainVettingReportsResponse200 | None:
    """Your domain vetting reports, filtered and sorted.

     Up to 200 of the organisation's reports (V1 parity), newest first unless `sort` says otherwise. A
    free read of stored rows.

    Args:
        q (str | Unset):
        verdict (ListDomainVettingReportsVerdict | Unset):
        status (ListDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ListDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDomainVettingReportsResponse200
    """

    return sync_detailed(
        client=client,
        q=q,
        verdict=verdict,
        status=status,
        min_score=min_score,
        max_score=max_score,
        sort=sort,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    verdict: ListDomainVettingReportsVerdict | Unset = UNSET,
    status: ListDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ListDomainVettingReportsSort | Unset = UNSET,
) -> Response[Error | ListDomainVettingReportsResponse200]:
    """Your domain vetting reports, filtered and sorted.

     Up to 200 of the organisation's reports (V1 parity), newest first unless `sort` says otherwise. A
    free read of stored rows.

    Args:
        q (str | Unset):
        verdict (ListDomainVettingReportsVerdict | Unset):
        status (ListDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ListDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDomainVettingReportsResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
        verdict=verdict,
        status=status,
        min_score=min_score,
        max_score=max_score,
        sort=sort,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    verdict: ListDomainVettingReportsVerdict | Unset = UNSET,
    status: ListDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ListDomainVettingReportsSort | Unset = UNSET,
) -> Error | ListDomainVettingReportsResponse200 | None:
    """Your domain vetting reports, filtered and sorted.

     Up to 200 of the organisation's reports (V1 parity), newest first unless `sort` says otherwise. A
    free read of stored rows.

    Args:
        q (str | Unset):
        verdict (ListDomainVettingReportsVerdict | Unset):
        status (ListDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ListDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDomainVettingReportsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            verdict=verdict,
            status=status,
            min_score=min_score,
            max_score=max_score,
            sort=sort,
        )
    ).parsed
