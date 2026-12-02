from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_country import EmailMarketingColdCountry
from ...models.email_marketing_cold_country_set import EmailMarketingColdCountrySet
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    country: str,
    *,
    body: EmailMarketingColdCountrySet,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/email-marketing/cold/countries/{country}".format(
            country=quote(str(country), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdCountry | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdCountry.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdCountry | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdCountrySet,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdCountry | Error]:
    """Override the Cold Outreach rule for one country, after the warning.

     Gated on `email_marketing.manage`. Any rule other than the default needs `acknowledged: true`: the
    screen shows a warning that the default reflects the country's law and the organisation is
    responsible for sending there. The override is audited as `email_marketing.cold.country_override`
    (country, rule, default, who, when). Setting the default rule again removes the override. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        country (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdCountrySet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdCountry | Error]
    """

    kwargs = _get_kwargs(
        country=country,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdCountrySet,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdCountry | Error | None:
    """Override the Cold Outreach rule for one country, after the warning.

     Gated on `email_marketing.manage`. Any rule other than the default needs `acknowledged: true`: the
    screen shows a warning that the default reflects the country's law and the organisation is
    responsible for sending there. The override is audited as `email_marketing.cold.country_override`
    (country, rule, default, who, when). Setting the default rule again removes the override. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        country (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdCountrySet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdCountry | Error
    """

    return sync_detailed(
        country=country,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdCountrySet,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdCountry | Error]:
    """Override the Cold Outreach rule for one country, after the warning.

     Gated on `email_marketing.manage`. Any rule other than the default needs `acknowledged: true`: the
    screen shows a warning that the default reflects the country's law and the organisation is
    responsible for sending there. The override is audited as `email_marketing.cold.country_override`
    (country, rule, default, who, when). Setting the default rule again removes the override. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        country (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdCountrySet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdCountry | Error]
    """

    kwargs = _get_kwargs(
        country=country,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdCountrySet,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdCountry | Error | None:
    """Override the Cold Outreach rule for one country, after the warning.

     Gated on `email_marketing.manage`. Any rule other than the default needs `acknowledged: true`: the
    screen shows a warning that the default reflects the country's law and the organisation is
    responsible for sending there. The override is audited as `email_marketing.cold.country_override`
    (country, rule, default, who, when). Setting the default rule again removes the override. `404`
    (`refusal.campaigns.gone`) when the caller has no acting organisation.

    Args:
        country (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdCountrySet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdCountry | Error
    """

    return (
        await asyncio_detailed(
            country=country,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
