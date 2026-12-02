from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_campaigns_cold_country_rule import ZinnCampaignsColdCountryRule
from ...models.zinn_campaigns_cold_country_rule_set import ZinnCampaignsColdCountryRuleSet
from ...types import Response


def _get_kwargs(
    country: str,
    *,
    body: ZinnCampaignsColdCountryRuleSet,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/zinn-campaigns/cold/countries/{country}".format(
            country=quote(str(country), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnCampaignsColdCountryRule | None:
    if response.status_code == 200:
        response_200 = ZinnCampaignsColdCountryRule.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ZinnCampaignsColdCountryRule]:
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
    body: ZinnCampaignsColdCountryRuleSet,
) -> Response[Error | ZinnCampaignsColdCountryRule]:
    """Set the default Cold Outreach rule for one country (staff).

     Audited (`email_marketing.cold.country_default.set`). Requires `billing.entitlement.manage`.

    Args:
        country (str):
        body (ZinnCampaignsColdCountryRuleSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdCountryRule]
    """

    kwargs = _get_kwargs(
        country=country,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdCountryRuleSet,
) -> Error | ZinnCampaignsColdCountryRule | None:
    """Set the default Cold Outreach rule for one country (staff).

     Audited (`email_marketing.cold.country_default.set`). Requires `billing.entitlement.manage`.

    Args:
        country (str):
        body (ZinnCampaignsColdCountryRuleSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdCountryRule
    """

    return sync_detailed(
        country=country,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdCountryRuleSet,
) -> Response[Error | ZinnCampaignsColdCountryRule]:
    """Set the default Cold Outreach rule for one country (staff).

     Audited (`email_marketing.cold.country_default.set`). Requires `billing.entitlement.manage`.

    Args:
        country (str):
        body (ZinnCampaignsColdCountryRuleSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdCountryRule]
    """

    kwargs = _get_kwargs(
        country=country,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    country: str,
    *,
    client: AuthenticatedClient | Client,
    body: ZinnCampaignsColdCountryRuleSet,
) -> Error | ZinnCampaignsColdCountryRule | None:
    """Set the default Cold Outreach rule for one country (staff).

     Audited (`email_marketing.cold.country_default.set`). Requires `billing.entitlement.manage`.

    Args:
        country (str):
        body (ZinnCampaignsColdCountryRuleSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdCountryRule
    """

    return (
        await asyncio_detailed(
            country=country,
            client=client,
            body=body,
        )
    ).parsed
