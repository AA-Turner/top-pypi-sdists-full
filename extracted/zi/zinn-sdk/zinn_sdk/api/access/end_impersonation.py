from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.end_impersonation_response_200 import EndImpersonationResponse200
from ...models.error import Error
from ...models.impersonation_exit_request import ImpersonationExitRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ImpersonationExitRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/access/impersonation/end",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EndImpersonationResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = EndImpersonationResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[EndImpersonationResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationExitRequest | Unset = UNSET,
) -> Response[EndImpersonationResponse200 | Error]:
    """Exit the current impersonation session (revoke).

     Ends the calling impersonation session. Marking the grant ended **is** the revocation: the
    authenticator re-reads the row on every request, so the token stops working on the very next call
    rather than when it happens to expire. Audit-logged with the real staff actor. Returns 409 if the
    caller is not in an impersonation session.

    Args:
        body (ImpersonationExitRequest | Unset): Body for ending an impersonation session.
            Deliberately empty in practice — `refresh_token` is retained, optional and ignored so a
            dashboard build from before the Zinn-owned grant does not get a 400 on the one control
            that gets a staff member OUT of a customer's account.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EndImpersonationResponse200 | Error]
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
    client: AuthenticatedClient | Client,
    body: ImpersonationExitRequest | Unset = UNSET,
) -> EndImpersonationResponse200 | Error | None:
    """Exit the current impersonation session (revoke).

     Ends the calling impersonation session. Marking the grant ended **is** the revocation: the
    authenticator re-reads the row on every request, so the token stops working on the very next call
    rather than when it happens to expire. Audit-logged with the real staff actor. Returns 409 if the
    caller is not in an impersonation session.

    Args:
        body (ImpersonationExitRequest | Unset): Body for ending an impersonation session.
            Deliberately empty in practice — `refresh_token` is retained, optional and ignored so a
            dashboard build from before the Zinn-owned grant does not get a 400 on the one control
            that gets a staff member OUT of a customer's account.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EndImpersonationResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationExitRequest | Unset = UNSET,
) -> Response[EndImpersonationResponse200 | Error]:
    """Exit the current impersonation session (revoke).

     Ends the calling impersonation session. Marking the grant ended **is** the revocation: the
    authenticator re-reads the row on every request, so the token stops working on the very next call
    rather than when it happens to expire. Audit-logged with the real staff actor. Returns 409 if the
    caller is not in an impersonation session.

    Args:
        body (ImpersonationExitRequest | Unset): Body for ending an impersonation session.
            Deliberately empty in practice — `refresh_token` is retained, optional and ignored so a
            dashboard build from before the Zinn-owned grant does not get a 400 on the one control
            that gets a staff member OUT of a customer's account.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EndImpersonationResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ImpersonationExitRequest | Unset = UNSET,
) -> EndImpersonationResponse200 | Error | None:
    """Exit the current impersonation session (revoke).

     Ends the calling impersonation session. Marking the grant ended **is** the revocation: the
    authenticator re-reads the row on every request, so the token stops working on the very next call
    rather than when it happens to expire. Audit-logged with the real staff actor. Returns 409 if the
    caller is not in an impersonation session.

    Args:
        body (ImpersonationExitRequest | Unset): Body for ending an impersonation session.
            Deliberately empty in practice — `refresh_token` is retained, optional and ignored so a
            dashboard build from before the Zinn-owned grant does not get a 400 on the one control
            that gets a staff member OUT of a customer's account.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EndImpersonationResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
