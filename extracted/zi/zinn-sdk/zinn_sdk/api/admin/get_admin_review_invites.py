from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_review_invites import AdminReviewInvites
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/review-invites",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminReviewInvites | Error | None:
    if response.status_code == 200:
        response_200 = AdminReviewInvites.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminReviewInvites | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminReviewInvites | Error]:
    """The Trustpilot review-invite switch, its blind-copy address and 30-day counts.

     Trustpilot's Automatic Feedback Service (docs/1031): a configured post-purchase customer mail
    (default the paid receipt and "your hosting is ready") is blind-copied to the account's
    `…@invite.trustpilot.com` address with a JSON block naming the customer and their language, and
    Trustpilot sends its own invitation. Never selective, never on a white-label mail or a reseller's
    own transport, never for our own organisations, never for a €0 trial receipt. Requires staff +
    `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInvites | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminReviewInvites | Error | None:
    """The Trustpilot review-invite switch, its blind-copy address and 30-day counts.

     Trustpilot's Automatic Feedback Service (docs/1031): a configured post-purchase customer mail
    (default the paid receipt and "your hosting is ready") is blind-copied to the account's
    `…@invite.trustpilot.com` address with a JSON block naming the customer and their language, and
    Trustpilot sends its own invitation. Never selective, never on a white-label mail or a reseller's
    own transport, never for our own organisations, never for a €0 trial receipt. Requires staff +
    `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInvites | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminReviewInvites | Error]:
    """The Trustpilot review-invite switch, its blind-copy address and 30-day counts.

     Trustpilot's Automatic Feedback Service (docs/1031): a configured post-purchase customer mail
    (default the paid receipt and "your hosting is ready") is blind-copied to the account's
    `…@invite.trustpilot.com` address with a JSON block naming the customer and their language, and
    Trustpilot sends its own invitation. Never selective, never on a white-label mail or a reseller's
    own transport, never for our own organisations, never for a €0 trial receipt. Requires staff +
    `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReviewInvites | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminReviewInvites | Error | None:
    """The Trustpilot review-invite switch, its blind-copy address and 30-day counts.

     Trustpilot's Automatic Feedback Service (docs/1031): a configured post-purchase customer mail
    (default the paid receipt and "your hosting is ready") is blind-copied to the account's
    `…@invite.trustpilot.com` address with a JSON block naming the customer and their language, and
    Trustpilot sends its own invitation. Never selective, never on a white-label mail or a reseller's
    own transport, never for our own organisations, never for a €0 trial receipt. Requires staff +
    `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReviewInvites | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
