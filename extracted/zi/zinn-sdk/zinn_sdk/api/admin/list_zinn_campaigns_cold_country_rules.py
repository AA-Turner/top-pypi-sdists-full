from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_campaigns_cold_country_rule_list import ZinnCampaignsColdCountryRuleList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/zinn-campaigns/cold/countries",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnCampaignsColdCountryRuleList | None:
    if response.status_code == 200:
        response_200 = ZinnCampaignsColdCountryRuleList.from_dict(response.json())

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
) -> Response[Error | ZinnCampaignsColdCountryRuleList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnCampaignsColdCountryRuleList]:
    """The default Cold Outreach rule per country (staff).

     Every platform default row (`refused`, `b2b_only` or `allowed`, with the law it rests on). `ZZ`
    answers for an unknown country and every country with no row. A customer's own override is theirs
    and is not shown here. Requires `abuse.view` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdCountryRuleList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnCampaignsColdCountryRuleList | None:
    """The default Cold Outreach rule per country (staff).

     Every platform default row (`refused`, `b2b_only` or `allowed`, with the law it rests on). `ZZ`
    answers for an unknown country and every country with no row. A customer's own override is theirs
    and is not shown here. Requires `abuse.view` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdCountryRuleList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ZinnCampaignsColdCountryRuleList]:
    """The default Cold Outreach rule per country (staff).

     Every platform default row (`refused`, `b2b_only` or `allowed`, with the law it rests on). `ZZ`
    answers for an unknown country and every country with no row. A customer's own override is theirs
    and is not shown here. Requires `abuse.view` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnCampaignsColdCountryRuleList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ZinnCampaignsColdCountryRuleList | None:
    """The default Cold Outreach rule per country (staff).

     Every platform default row (`refused`, `b2b_only` or `allowed`, with the law it rests on). `ZZ`
    answers for an unknown country and every country with no row. A customer's own override is theirs
    and is not shown here. Requires `abuse.view` or `billing.entitlement.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnCampaignsColdCountryRuleList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
