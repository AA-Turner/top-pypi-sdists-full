from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_post_site_held import GuestPostSiteHeld
from ...models.review_admin_guest_post_site_body import ReviewAdminGuestPostSiteBody
from ...types import Response


def _get_kwargs(
    site_uid: str,
    *,
    body: ReviewAdminGuestPostSiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/guest-post-sites/{site_uid}/review".format(
            site_uid=quote(str(site_uid), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostSiteHeld | None:
    if response.status_code == 200:
        response_200 = GuestPostSiteHeld.from_dict(response.json())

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
) -> Response[Error | GuestPostSiteHeld]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewAdminGuestPostSiteBody,
) -> Response[Error | GuestPostSiteHeld]:
    """Staff release a held guest-post site, or hold any site (staff).

     P5-130. `released` shows a row the rule holds; `held` hides any row. The decision is ours: the
    hourly feed sync recomputes the rule but never overwrites it. Audit-logged
    (`marketplace.guest_post_review`). Requires staff + `marketplace.manage`.

    Args:
        site_uid (str):
        body (ReviewAdminGuestPostSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostSiteHeld]
    """

    kwargs = _get_kwargs(
        site_uid=site_uid,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewAdminGuestPostSiteBody,
) -> Error | GuestPostSiteHeld | None:
    """Staff release a held guest-post site, or hold any site (staff).

     P5-130. `released` shows a row the rule holds; `held` hides any row. The decision is ours: the
    hourly feed sync recomputes the rule but never overwrites it. Audit-logged
    (`marketplace.guest_post_review`). Requires staff + `marketplace.manage`.

    Args:
        site_uid (str):
        body (ReviewAdminGuestPostSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostSiteHeld
    """

    return sync_detailed(
        site_uid=site_uid,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewAdminGuestPostSiteBody,
) -> Response[Error | GuestPostSiteHeld]:
    """Staff release a held guest-post site, or hold any site (staff).

     P5-130. `released` shows a row the rule holds; `held` hides any row. The decision is ours: the
    hourly feed sync recomputes the rule but never overwrites it. Audit-logged
    (`marketplace.guest_post_review`). Requires staff + `marketplace.manage`.

    Args:
        site_uid (str):
        body (ReviewAdminGuestPostSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostSiteHeld]
    """

    kwargs = _get_kwargs(
        site_uid=site_uid,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: ReviewAdminGuestPostSiteBody,
) -> Error | GuestPostSiteHeld | None:
    """Staff release a held guest-post site, or hold any site (staff).

     P5-130. `released` shows a row the rule holds; `held` hides any row. The decision is ours: the
    hourly feed sync recomputes the rule but never overwrites it. Audit-logged
    (`marketplace.guest_post_review`). Requires staff + `marketplace.manage`.

    Args:
        site_uid (str):
        body (ReviewAdminGuestPostSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostSiteHeld
    """

    return (
        await asyncio_detailed(
            site_uid=site_uid,
            client=client,
            body=body,
        )
    ).parsed
