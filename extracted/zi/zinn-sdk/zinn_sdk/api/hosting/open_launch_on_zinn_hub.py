from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.launch_zinn_hub_handover import LaunchZinnHubHandover
from ...models.open_launch_on_zinn_hub_body import OpenLaunchOnZinnHubBody
from ...types import Response


def _get_kwargs(
    launch_id: UUID,
    *,
    body: OpenLaunchOnZinnHubBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/launches/{launch_id}/zinn-hub-handover".format(
            launch_id=quote(str(launch_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LaunchZinnHubHandover | None:
    if response.status_code == 200:
        response_200 = LaunchZinnHubHandover.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LaunchZinnHubHandover]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: OpenLaunchOnZinnHubBody,
) -> Response[Error | LaunchZinnHubHandover]:
    """Open this launch on Zinn Hub®.

     Sends the product facts to Zinn Hub® and answers with a link for the customer's own browser. Nothing
    is submitted, ordered or paid by this call: the customer signs in, checks the form, submits and pays
    on Zinn Hub®. No e-mail address, no person's name and no account number is sent. `url` leads to a
    form that is filled in when `filled_in` is true; that link works once and until `expires_at`. When
    it is false the link opens Zinn Hub®'s own form with only the address filled in. `url` is null when
    `reason_code` says why this website is not taken. Calling again gives a new link and ends the old
    one. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (OpenLaunchOnZinnHubBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchZinnHubHandover]
    """

    kwargs = _get_kwargs(
        launch_id=launch_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: OpenLaunchOnZinnHubBody,
) -> Error | LaunchZinnHubHandover | None:
    """Open this launch on Zinn Hub®.

     Sends the product facts to Zinn Hub® and answers with a link for the customer's own browser. Nothing
    is submitted, ordered or paid by this call: the customer signs in, checks the form, submits and pays
    on Zinn Hub®. No e-mail address, no person's name and no account number is sent. `url` leads to a
    form that is filled in when `filled_in` is true; that link works once and until `expires_at`. When
    it is false the link opens Zinn Hub®'s own form with only the address filled in. `url` is null when
    `reason_code` says why this website is not taken. Calling again gives a new link and ends the old
    one. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (OpenLaunchOnZinnHubBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchZinnHubHandover
    """

    return sync_detailed(
        launch_id=launch_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: OpenLaunchOnZinnHubBody,
) -> Response[Error | LaunchZinnHubHandover]:
    """Open this launch on Zinn Hub®.

     Sends the product facts to Zinn Hub® and answers with a link for the customer's own browser. Nothing
    is submitted, ordered or paid by this call: the customer signs in, checks the form, submits and pays
    on Zinn Hub®. No e-mail address, no person's name and no account number is sent. `url` leads to a
    form that is filled in when `filled_in` is true; that link works once and until `expires_at`. When
    it is false the link opens Zinn Hub®'s own form with only the address filled in. `url` is null when
    `reason_code` says why this website is not taken. Calling again gives a new link and ends the old
    one. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (OpenLaunchOnZinnHubBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LaunchZinnHubHandover]
    """

    kwargs = _get_kwargs(
        launch_id=launch_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: OpenLaunchOnZinnHubBody,
) -> Error | LaunchZinnHubHandover | None:
    """Open this launch on Zinn Hub®.

     Sends the product facts to Zinn Hub® and answers with a link for the customer's own browser. Nothing
    is submitted, ordered or paid by this call: the customer signs in, checks the form, submits and pays
    on Zinn Hub®. No e-mail address, no person's name and no account number is sent. `url` leads to a
    form that is filled in when `filled_in` is true; that link works once and until `expires_at`. When
    it is false the link opens Zinn Hub®'s own form with only the address filled in. `url` is null when
    `reason_code` says why this website is not taken. Calling again gives a new link and ends the old
    one. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (OpenLaunchOnZinnHubBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LaunchZinnHubHandover
    """

    return (
        await asyncio_detailed(
            launch_id=launch_id,
            client=client,
            body=body,
        )
    ).parsed
