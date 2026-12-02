from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_dunning_policies_response_200 import ListDunningPoliciesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/dunning/policies",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDunningPoliciesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDunningPoliciesResponse200.from_dict(response.json())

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
) -> Response[Error | ListDunningPoliciesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListDunningPoliciesResponse200]:
    """The dunning ladders, with the version new runs will climb (staff).

     Every named dunning ladder and its **active** version's rungs. Requires staff +
    `billing.entitlement.manage` — the same key as assigning a plan or granting credit, because
    publishing a ladder decides when a paying customer is chased and suspended.

    The ladder has been data since #643, but the only way to change it was
    `dunning.publish_version(...)` from a shell on a production pod — so "give people 21 days, not 14",
    a commercial decision, needed an engineer.

    **Zinn®'s own ladders only** (`owner_org_id IS NULL`). A code is unique per owner, so a reseller may
    own a ladder with the same code; resellers manage theirs at `/v1/reseller/dunning`, and this surface
    never lists, reads or publishes them (D91440).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDunningPoliciesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListDunningPoliciesResponse200 | None:
    """The dunning ladders, with the version new runs will climb (staff).

     Every named dunning ladder and its **active** version's rungs. Requires staff +
    `billing.entitlement.manage` — the same key as assigning a plan or granting credit, because
    publishing a ladder decides when a paying customer is chased and suspended.

    The ladder has been data since #643, but the only way to change it was
    `dunning.publish_version(...)` from a shell on a production pod — so "give people 21 days, not 14",
    a commercial decision, needed an engineer.

    **Zinn®'s own ladders only** (`owner_org_id IS NULL`). A code is unique per owner, so a reseller may
    own a ladder with the same code; resellers manage theirs at `/v1/reseller/dunning`, and this surface
    never lists, reads or publishes them (D91440).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDunningPoliciesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListDunningPoliciesResponse200]:
    """The dunning ladders, with the version new runs will climb (staff).

     Every named dunning ladder and its **active** version's rungs. Requires staff +
    `billing.entitlement.manage` — the same key as assigning a plan or granting credit, because
    publishing a ladder decides when a paying customer is chased and suspended.

    The ladder has been data since #643, but the only way to change it was
    `dunning.publish_version(...)` from a shell on a production pod — so "give people 21 days, not 14",
    a commercial decision, needed an engineer.

    **Zinn®'s own ladders only** (`owner_org_id IS NULL`). A code is unique per owner, so a reseller may
    own a ladder with the same code; resellers manage theirs at `/v1/reseller/dunning`, and this surface
    never lists, reads or publishes them (D91440).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDunningPoliciesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListDunningPoliciesResponse200 | None:
    """The dunning ladders, with the version new runs will climb (staff).

     Every named dunning ladder and its **active** version's rungs. Requires staff +
    `billing.entitlement.manage` — the same key as assigning a plan or granting credit, because
    publishing a ladder decides when a paying customer is chased and suspended.

    The ladder has been data since #643, but the only way to change it was
    `dunning.publish_version(...)` from a shell on a production pod — so "give people 21 days, not 14",
    a commercial decision, needed an engineer.

    **Zinn®'s own ladders only** (`owner_org_id IS NULL`). A code is unique per owner, so a reseller may
    own a ladder with the same code; resellers manage theirs at `/v1/reseller/dunning`, and this surface
    never lists, reads or publishes them (D91440).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDunningPoliciesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
