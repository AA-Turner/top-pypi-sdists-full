from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_signup_email_check_list import AdminSignupEmailCheckList
from ...models.error import Error
from ...models.list_admin_signup_email_checks_decision import ListAdminSignupEmailChecksDecision
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    decision: ListAdminSignupEmailChecksDecision | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_decision: str | Unset = UNSET
    if not isinstance(decision, Unset):
        json_decision = decision.value

    params["decision"] = json_decision

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/signup-email-checks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSignupEmailCheckList | Error | None:
    if response.status_code == 200:
        response_200 = AdminSignupEmailCheckList.from_dict(response.json())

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
) -> Response[AdminSignupEmailCheckList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminSignupEmailChecksDecision | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminSignupEmailCheckList | Error]:
    """Sign-up e-mail gate decisions, newest first (staff).

     docs/1174. Every address the sign-up gate judged at registration, guest checkout and SEO Connect
    sign-up: `allowed`, `refused` (disposable, invalid, reserved domain, abuse or spam-trap) or `review`
    (the validator could not answer; the sign-up passed and the account gets a review signal). The
    e-mail is masked; the hash and IP are never returned. Requires `abuse.view`.

    Args:
        decision (ListAdminSignupEmailChecksDecision | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSignupEmailCheckList | Error]
    """

    kwargs = _get_kwargs(
        decision=decision,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminSignupEmailChecksDecision | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminSignupEmailCheckList | Error | None:
    """Sign-up e-mail gate decisions, newest first (staff).

     docs/1174. Every address the sign-up gate judged at registration, guest checkout and SEO Connect
    sign-up: `allowed`, `refused` (disposable, invalid, reserved domain, abuse or spam-trap) or `review`
    (the validator could not answer; the sign-up passed and the account gets a review signal). The
    e-mail is masked; the hash and IP are never returned. Requires `abuse.view`.

    Args:
        decision (ListAdminSignupEmailChecksDecision | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSignupEmailCheckList | Error
    """

    return sync_detailed(
        client=client,
        decision=decision,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminSignupEmailChecksDecision | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminSignupEmailCheckList | Error]:
    """Sign-up e-mail gate decisions, newest first (staff).

     docs/1174. Every address the sign-up gate judged at registration, guest checkout and SEO Connect
    sign-up: `allowed`, `refused` (disposable, invalid, reserved domain, abuse or spam-trap) or `review`
    (the validator could not answer; the sign-up passed and the account gets a review signal). The
    e-mail is masked; the hash and IP are never returned. Requires `abuse.view`.

    Args:
        decision (ListAdminSignupEmailChecksDecision | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSignupEmailCheckList | Error]
    """

    kwargs = _get_kwargs(
        decision=decision,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    decision: ListAdminSignupEmailChecksDecision | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminSignupEmailCheckList | Error | None:
    """Sign-up e-mail gate decisions, newest first (staff).

     docs/1174. Every address the sign-up gate judged at registration, guest checkout and SEO Connect
    sign-up: `allowed`, `refused` (disposable, invalid, reserved domain, abuse or spam-trap) or `review`
    (the validator could not answer; the sign-up passed and the account gets a review signal). The
    e-mail is masked; the hash and IP are never returned. Requires `abuse.view`.

    Args:
        decision (ListAdminSignupEmailChecksDecision | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSignupEmailCheckList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            decision=decision,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
