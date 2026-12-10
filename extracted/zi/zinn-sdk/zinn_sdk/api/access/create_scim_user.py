from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.scim_error import ScimError
from ...models.scim_user import ScimUser
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: ScimUser | ScimUser | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/scim/v2/Users",
    }

    if isinstance(body, ScimUser):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/scim+json"
    if isinstance(body, ScimUser):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ScimError | ScimUser | None:
    if response.status_code == 201:
        response_201 = ScimUser.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = ScimError.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ScimError.from_dict(response.json())

        return response_401

    if response.status_code == 409:
        response_409 = ScimError.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ScimError | ScimUser]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: ScimUser | ScimUser | Unset = UNSET,
) -> Response[Error | ScimError | ScimUser]:
    """Provision a person.

     ⛔ `userName` must be a work e-mail on a domain the org VERIFIED (DAY-1022); anything else is a 400
    `invalidValue`, so one org can never provision another org's people. An existing account with that
    address becomes a `read_only` member at once (audit `org.member.scim_provisioned`, actor
    `system:scim`); a person with no account yet joins at their first sign-in through the company
    provider (DAY-1023). 409 `uniqueness` when the address is already provisioned.

    Args:
        body (ScimUser):
        body (ScimUser):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScimError | ScimUser]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: ScimUser | ScimUser | Unset = UNSET,
) -> Error | ScimError | ScimUser | None:
    """Provision a person.

     ⛔ `userName` must be a work e-mail on a domain the org VERIFIED (DAY-1022); anything else is a 400
    `invalidValue`, so one org can never provision another org's people. An existing account with that
    address becomes a `read_only` member at once (audit `org.member.scim_provisioned`, actor
    `system:scim`); a person with no account yet joins at their first sign-in through the company
    provider (DAY-1023). 409 `uniqueness` when the address is already provisioned.

    Args:
        body (ScimUser):
        body (ScimUser):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScimError | ScimUser
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: ScimUser | ScimUser | Unset = UNSET,
) -> Response[Error | ScimError | ScimUser]:
    """Provision a person.

     ⛔ `userName` must be a work e-mail on a domain the org VERIFIED (DAY-1022); anything else is a 400
    `invalidValue`, so one org can never provision another org's people. An existing account with that
    address becomes a `read_only` member at once (audit `org.member.scim_provisioned`, actor
    `system:scim`); a person with no account yet joins at their first sign-in through the company
    provider (DAY-1023). 409 `uniqueness` when the address is already provisioned.

    Args:
        body (ScimUser):
        body (ScimUser):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScimError | ScimUser]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: ScimUser | ScimUser | Unset = UNSET,
) -> Error | ScimError | ScimUser | None:
    """Provision a person.

     ⛔ `userName` must be a work e-mail on a domain the org VERIFIED (DAY-1022); anything else is a 400
    `invalidValue`, so one org can never provision another org's people. An existing account with that
    address becomes a `read_only` member at once (audit `org.member.scim_provisioned`, actor
    `system:scim`); a person with no account yet joins at their first sign-in through the company
    provider (DAY-1023). 409 `uniqueness` when the address is already provisioned.

    Args:
        body (ScimUser):
        body (ScimUser):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScimError | ScimUser
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
