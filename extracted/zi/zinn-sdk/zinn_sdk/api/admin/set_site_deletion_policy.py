from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_deletion_policy_body import SetSiteDeletionPolicyBody
from ...models.site_deletion_policy import SiteDeletionPolicy
from ...types import Response


def _get_kwargs(
    *,
    body: SetSiteDeletionPolicyBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/site-deletion-policy",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDeletionPolicy | None:
    if response.status_code == 200:
        response_200 = SiteDeletionPolicy.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteDeletionPolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteDeletionPolicyBody,
) -> Response[Error | SiteDeletionPolicy]:
    """Change the site-deletion grace period.

     Takes effect on the **next** deletion request. A site already scheduled keeps the date it was
    promised — `scheduled_for` is a stored column precisely so a countdown a customer has been shown
    cannot move under them.

    ⛔ **Bounded 1..30 and it cannot be switched off.** The serializer refuses a value outside that
    range, the database has a check constraint saying the same, and the teardown clamps whatever it
    reads. Only a property of the *site* — internal, or never provisioned — skips the grace period, and
    no setting can grant that.

    Requires staff `fleet.manage`.

    Args:
        body (SetSiteDeletionPolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletionPolicy]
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
    body: SetSiteDeletionPolicyBody,
) -> Error | SiteDeletionPolicy | None:
    """Change the site-deletion grace period.

     Takes effect on the **next** deletion request. A site already scheduled keeps the date it was
    promised — `scheduled_for` is a stored column precisely so a countdown a customer has been shown
    cannot move under them.

    ⛔ **Bounded 1..30 and it cannot be switched off.** The serializer refuses a value outside that
    range, the database has a check constraint saying the same, and the teardown clamps whatever it
    reads. Only a property of the *site* — internal, or never provisioned — skips the grace period, and
    no setting can grant that.

    Requires staff `fleet.manage`.

    Args:
        body (SetSiteDeletionPolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletionPolicy
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteDeletionPolicyBody,
) -> Response[Error | SiteDeletionPolicy]:
    """Change the site-deletion grace period.

     Takes effect on the **next** deletion request. A site already scheduled keeps the date it was
    promised — `scheduled_for` is a stored column precisely so a countdown a customer has been shown
    cannot move under them.

    ⛔ **Bounded 1..30 and it cannot be switched off.** The serializer refuses a value outside that
    range, the database has a check constraint saying the same, and the teardown clamps whatever it
    reads. Only a property of the *site* — internal, or never provisioned — skips the grace period, and
    no setting can grant that.

    Requires staff `fleet.manage`.

    Args:
        body (SetSiteDeletionPolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletionPolicy]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteDeletionPolicyBody,
) -> Error | SiteDeletionPolicy | None:
    """Change the site-deletion grace period.

     Takes effect on the **next** deletion request. A site already scheduled keeps the date it was
    promised — `scheduled_for` is a stored column precisely so a countdown a customer has been shown
    cannot move under them.

    ⛔ **Bounded 1..30 and it cannot be switched off.** The serializer refuses a value outside that
    range, the database has a check constraint saying the same, and the teardown clamps whatever it
    reads. Only a property of the *site* — internal, or never provisioned — skips the grace period, and
    no setting can grant that.

    Requires staff `fleet.manage`.

    Args:
        body (SetSiteDeletionPolicyBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletionPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
