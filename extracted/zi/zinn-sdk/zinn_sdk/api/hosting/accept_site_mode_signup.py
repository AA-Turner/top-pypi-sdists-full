from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.site_mode_signup_intake import SiteModeSignupIntake
from ...models.site_mode_signup_intake_result import SiteModeSignupIntakeResult
from ...types import Response


def _get_kwargs(
    *,
    body: SiteModeSignupIntake,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/site-mode/signups",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> SiteModeSignupIntakeResult | None:
    if response.status_code == 200:
        response_200 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_201

    if response.status_code == 403:
        response_403 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = SiteModeSignupIntakeResult.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[SiteModeSignupIntakeResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModeSignupIntake,
    x_zinn_signature: str,
) -> Response[SiteModeSignupIntakeResult]:
    """Take one sign-up forwarded by a site's coming-soon page.

     Called by the site's own server, never by a browser: the page posts to the site, which refuses a
    form without the consent tick and forwards the rest with `X-Zinn-Signature` (HMAC-SHA256 of the raw
    body with the site's key). Stored only when the signature is good, `consent` is `true`, the site is
    in coming soon with the form on, and the visitor and site are under their rate limits. `201` stored,
    `200` already on the list.

    Args:
        x_zinn_signature (str):
        body (SiteModeSignupIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteModeSignupIntakeResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModeSignupIntake,
    x_zinn_signature: str,
) -> SiteModeSignupIntakeResult | None:
    """Take one sign-up forwarded by a site's coming-soon page.

     Called by the site's own server, never by a browser: the page posts to the site, which refuses a
    form without the consent tick and forwards the rest with `X-Zinn-Signature` (HMAC-SHA256 of the raw
    body with the site's key). Stored only when the signature is good, `consent` is `true`, the site is
    in coming soon with the form on, and the visitor and site are under their rate limits. `201` stored,
    `200` already on the list.

    Args:
        x_zinn_signature (str):
        body (SiteModeSignupIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteModeSignupIntakeResult
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModeSignupIntake,
    x_zinn_signature: str,
) -> Response[SiteModeSignupIntakeResult]:
    """Take one sign-up forwarded by a site's coming-soon page.

     Called by the site's own server, never by a browser: the page posts to the site, which refuses a
    form without the consent tick and forwards the rest with `X-Zinn-Signature` (HMAC-SHA256 of the raw
    body with the site's key). Stored only when the signature is good, `consent` is `true`, the site is
    in coming soon with the form on, and the visitor and site are under their rate limits. `201` stored,
    `200` already on the list.

    Args:
        x_zinn_signature (str):
        body (SiteModeSignupIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteModeSignupIntakeResult]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModeSignupIntake,
    x_zinn_signature: str,
) -> SiteModeSignupIntakeResult | None:
    """Take one sign-up forwarded by a site's coming-soon page.

     Called by the site's own server, never by a browser: the page posts to the site, which refuses a
    form without the consent tick and forwards the rest with `X-Zinn-Signature` (HMAC-SHA256 of the raw
    body with the site's key). Stored only when the signature is good, `consent` is `true`, the site is
    in coming soon with the form on, and the visitor and site are under their rate limits. `201` stored,
    `200` already on the list.

    Args:
        x_zinn_signature (str):
        body (SiteModeSignupIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteModeSignupIntakeResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
