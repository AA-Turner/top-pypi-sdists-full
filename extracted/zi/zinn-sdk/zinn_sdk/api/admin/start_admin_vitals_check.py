from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vitals_check import VitalsCheck
from ...models.vitals_check_request import VitalsCheckRequest
from ...types import Response


def _get_kwargs(
    *,
    body: VitalsCheckRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/vitals/checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VitalsCheck | None:
    if response.status_code == 202:
        response_202 = VitalsCheck.from_dict(response.json())

        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VitalsCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: VitalsCheckRequest,
) -> Response[Error | VitalsCheck]:
    """Measure any URL on demand (staff).

     The staff counterpart of `startSiteVitalsCheck`. Measures **any** URL, not only a page of a site the
    caller owns: staff legitimately need to check a customer's site before onboarding, a page named in a
    support ticket, or an address the platform does not host at all.

    **Audit-logged, always** (`observability.vitals.check`), including on a cache hit. A staff member
    measuring an arbitrary URL is a privileged action — it causes a fetch of a third-party address
    attributable to this platform — and CLAUDE.md 2.4 requires privileged actions to be attributable.
    The audit answers "who asked us to look at that address", which is a fact worth recording whether or
    not we already had the answer.

    **Requires `platform.observability.read`.**

    **A malformed URL is a `422` here, not the `404` the customer endpoint returns.** There is no
    ownership question on this surface, so there is nothing to conceal, and telling staff plainly that
    the address was unusable is more useful than a 404 they would read as a missing endpoint. A bare
    path is refused: a staff caller has no implied site for it to be relative to.

    **Staff are budgeted too.** The allowance is not there to police staff; it is there so that no
    caller — including a stuck admin screen or a looping support script — can drain the estate's shared
    PageSpeed quota. Staff checks are attributed to the platform's own organisation and spend its
    allowance, never a customer's.

    Args:
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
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
    body: VitalsCheckRequest,
) -> Error | VitalsCheck | None:
    """Measure any URL on demand (staff).

     The staff counterpart of `startSiteVitalsCheck`. Measures **any** URL, not only a page of a site the
    caller owns: staff legitimately need to check a customer's site before onboarding, a page named in a
    support ticket, or an address the platform does not host at all.

    **Audit-logged, always** (`observability.vitals.check`), including on a cache hit. A staff member
    measuring an arbitrary URL is a privileged action — it causes a fetch of a third-party address
    attributable to this platform — and CLAUDE.md 2.4 requires privileged actions to be attributable.
    The audit answers "who asked us to look at that address", which is a fact worth recording whether or
    not we already had the answer.

    **Requires `platform.observability.read`.**

    **A malformed URL is a `422` here, not the `404` the customer endpoint returns.** There is no
    ownership question on this surface, so there is nothing to conceal, and telling staff plainly that
    the address was unusable is more useful than a 404 they would read as a missing endpoint. A bare
    path is refused: a staff caller has no implied site for it to be relative to.

    **Staff are budgeted too.** The allowance is not there to police staff; it is there so that no
    caller — including a stuck admin screen or a looping support script — can drain the estate's shared
    PageSpeed quota. Staff checks are attributed to the platform's own organisation and spend its
    allowance, never a customer's.

    Args:
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: VitalsCheckRequest,
) -> Response[Error | VitalsCheck]:
    """Measure any URL on demand (staff).

     The staff counterpart of `startSiteVitalsCheck`. Measures **any** URL, not only a page of a site the
    caller owns: staff legitimately need to check a customer's site before onboarding, a page named in a
    support ticket, or an address the platform does not host at all.

    **Audit-logged, always** (`observability.vitals.check`), including on a cache hit. A staff member
    measuring an arbitrary URL is a privileged action — it causes a fetch of a third-party address
    attributable to this platform — and CLAUDE.md 2.4 requires privileged actions to be attributable.
    The audit answers "who asked us to look at that address", which is a fact worth recording whether or
    not we already had the answer.

    **Requires `platform.observability.read`.**

    **A malformed URL is a `422` here, not the `404` the customer endpoint returns.** There is no
    ownership question on this surface, so there is nothing to conceal, and telling staff plainly that
    the address was unusable is more useful than a 404 they would read as a missing endpoint. A bare
    path is refused: a staff caller has no implied site for it to be relative to.

    **Staff are budgeted too.** The allowance is not there to police staff; it is there so that no
    caller — including a stuck admin screen or a looping support script — can drain the estate's shared
    PageSpeed quota. Staff checks are attributed to the platform's own organisation and spend its
    allowance, never a customer's.

    Args:
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: VitalsCheckRequest,
) -> Error | VitalsCheck | None:
    """Measure any URL on demand (staff).

     The staff counterpart of `startSiteVitalsCheck`. Measures **any** URL, not only a page of a site the
    caller owns: staff legitimately need to check a customer's site before onboarding, a page named in a
    support ticket, or an address the platform does not host at all.

    **Audit-logged, always** (`observability.vitals.check`), including on a cache hit. A staff member
    measuring an arbitrary URL is a privileged action — it causes a fetch of a third-party address
    attributable to this platform — and CLAUDE.md 2.4 requires privileged actions to be attributable.
    The audit answers "who asked us to look at that address", which is a fact worth recording whether or
    not we already had the answer.

    **Requires `platform.observability.read`.**

    **A malformed URL is a `422` here, not the `404` the customer endpoint returns.** There is no
    ownership question on this surface, so there is nothing to conceal, and telling staff plainly that
    the address was unusable is more useful than a 404 they would read as a missing endpoint. A bare
    path is refused: a staff caller has no implied site for it to be relative to.

    **Staff are budgeted too.** The allowance is not there to police staff; it is there so that no
    caller — including a stuck admin screen or a looping support script — can drain the estate's shared
    PageSpeed quota. Staff checks are attributed to the platform's own organisation and spend its
    allowance, never a customer's.

    Args:
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
