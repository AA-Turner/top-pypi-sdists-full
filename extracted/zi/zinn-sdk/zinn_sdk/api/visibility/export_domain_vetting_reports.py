from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.export_domain_vetting_reports_sort import ExportDomainVettingReportsSort
from ...models.export_domain_vetting_reports_status import ExportDomainVettingReportsStatus
from ...models.export_domain_vetting_reports_verdict import ExportDomainVettingReportsVerdict
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    verdict: ExportDomainVettingReportsVerdict | Unset = UNSET,
    status: ExportDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ExportDomainVettingReportsSort | Unset = UNSET,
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
        "url": "/v1/domain-vetting/reports/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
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
    verdict: ExportDomainVettingReportsVerdict | Unset = UNSET,
    status: ExportDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ExportDomainVettingReportsSort | Unset = UNSET,
) -> Response[Error | str]:
    """The filtered report list as a CSV file.

     V1 `export.csv` parity — the same filters as the list, up to 200 rows.

    Args:
        q (str | Unset):
        verdict (ExportDomainVettingReportsVerdict | Unset):
        status (ExportDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ExportDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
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
    verdict: ExportDomainVettingReportsVerdict | Unset = UNSET,
    status: ExportDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ExportDomainVettingReportsSort | Unset = UNSET,
) -> Error | str | None:
    """The filtered report list as a CSV file.

     V1 `export.csv` parity — the same filters as the list, up to 200 rows.

    Args:
        q (str | Unset):
        verdict (ExportDomainVettingReportsVerdict | Unset):
        status (ExportDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ExportDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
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
    verdict: ExportDomainVettingReportsVerdict | Unset = UNSET,
    status: ExportDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ExportDomainVettingReportsSort | Unset = UNSET,
) -> Response[Error | str]:
    """The filtered report list as a CSV file.

     V1 `export.csv` parity — the same filters as the list, up to 200 rows.

    Args:
        q (str | Unset):
        verdict (ExportDomainVettingReportsVerdict | Unset):
        status (ExportDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ExportDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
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
    verdict: ExportDomainVettingReportsVerdict | Unset = UNSET,
    status: ExportDomainVettingReportsStatus | Unset = UNSET,
    min_score: int | Unset = UNSET,
    max_score: int | Unset = UNSET,
    sort: ExportDomainVettingReportsSort | Unset = UNSET,
) -> Error | str | None:
    """The filtered report list as a CSV file.

     V1 `export.csv` parity — the same filters as the list, up to 200 rows.

    Args:
        q (str | Unset):
        verdict (ExportDomainVettingReportsVerdict | Unset):
        status (ExportDomainVettingReportsStatus | Unset):
        min_score (int | Unset):
        max_score (int | Unset):
        sort (ExportDomainVettingReportsSort | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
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
