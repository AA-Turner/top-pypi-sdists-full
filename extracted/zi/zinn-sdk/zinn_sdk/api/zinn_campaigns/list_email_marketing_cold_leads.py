from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_lead_page import EmailMarketingColdLeadPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    import_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    json_import_id: str | Unset = UNSET
    if not isinstance(import_id, Unset):
        json_import_id = str(import_id)
    params["import_id"] = json_import_id

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/cold/leads",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdLeadPage | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdLeadPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdLeadPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    import_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[EmailMarketingColdLeadPage | Error]:
    """The organisation's Cold Outreach leads, one keyset page at a time.

     Gated on `email_marketing.view`. Every lead passed the import checks: a valid address whose domain
    receives mail, a country whose rule allows it, a business address where the rule is business-only,
    and not on the organisation's suppression list. Follow `next_after` to read every lead; `limit` is a
    page size, never a cap.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.
        import_id (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdLeadPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        limit=limit,
        import_id=import_id,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    import_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> EmailMarketingColdLeadPage | Error | None:
    """The organisation's Cold Outreach leads, one keyset page at a time.

     Gated on `email_marketing.view`. Every lead passed the import checks: a valid address whose domain
    receives mail, a country whose rule allows it, a business address where the rule is business-only,
    and not on the organisation's suppression list. Follow `next_after` to read every lead; `limit` is a
    page size, never a cap.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.
        import_id (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdLeadPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        after=after,
        limit=limit,
        import_id=import_id,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    import_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> Response[EmailMarketingColdLeadPage | Error]:
    """The organisation's Cold Outreach leads, one keyset page at a time.

     Gated on `email_marketing.view`. Every lead passed the import checks: a valid address whose domain
    receives mail, a country whose rule allows it, a business address where the rule is business-only,
    and not on the organisation's suppression list. Follow `next_after` to read every lead; `limit` is a
    page size, never a cap.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.
        import_id (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdLeadPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        limit=limit,
        import_id=import_id,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    import_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
) -> EmailMarketingColdLeadPage | Error | None:
    """The organisation's Cold Outreach leads, one keyset page at a time.

     Gated on `email_marketing.view`. Every lead passed the import checks: a valid address whose domain
    receives mail, a country whose rule allows it, a business address where the rule is business-only,
    and not on the organisation's suppression list. Follow `next_after` to read every lead; `limit` is a
    page size, never a cap.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.
        import_id (UUID | Unset):
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdLeadPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            after=after,
            limit=limit,
            import_id=import_id,
            q=q,
        )
    ).parsed
