from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.own_plugin_rollout_list import OwnPluginRolloutList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-updates/rollouts",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnPluginRolloutList | None:
    if response.status_code == 200:
        response_200 = OwnPluginRolloutList.from_dict(response.json())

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
) -> Response[Error | OwnPluginRolloutList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginRolloutList]:
    """Each release's progress to every site, against its 24-hour deadline (staff).

     One row per release of one of our plugins (open, or finished in the last 7 days): how many sites
    carry the plugin, the staff canaries passed, the stratified sample of customer sites given the full
    browser check, the sites given the quick health check, the rollbacks, the sites left, the rate of
    the last hour and the projected finish against the deadline (24 hours after the release was first
    seen current). Counted from the checked updates on every call. Requires staff `wpplugins.publish`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginRolloutList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginRolloutList | None:
    """Each release's progress to every site, against its 24-hour deadline (staff).

     One row per release of one of our plugins (open, or finished in the last 7 days): how many sites
    carry the plugin, the staff canaries passed, the stratified sample of customer sites given the full
    browser check, the sites given the quick health check, the rollbacks, the sites left, the rate of
    the last hour and the projected finish against the deadline (24 hours after the release was first
    seen current). Counted from the checked updates on every call. Requires staff `wpplugins.publish`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginRolloutList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginRolloutList]:
    """Each release's progress to every site, against its 24-hour deadline (staff).

     One row per release of one of our plugins (open, or finished in the last 7 days): how many sites
    carry the plugin, the staff canaries passed, the stratified sample of customer sites given the full
    browser check, the sites given the quick health check, the rollbacks, the sites left, the rate of
    the last hour and the projected finish against the deadline (24 hours after the release was first
    seen current). Counted from the checked updates on every call. Requires staff `wpplugins.publish`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginRolloutList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginRolloutList | None:
    """Each release's progress to every site, against its 24-hour deadline (staff).

     One row per release of one of our plugins (open, or finished in the last 7 days): how many sites
    carry the plugin, the staff canaries passed, the stratified sample of customer sites given the full
    browser check, the sites given the quick health check, the rollbacks, the sites left, the rate of
    the last hour and the projected finish against the deadline (24 hours after the release was first
    seen current). Counted from the checked updates on every call. Requires staff `wpplugins.publish`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginRolloutList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
