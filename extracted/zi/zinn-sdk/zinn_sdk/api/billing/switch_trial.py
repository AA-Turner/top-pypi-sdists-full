from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial import Trial
from ...models.trial_switch import TrialSwitch
from ...types import Response


def _get_kwargs(
    trial_id: UUID,
    *,
    body: TrialSwitch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/trials/{trial_id}/switch".format(
            trial_id=quote(str(trial_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Trial | None:
    if response.status_code == 200:
        response_200 = Trial.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Trial]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TrialSwitch,
) -> Response[Error | Trial]:
    """Switch a running free trial to another product, keeping its end date.

     s1014 L58. ⚖️ Owner 2026-10-16: *"within the first 3 days a trial can be switched to a different
    product keeping the remaining days"*. Allowed once per trial, in its first three days, to a product
    this account never trialled and has no plan on. The product it leaves counts as trialled (it cannot
    be trialled again). Refused while the trial has a live site (`refusal.trial.switch.liveSite`) —
    remove the site, then switch. The new trial does not carry an auto-convert consent. Each refusal
    names its reason as `refusal.trial.switch.<code>`. X1214: a reseller's client may not switch onto
    our `reseller` line (a sub-reseller and a direct customer may), refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        trial_id (UUID):
        body (TrialSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
    """

    kwargs = _get_kwargs(
        trial_id=trial_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TrialSwitch,
) -> Error | Trial | None:
    """Switch a running free trial to another product, keeping its end date.

     s1014 L58. ⚖️ Owner 2026-10-16: *"within the first 3 days a trial can be switched to a different
    product keeping the remaining days"*. Allowed once per trial, in its first three days, to a product
    this account never trialled and has no plan on. The product it leaves counts as trialled (it cannot
    be trialled again). Refused while the trial has a live site (`refusal.trial.switch.liveSite`) —
    remove the site, then switch. The new trial does not carry an auto-convert consent. Each refusal
    names its reason as `refusal.trial.switch.<code>`. X1214: a reseller's client may not switch onto
    our `reseller` line (a sub-reseller and a direct customer may), refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        trial_id (UUID):
        body (TrialSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return sync_detailed(
        trial_id=trial_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TrialSwitch,
) -> Response[Error | Trial]:
    """Switch a running free trial to another product, keeping its end date.

     s1014 L58. ⚖️ Owner 2026-10-16: *"within the first 3 days a trial can be switched to a different
    product keeping the remaining days"*. Allowed once per trial, in its first three days, to a product
    this account never trialled and has no plan on. The product it leaves counts as trialled (it cannot
    be trialled again). Refused while the trial has a live site (`refusal.trial.switch.liveSite`) —
    remove the site, then switch. The new trial does not carry an auto-convert consent. Each refusal
    names its reason as `refusal.trial.switch.<code>`. X1214: a reseller's client may not switch onto
    our `reseller` line (a sub-reseller and a direct customer may), refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        trial_id (UUID):
        body (TrialSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Trial]
    """

    kwargs = _get_kwargs(
        trial_id=trial_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    trial_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TrialSwitch,
) -> Error | Trial | None:
    """Switch a running free trial to another product, keeping its end date.

     s1014 L58. ⚖️ Owner 2026-10-16: *"within the first 3 days a trial can be switched to a different
    product keeping the remaining days"*. Allowed once per trial, in its first three days, to a product
    this account never trialled and has no plan on. The product it leaves counts as trialled (it cannot
    be trialled again). Refused while the trial has a live site (`refusal.trial.switch.liveSite`) —
    remove the site, then switch. The new trial does not carry an auto-convert consent. Each refusal
    names its reason as `refusal.trial.switch.<code>`. X1214: a reseller's client may not switch onto
    our `reseller` line (a sub-reseller and a direct customer may), refused with
    `refusal.cart.planNotFromProvider`.

    Args:
        trial_id (UUID):
        body (TrialSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Trial
    """

    return (
        await asyncio_detailed(
            trial_id=trial_id,
            client=client,
            body=body,
        )
    ).parsed
