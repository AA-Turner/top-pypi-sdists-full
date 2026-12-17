from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_public_email_fix_body import StartPublicEmailFixBody
from ...models.start_public_email_fix_response_202 import StartPublicEmailFixResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: StartPublicEmailFixBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-fix/start",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartPublicEmailFixResponse202 | None:
    if response.status_code == 202:
        response_202 = StartPublicEmailFixResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Error | StartPublicEmailFixResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartPublicEmailFixBody,
) -> Response[Error | StartPublicEmailFixResponse202]:
    """Fix my email without signing in — mail a code to the new address.

     EMAILBOUNCE part 5b (owner plan 2026-12-15). The "Fix my email" form linked from the sign-in page
    for someone whose login address no longer takes mail. A 6-digit code goes to the new address; the
    answer is the same whether or not the old address has an account. The AI support desk moves the
    address automatically at the confirm step only when one account has the old address, it hard-
    bounces, the named site belongs to that account and the account is not staff or locked; anything
    else is filed for a person.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (300/hour) budget, a honeypot (`website`,
    answered `202` with an empty ticket), Cloudflare Turnstile, and at most 3 starts per old address per
    day.

    Args:
        body (StartPublicEmailFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartPublicEmailFixResponse202]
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
    body: StartPublicEmailFixBody,
) -> Error | StartPublicEmailFixResponse202 | None:
    """Fix my email without signing in — mail a code to the new address.

     EMAILBOUNCE part 5b (owner plan 2026-12-15). The "Fix my email" form linked from the sign-in page
    for someone whose login address no longer takes mail. A 6-digit code goes to the new address; the
    answer is the same whether or not the old address has an account. The AI support desk moves the
    address automatically at the confirm step only when one account has the old address, it hard-
    bounces, the named site belongs to that account and the account is not staff or locked; anything
    else is filed for a person.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (300/hour) budget, a honeypot (`website`,
    answered `202` with an empty ticket), Cloudflare Turnstile, and at most 3 starts per old address per
    day.

    Args:
        body (StartPublicEmailFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartPublicEmailFixResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StartPublicEmailFixBody,
) -> Response[Error | StartPublicEmailFixResponse202]:
    """Fix my email without signing in — mail a code to the new address.

     EMAILBOUNCE part 5b (owner plan 2026-12-15). The "Fix my email" form linked from the sign-in page
    for someone whose login address no longer takes mail. A 6-digit code goes to the new address; the
    answer is the same whether or not the old address has an account. The AI support desk moves the
    address automatically at the confirm step only when one account has the old address, it hard-
    bounces, the named site belongs to that account and the account is not staff or locked; anything
    else is filed for a person.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (300/hour) budget, a honeypot (`website`,
    answered `202` with an empty ticket), Cloudflare Turnstile, and at most 3 starts per old address per
    day.

    Args:
        body (StartPublicEmailFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartPublicEmailFixResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StartPublicEmailFixBody,
) -> Error | StartPublicEmailFixResponse202 | None:
    """Fix my email without signing in — mail a code to the new address.

     EMAILBOUNCE part 5b (owner plan 2026-12-15). The "Fix my email" form linked from the sign-in page
    for someone whose login address no longer takes mail. A 6-digit code goes to the new address; the
    answer is the same whether or not the old address has an account. The AI support desk moves the
    address automatically at the confirm step only when one account has the old address, it hard-
    bounces, the named site belongs to that account and the account is not staff or locked; anything
    else is filed for a person.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (300/hour) budget, a honeypot (`website`,
    answered `202` with an empty ticket), Cloudflare Turnstile, and at most 3 starts per old address per
    day.

    Args:
        body (StartPublicEmailFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartPublicEmailFixResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
