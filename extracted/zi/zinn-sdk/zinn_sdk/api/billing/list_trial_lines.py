from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.line_trial_list import LineTrialList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/trials/lines",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LineTrialList | None:
    if response.status_code == 200:
        response_200 = LineTrialList.from_dict(response.json())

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
) -> Response[Error | LineTrialList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LineTrialList]:
    """Every hosting line's free trial, and this organization's state on each.

     s1014 L58. ⚖️ Owner 2026-10-16: *"make it CLEAR in the app: 'Try (product) free for 14 days' on
    every line the account has not trialled; trial status + switch option visible"*. One answer for the
    dashboard's per-line cards, the assistants and the cross-sell sequence
    (`engine.billing.trials.trial_lines_for_org`). Lines whose trial has no plan on sale are not listed.
    ⛔ The cross-account abuse guard is NOT applied here — a person who trialled a line on another
    account learns it when they start. X1214: our `reseller` line is not listed for a reseller's client
    (a sub-reseller and a direct customer still see it), and starting that trial is refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LineTrialList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | LineTrialList | None:
    """Every hosting line's free trial, and this organization's state on each.

     s1014 L58. ⚖️ Owner 2026-10-16: *"make it CLEAR in the app: 'Try (product) free for 14 days' on
    every line the account has not trialled; trial status + switch option visible"*. One answer for the
    dashboard's per-line cards, the assistants and the cross-sell sequence
    (`engine.billing.trials.trial_lines_for_org`). Lines whose trial has no plan on sale are not listed.
    ⛔ The cross-account abuse guard is NOT applied here — a person who trialled a line on another
    account learns it when they start. X1214: our `reseller` line is not listed for a reseller's client
    (a sub-reseller and a direct customer still see it), and starting that trial is refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LineTrialList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LineTrialList]:
    """Every hosting line's free trial, and this organization's state on each.

     s1014 L58. ⚖️ Owner 2026-10-16: *"make it CLEAR in the app: 'Try (product) free for 14 days' on
    every line the account has not trialled; trial status + switch option visible"*. One answer for the
    dashboard's per-line cards, the assistants and the cross-sell sequence
    (`engine.billing.trials.trial_lines_for_org`). Lines whose trial has no plan on sale are not listed.
    ⛔ The cross-account abuse guard is NOT applied here — a person who trialled a line on another
    account learns it when they start. X1214: our `reseller` line is not listed for a reseller's client
    (a sub-reseller and a direct customer still see it), and starting that trial is refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LineTrialList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | LineTrialList | None:
    """Every hosting line's free trial, and this organization's state on each.

     s1014 L58. ⚖️ Owner 2026-10-16: *"make it CLEAR in the app: 'Try (product) free for 14 days' on
    every line the account has not trialled; trial status + switch option visible"*. One answer for the
    dashboard's per-line cards, the assistants and the cross-sell sequence
    (`engine.billing.trials.trial_lines_for_org`). Lines whose trial has no plan on sale are not listed.
    ⛔ The cross-account abuse guard is NOT applied here — a person who trialled a line on another
    account learns it when they start. X1214: our `reseller` line is not listed for a reseller's client
    (a sub-reseller and a direct customer still see it), and starting that trial is refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LineTrialList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
