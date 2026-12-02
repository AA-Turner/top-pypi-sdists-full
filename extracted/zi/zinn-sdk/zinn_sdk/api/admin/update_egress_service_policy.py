from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.egress_service_policy import EgressServicePolicy
from ...models.egress_service_policy_update import EgressServicePolicyUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    service: str,
    *,
    body: EgressServicePolicyUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/egress/services/{service}".format(
            service=quote(str(service), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EgressServicePolicy | Error | None:
    if response.status_code == 200:
        response_200 = EgressServicePolicy.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EgressServicePolicy | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    service: str,
    *,
    client: AuthenticatedClient | Client,
    body: EgressServicePolicyUpdate,
) -> Response[EgressServicePolicy | Error]:
    """Set a service's outbound rate limit live (staff, audit-logged).

     Upserts the per-service policy. `rate_limit_per_min: 0` means no cap. Requires staff +
    `platform.egress.manage`. A vendor that allow-lists our source address (Namecheap, NameSilo, Plesk
    SSO, Openprovider) may only be pinned to a proxy with `owned: true`; pinning one to any other proxy
    is refused with 409 (`refusal.egress.pinRequiresOwnedAddress`).

    Args:
        service (str):
        body (EgressServicePolicyUpdate): Upserts the policy row for one service.
            `route_through_proxy` is REQUIRED and has no default, unlike every other field here: a
            partial body must never be able to change a service's egress routing as a side effect of
            editing its rate limit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressServicePolicy | Error]
    """

    kwargs = _get_kwargs(
        service=service,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    service: str,
    *,
    client: AuthenticatedClient | Client,
    body: EgressServicePolicyUpdate,
) -> EgressServicePolicy | Error | None:
    """Set a service's outbound rate limit live (staff, audit-logged).

     Upserts the per-service policy. `rate_limit_per_min: 0` means no cap. Requires staff +
    `platform.egress.manage`. A vendor that allow-lists our source address (Namecheap, NameSilo, Plesk
    SSO, Openprovider) may only be pinned to a proxy with `owned: true`; pinning one to any other proxy
    is refused with 409 (`refusal.egress.pinRequiresOwnedAddress`).

    Args:
        service (str):
        body (EgressServicePolicyUpdate): Upserts the policy row for one service.
            `route_through_proxy` is REQUIRED and has no default, unlike every other field here: a
            partial body must never be able to change a service's egress routing as a side effect of
            editing its rate limit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressServicePolicy | Error
    """

    return sync_detailed(
        service=service,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    service: str,
    *,
    client: AuthenticatedClient | Client,
    body: EgressServicePolicyUpdate,
) -> Response[EgressServicePolicy | Error]:
    """Set a service's outbound rate limit live (staff, audit-logged).

     Upserts the per-service policy. `rate_limit_per_min: 0` means no cap. Requires staff +
    `platform.egress.manage`. A vendor that allow-lists our source address (Namecheap, NameSilo, Plesk
    SSO, Openprovider) may only be pinned to a proxy with `owned: true`; pinning one to any other proxy
    is refused with 409 (`refusal.egress.pinRequiresOwnedAddress`).

    Args:
        service (str):
        body (EgressServicePolicyUpdate): Upserts the policy row for one service.
            `route_through_proxy` is REQUIRED and has no default, unlike every other field here: a
            partial body must never be able to change a service's egress routing as a side effect of
            editing its rate limit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EgressServicePolicy | Error]
    """

    kwargs = _get_kwargs(
        service=service,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    service: str,
    *,
    client: AuthenticatedClient | Client,
    body: EgressServicePolicyUpdate,
) -> EgressServicePolicy | Error | None:
    """Set a service's outbound rate limit live (staff, audit-logged).

     Upserts the per-service policy. `rate_limit_per_min: 0` means no cap. Requires staff +
    `platform.egress.manage`. A vendor that allow-lists our source address (Namecheap, NameSilo, Plesk
    SSO, Openprovider) may only be pinned to a proxy with `owned: true`; pinning one to any other proxy
    is refused with 409 (`refusal.egress.pinRequiresOwnedAddress`).

    Args:
        service (str):
        body (EgressServicePolicyUpdate): Upserts the policy row for one service.
            `route_through_proxy` is REQUIRED and has no default, unlike every other field here: a
            partial body must never be able to change a service's egress routing as a side effect of
            editing its rate limit.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EgressServicePolicy | Error
    """

    return (
        await asyncio_detailed(
            service=service,
            client=client,
            body=body,
        )
    ).parsed
