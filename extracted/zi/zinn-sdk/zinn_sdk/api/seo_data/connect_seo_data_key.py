from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.connect_seo_data_key_source import ConnectSeoDataKeySource
from ...models.error import Error
from ...models.seo_data_account import SeoDataAccount
from ...models.seo_data_key_input import SeoDataKeyInput
from ...types import Response


def _get_kwargs(
    source: ConnectSeoDataKeySource,
    *,
    body: SeoDataKeyInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/data-sources/{source}/key".format(
            source=quote(str(source), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoDataAccount | None:
    if response.status_code == 200:
        response_200 = SeoDataAccount.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoDataAccount]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source: ConnectSeoDataKeySource,
    *,
    client: AuthenticatedClient,
    body: SeoDataKeyInput,
) -> Response[Error | SeoDataAccount]:
    """Connect the site owner's own key for one SEO data source (stored in Vault).

     Checks the key with the vendor using a call the vendor does not charge for, then stores it in Vault
    (`secret/orgs/<org>/seo-connections/<id>`) — never in a column, a log or the WordPress database —
    and keeps only its last four characters. Replaces an earlier key for the same source in the
    organization (the old one is deleted from Vault), and every feed that used it moves to the new key
    and runs again. A key the vendor refuses is not stored (`422 refusal.seoData.keyRefused`); a real
    key with no units left is stored and its feeds wait. A refusal that came from the vendor carries
    `failure` (§57): `credential_problem` with the vendor's `keys_url` for a wrong or revoked key, or
    its `billing_url` when the account's plan or subscription does not include the API;
    `provider_outage` (with the vendor's `status_url` where it publishes one) when the vendor is down or
    asked us to slow down (`503 refusal.seoData.vendorUnavailable`). Zinn®'s own vendor keys are never
    used for this. Moz takes an API token, or an Access ID with a Secret Key. Each vendor's requests and
    answers are checked against its published API reference (Semrush, SE Ranking and Moz read
    2026-10-13). Needs `seo.run`.

    Args:
        source (ConnectSeoDataKeySource):
        body (SeoDataKeyInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataAccount]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source: ConnectSeoDataKeySource,
    *,
    client: AuthenticatedClient,
    body: SeoDataKeyInput,
) -> Error | SeoDataAccount | None:
    """Connect the site owner's own key for one SEO data source (stored in Vault).

     Checks the key with the vendor using a call the vendor does not charge for, then stores it in Vault
    (`secret/orgs/<org>/seo-connections/<id>`) — never in a column, a log or the WordPress database —
    and keeps only its last four characters. Replaces an earlier key for the same source in the
    organization (the old one is deleted from Vault), and every feed that used it moves to the new key
    and runs again. A key the vendor refuses is not stored (`422 refusal.seoData.keyRefused`); a real
    key with no units left is stored and its feeds wait. A refusal that came from the vendor carries
    `failure` (§57): `credential_problem` with the vendor's `keys_url` for a wrong or revoked key, or
    its `billing_url` when the account's plan or subscription does not include the API;
    `provider_outage` (with the vendor's `status_url` where it publishes one) when the vendor is down or
    asked us to slow down (`503 refusal.seoData.vendorUnavailable`). Zinn®'s own vendor keys are never
    used for this. Moz takes an API token, or an Access ID with a Secret Key. Each vendor's requests and
    answers are checked against its published API reference (Semrush, SE Ranking and Moz read
    2026-10-13). Needs `seo.run`.

    Args:
        source (ConnectSeoDataKeySource):
        body (SeoDataKeyInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataAccount
    """

    return sync_detailed(
        source=source,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    source: ConnectSeoDataKeySource,
    *,
    client: AuthenticatedClient,
    body: SeoDataKeyInput,
) -> Response[Error | SeoDataAccount]:
    """Connect the site owner's own key for one SEO data source (stored in Vault).

     Checks the key with the vendor using a call the vendor does not charge for, then stores it in Vault
    (`secret/orgs/<org>/seo-connections/<id>`) — never in a column, a log or the WordPress database —
    and keeps only its last four characters. Replaces an earlier key for the same source in the
    organization (the old one is deleted from Vault), and every feed that used it moves to the new key
    and runs again. A key the vendor refuses is not stored (`422 refusal.seoData.keyRefused`); a real
    key with no units left is stored and its feeds wait. A refusal that came from the vendor carries
    `failure` (§57): `credential_problem` with the vendor's `keys_url` for a wrong or revoked key, or
    its `billing_url` when the account's plan or subscription does not include the API;
    `provider_outage` (with the vendor's `status_url` where it publishes one) when the vendor is down or
    asked us to slow down (`503 refusal.seoData.vendorUnavailable`). Zinn®'s own vendor keys are never
    used for this. Moz takes an API token, or an Access ID with a Secret Key. Each vendor's requests and
    answers are checked against its published API reference (Semrush, SE Ranking and Moz read
    2026-10-13). Needs `seo.run`.

    Args:
        source (ConnectSeoDataKeySource):
        body (SeoDataKeyInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataAccount]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source: ConnectSeoDataKeySource,
    *,
    client: AuthenticatedClient,
    body: SeoDataKeyInput,
) -> Error | SeoDataAccount | None:
    """Connect the site owner's own key for one SEO data source (stored in Vault).

     Checks the key with the vendor using a call the vendor does not charge for, then stores it in Vault
    (`secret/orgs/<org>/seo-connections/<id>`) — never in a column, a log or the WordPress database —
    and keeps only its last four characters. Replaces an earlier key for the same source in the
    organization (the old one is deleted from Vault), and every feed that used it moves to the new key
    and runs again. A key the vendor refuses is not stored (`422 refusal.seoData.keyRefused`); a real
    key with no units left is stored and its feeds wait. A refusal that came from the vendor carries
    `failure` (§57): `credential_problem` with the vendor's `keys_url` for a wrong or revoked key, or
    its `billing_url` when the account's plan or subscription does not include the API;
    `provider_outage` (with the vendor's `status_url` where it publishes one) when the vendor is down or
    asked us to slow down (`503 refusal.seoData.vendorUnavailable`). Zinn®'s own vendor keys are never
    used for this. Moz takes an API token, or an Access ID with a Secret Key. Each vendor's requests and
    answers are checked against its published API reference (Semrush, SE Ranking and Moz read
    2026-10-13). Needs `seo.run`.

    Args:
        source (ConnectSeoDataKeySource):
        body (SeoDataKeyInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataAccount
    """

    return (
        await asyncio_detailed(
            source=source,
            client=client,
            body=body,
        )
    ).parsed
