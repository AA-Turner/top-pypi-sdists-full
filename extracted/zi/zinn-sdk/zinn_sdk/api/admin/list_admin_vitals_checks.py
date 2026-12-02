from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_vitals_check_list import AdminVitalsCheckList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["status"] = status

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vitals/checks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVitalsCheckList | Error | None:
    if response.status_code == 200:
        response_200 = AdminVitalsCheckList.from_dict(response.json())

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
) -> Response[AdminVitalsCheckList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminVitalsCheckList | Error]:
    """The staff checks already run — so yesterday's can be found again.

     ⛔⛔ **Until this existed, `getAdminVitalsCheck` could only be called with an id the caller had just
    been handed by the POST below** (D14373). The id was held transiently, in one screen's memory, for
    one page load: reload it and the measurement was gone for good — not deleted, simply unaddressable.

    ⭐ Note this is a **different question** from *"does anything call the detail endpoint"*. Something
    does — the console polls it with the id the POST returned, so a caller-based probe reports it
    healthy. The question that finds the defect is *"can the id be obtained for an **arbitrary** row"*,
    and for every check older than the current page load the answer was no.

    ⛔ Staff checks only. The detail endpoint filters on `is_staff_check` for the same reason and this
    must too — a staff permission is not a licence to serve every tenant's checks through a surface
    built for something else, and as a **list** that would be cross-tenant rather than one row.

    Args:
        status (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVitalsCheckList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminVitalsCheckList | Error | None:
    """The staff checks already run — so yesterday's can be found again.

     ⛔⛔ **Until this existed, `getAdminVitalsCheck` could only be called with an id the caller had just
    been handed by the POST below** (D14373). The id was held transiently, in one screen's memory, for
    one page load: reload it and the measurement was gone for good — not deleted, simply unaddressable.

    ⭐ Note this is a **different question** from *"does anything call the detail endpoint"*. Something
    does — the console polls it with the id the POST returned, so a caller-based probe reports it
    healthy. The question that finds the defect is *"can the id be obtained for an **arbitrary** row"*,
    and for every check older than the current page load the answer was no.

    ⛔ Staff checks only. The detail endpoint filters on `is_staff_check` for the same reason and this
    must too — a staff permission is not a licence to serve every tenant's checks through a surface
    built for something else, and as a **list** that would be cross-tenant rather than one row.

    Args:
        status (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVitalsCheckList | Error
    """

    return sync_detailed(
        client=client,
        status=status,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminVitalsCheckList | Error]:
    """The staff checks already run — so yesterday's can be found again.

     ⛔⛔ **Until this existed, `getAdminVitalsCheck` could only be called with an id the caller had just
    been handed by the POST below** (D14373). The id was held transiently, in one screen's memory, for
    one page load: reload it and the measurement was gone for good — not deleted, simply unaddressable.

    ⭐ Note this is a **different question** from *"does anything call the detail endpoint"*. Something
    does — the console polls it with the id the POST returned, so a caller-based probe reports it
    healthy. The question that finds the defect is *"can the id be obtained for an **arbitrary** row"*,
    and for every check older than the current page load the answer was no.

    ⛔ Staff checks only. The detail endpoint filters on `is_staff_check` for the same reason and this
    must too — a staff permission is not a licence to serve every tenant's checks through a surface
    built for something else, and as a **list** that would be cross-tenant rather than one row.

    Args:
        status (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVitalsCheckList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminVitalsCheckList | Error | None:
    """The staff checks already run — so yesterday's can be found again.

     ⛔⛔ **Until this existed, `getAdminVitalsCheck` could only be called with an id the caller had just
    been handed by the POST below** (D14373). The id was held transiently, in one screen's memory, for
    one page load: reload it and the measurement was gone for good — not deleted, simply unaddressable.

    ⭐ Note this is a **different question** from *"does anything call the detail endpoint"*. Something
    does — the console polls it with the id the POST returned, so a caller-based probe reports it
    healthy. The question that finds the defect is *"can the id be obtained for an **arbitrary** row"*,
    and for every check older than the current page load the answer was no.

    ⛔ Staff checks only. The detail endpoint filters on `is_staff_check` for the same reason and this
    must too — a staff permission is not a licence to serve every tenant's checks through a surface
    built for something else, and as a **list** that would be cross-tenant rather than one row.

    Args:
        status (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVitalsCheckList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
