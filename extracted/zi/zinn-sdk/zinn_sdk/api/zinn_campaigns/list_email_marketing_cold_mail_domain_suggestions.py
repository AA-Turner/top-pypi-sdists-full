from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_email_marketing_cold_mail_domain_suggestions_response_200 import (
    ListEmailMarketingColdMailDomainSuggestionsResponse200,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    main: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["main"] = main

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/cold/mail-domains/suggestions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListEmailMarketingColdMailDomainSuggestionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListEmailMarketingColdMailDomainSuggestionsResponse200.from_dict(response.json())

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
) -> Response[Error | ListEmailMarketingColdMailDomainSuggestionsResponse200]:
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
    main: str,
) -> Response[Error | ListEmailMarketingColdMailDomainSuggestionsResponse200]:
    """Lookalike sending domains for a main domain.

     Gated on `email_marketing.view`. Candidate names only; availability and price come from the normal
    domain search. The main site domain and domains already added are never offered.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        main (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListEmailMarketingColdMailDomainSuggestionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        main=main,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    main: str,
) -> Error | ListEmailMarketingColdMailDomainSuggestionsResponse200 | None:
    """Lookalike sending domains for a main domain.

     Gated on `email_marketing.view`. Candidate names only; availability and price come from the normal
    domain search. The main site domain and domains already added are never offered.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        main (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListEmailMarketingColdMailDomainSuggestionsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        main=main,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    main: str,
) -> Response[Error | ListEmailMarketingColdMailDomainSuggestionsResponse200]:
    """Lookalike sending domains for a main domain.

     Gated on `email_marketing.view`. Candidate names only; availability and price come from the normal
    domain search. The main site domain and domains already added are never offered.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        main (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListEmailMarketingColdMailDomainSuggestionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        main=main,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    main: str,
) -> Error | ListEmailMarketingColdMailDomainSuggestionsResponse200 | None:
    """Lookalike sending domains for a main domain.

     Gated on `email_marketing.view`. Candidate names only; availability and price come from the normal
    domain search. The main site domain and domains already added are never offered.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        main (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListEmailMarketingColdMailDomainSuggestionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            main=main,
        )
    ).parsed
