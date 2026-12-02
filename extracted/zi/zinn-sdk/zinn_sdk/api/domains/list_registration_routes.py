from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registration_routes import RegistrationRoutes
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/routes",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrationRoutes | None:
    if response.status_code == 200:
        response_200 = RegistrationRoutes.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RegistrationRoutes]:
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
) -> Response[Error | RegistrationRoutes]:
    """The registrar routes this organisation can buy a domain through.

     Cloudflare Registrar is offered as **an additional, deliberately-chosen way to register a domain**,
    beside the organisation's existing registrar — not as a cheaper source the platform switches to
    silently.

    The reason the choice is the customer's is `locks_nameservers`. A Cloudflare registration cannot use
    external nameservers: the API exposes no way to set them, so the domain's DNS stays with Cloudflare
    for as long as we hold it. That is a constraint somebody has to accept knowingly, not one to
    discover the first time they try to point the domain elsewhere.

    Every flag is derived from the registrar driver's advertised capabilities, so a driver that gains or
    loses an endpoint moves this copy with it. Routes the organisation cannot use are returned with
    `available: false` and a reason rather than filtered out — a one-option list is indistinguishable
    from a list whose second option failed to load.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrationRoutes]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | RegistrationRoutes | None:
    """The registrar routes this organisation can buy a domain through.

     Cloudflare Registrar is offered as **an additional, deliberately-chosen way to register a domain**,
    beside the organisation's existing registrar — not as a cheaper source the platform switches to
    silently.

    The reason the choice is the customer's is `locks_nameservers`. A Cloudflare registration cannot use
    external nameservers: the API exposes no way to set them, so the domain's DNS stays with Cloudflare
    for as long as we hold it. That is a constraint somebody has to accept knowingly, not one to
    discover the first time they try to point the domain elsewhere.

    Every flag is derived from the registrar driver's advertised capabilities, so a driver that gains or
    loses an endpoint moves this copy with it. Routes the organisation cannot use are returned with
    `available: false` and a reason rather than filtered out — a one-option list is indistinguishable
    from a list whose second option failed to load.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrationRoutes
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | RegistrationRoutes]:
    """The registrar routes this organisation can buy a domain through.

     Cloudflare Registrar is offered as **an additional, deliberately-chosen way to register a domain**,
    beside the organisation's existing registrar — not as a cheaper source the platform switches to
    silently.

    The reason the choice is the customer's is `locks_nameservers`. A Cloudflare registration cannot use
    external nameservers: the API exposes no way to set them, so the domain's DNS stays with Cloudflare
    for as long as we hold it. That is a constraint somebody has to accept knowingly, not one to
    discover the first time they try to point the domain elsewhere.

    Every flag is derived from the registrar driver's advertised capabilities, so a driver that gains or
    loses an endpoint moves this copy with it. Routes the organisation cannot use are returned with
    `available: false` and a reason rather than filtered out — a one-option list is indistinguishable
    from a list whose second option failed to load.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrationRoutes]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | RegistrationRoutes | None:
    """The registrar routes this organisation can buy a domain through.

     Cloudflare Registrar is offered as **an additional, deliberately-chosen way to register a domain**,
    beside the organisation's existing registrar — not as a cheaper source the platform switches to
    silently.

    The reason the choice is the customer's is `locks_nameservers`. A Cloudflare registration cannot use
    external nameservers: the API exposes no way to set them, so the domain's DNS stays with Cloudflare
    for as long as we hold it. That is a constraint somebody has to accept knowingly, not one to
    discover the first time they try to point the domain elsewhere.

    Every flag is derived from the registrar driver's advertised capabilities, so a driver that gains or
    loses an endpoint moves this copy with it. Routes the organisation cannot use are returned with
    `available: false` and a reason rather than filtered out — a one-option list is indistinguishable
    from a list whose second option failed to load.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrationRoutes
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
