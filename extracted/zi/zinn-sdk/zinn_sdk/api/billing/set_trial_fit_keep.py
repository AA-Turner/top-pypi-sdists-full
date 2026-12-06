from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_trial_fit_keep_body import SetTrialFitKeepBody
from ...models.set_trial_fit_keep_response_200 import SetTrialFitKeepResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: SetTrialFitKeepBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/trials/fit",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetTrialFitKeepResponse200 | None:
    if response.status_code == 200:
        response_200 = SetTrialFitKeepResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SetTrialFitKeepResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetTrialFitKeepBody,
) -> Response[Error | SetTrialFitKeepResponse200]:
    """Pick which trial sites to keep on the plan being bought

     Records the customer's pick on the trial (`keep_site_ids`); conversion keeps these first, then the
    oldest. Ids that are not this trial's unbound sites are dropped. It changes which sites stay live,
    so it requires `billing.payment.manage` (the key checkout requires); `billing.view` alone is refused
    with 403.

    Args:
        body (SetTrialFitKeepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetTrialFitKeepResponse200]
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
    body: SetTrialFitKeepBody,
) -> Error | SetTrialFitKeepResponse200 | None:
    """Pick which trial sites to keep on the plan being bought

     Records the customer's pick on the trial (`keep_site_ids`); conversion keeps these first, then the
    oldest. Ids that are not this trial's unbound sites are dropped. It changes which sites stay live,
    so it requires `billing.payment.manage` (the key checkout requires); `billing.view` alone is refused
    with 403.

    Args:
        body (SetTrialFitKeepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetTrialFitKeepResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetTrialFitKeepBody,
) -> Response[Error | SetTrialFitKeepResponse200]:
    """Pick which trial sites to keep on the plan being bought

     Records the customer's pick on the trial (`keep_site_ids`); conversion keeps these first, then the
    oldest. Ids that are not this trial's unbound sites are dropped. It changes which sites stay live,
    so it requires `billing.payment.manage` (the key checkout requires); `billing.view` alone is refused
    with 403.

    Args:
        body (SetTrialFitKeepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetTrialFitKeepResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetTrialFitKeepBody,
) -> Error | SetTrialFitKeepResponse200 | None:
    """Pick which trial sites to keep on the plan being bought

     Records the customer's pick on the trial (`keep_site_ids`); conversion keeps these first, then the
    oldest. Ids that are not this trial's unbound sites are dropped. It changes which sites stay live,
    so it requires `billing.payment.manage` (the key checkout requires); `billing.view` alone is refused
    with 403.

    Args:
        body (SetTrialFitKeepBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetTrialFitKeepResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
