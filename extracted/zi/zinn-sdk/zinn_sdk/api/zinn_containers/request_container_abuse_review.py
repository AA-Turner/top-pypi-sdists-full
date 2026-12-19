from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_abuse_state import ContainerAbuseState
from ...models.error import Error
from ...models.request_container_abuse_review_body import RequestContainerAbuseReviewBody
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: RequestContainerAbuseReviewBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/abuse-review".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerAbuseState | Error | None:
    if response.status_code == 200:
        response_200 = ContainerAbuseState.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerAbuseState | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestContainerAbuseReviewBody,
) -> Response[ContainerAbuseState | Error]:
    """Ask staff to review an app stopped by the abuse checks.

     Gated on `hosting.deploy.manage`. Audit-logged. The request never restores the app on its own: only
    a staff CLEAR does. `409 not_held` when the app is not held.

    Args:
        app_id (UUID):
        body (RequestContainerAbuseReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAbuseState | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestContainerAbuseReviewBody,
) -> ContainerAbuseState | Error | None:
    """Ask staff to review an app stopped by the abuse checks.

     Gated on `hosting.deploy.manage`. Audit-logged. The request never restores the app on its own: only
    a staff CLEAR does. `409 not_held` when the app is not held.

    Args:
        app_id (UUID):
        body (RequestContainerAbuseReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAbuseState | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestContainerAbuseReviewBody,
) -> Response[ContainerAbuseState | Error]:
    """Ask staff to review an app stopped by the abuse checks.

     Gated on `hosting.deploy.manage`. Audit-logged. The request never restores the app on its own: only
    a staff CLEAR does. `409 not_held` when the app is not held.

    Args:
        app_id (UUID):
        body (RequestContainerAbuseReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerAbuseState | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RequestContainerAbuseReviewBody,
) -> ContainerAbuseState | Error | None:
    """Ask staff to review an app stopped by the abuse checks.

     Gated on `hosting.deploy.manage`. Audit-logged. The request never restores the app on its own: only
    a staff CLEAR does. `409 not_held` when the app is not held.

    Args:
        app_id (UUID):
        body (RequestContainerAbuseReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerAbuseState | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
