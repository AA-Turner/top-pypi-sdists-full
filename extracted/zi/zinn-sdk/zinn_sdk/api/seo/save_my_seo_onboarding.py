from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.my_seo_onboarding import MySeoOnboarding
from ...models.my_seo_onboarding_input import MySeoOnboardingInput
from ...types import Response


def _get_kwargs(
    engagement_id: UUID,
    *,
    body: MySeoOnboardingInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo/engagements/{engagement_id}/onboarding".format(
            engagement_id=quote(str(engagement_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MySeoOnboarding | None:
    if response.status_code == 200:
        response_200 = MySeoOnboarding.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MySeoOnboarding]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MySeoOnboardingInput,
) -> Response[Error | MySeoOnboarding]:
    """Save your SEO services onboarding answers, or finish onboarding.

     Needs `sites.seo.manage` in the org the engagement is linked to. Partial: only the fields sent
    change. Each keyword needs the page it should rank for; the keywords must fit the package's keyword
    count and points (a keyword not scored yet counts as a slot, not points). `complete: true` finishes
    onboarding and stops the reminder e-mails; it needs the website and at least one keyword. Refusals
    are `refusal.seoOnboarding.*`.

    Args:
        engagement_id (UUID):
        body (MySeoOnboardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MySeoOnboarding]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MySeoOnboardingInput,
) -> Error | MySeoOnboarding | None:
    """Save your SEO services onboarding answers, or finish onboarding.

     Needs `sites.seo.manage` in the org the engagement is linked to. Partial: only the fields sent
    change. Each keyword needs the page it should rank for; the keywords must fit the package's keyword
    count and points (a keyword not scored yet counts as a slot, not points). `complete: true` finishes
    onboarding and stops the reminder e-mails; it needs the website and at least one keyword. Refusals
    are `refusal.seoOnboarding.*`.

    Args:
        engagement_id (UUID):
        body (MySeoOnboardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MySeoOnboarding
    """

    return sync_detailed(
        engagement_id=engagement_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MySeoOnboardingInput,
) -> Response[Error | MySeoOnboarding]:
    """Save your SEO services onboarding answers, or finish onboarding.

     Needs `sites.seo.manage` in the org the engagement is linked to. Partial: only the fields sent
    change. Each keyword needs the page it should rank for; the keywords must fit the package's keyword
    count and points (a keyword not scored yet counts as a slot, not points). `complete: true` finishes
    onboarding and stops the reminder e-mails; it needs the website and at least one keyword. Refusals
    are `refusal.seoOnboarding.*`.

    Args:
        engagement_id (UUID):
        body (MySeoOnboardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MySeoOnboarding]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MySeoOnboardingInput,
) -> Error | MySeoOnboarding | None:
    """Save your SEO services onboarding answers, or finish onboarding.

     Needs `sites.seo.manage` in the org the engagement is linked to. Partial: only the fields sent
    change. Each keyword needs the page it should rank for; the keywords must fit the package's keyword
    count and points (a keyword not scored yet counts as a slot, not points). `complete: true` finishes
    onboarding and stops the reminder e-mails; it needs the website and at least one keyword. Refusals
    are `refusal.seoOnboarding.*`.

    Args:
        engagement_id (UUID):
        body (MySeoOnboardingInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MySeoOnboarding
    """

    return (
        await asyncio_detailed(
            engagement_id=engagement_id,
            client=client,
            body=body,
        )
    ).parsed
