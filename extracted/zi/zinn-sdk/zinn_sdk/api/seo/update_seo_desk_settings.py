from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_desk_settings import SeoDeskSettings
from ...models.update_seo_desk_settings_body import UpdateSeoDeskSettingsBody
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateSeoDeskSettingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-desk/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoDeskSettings | None:
    if response.status_code == 200:
        response_200 = SeoDeskSettings.from_dict(response.json())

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
) -> Response[Error | SeoDeskSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSeoDeskSettingsBody,
) -> Response[Error | SeoDeskSettings]:
    """Switch e-mailed payment reminders to your clients on or off.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. `email_payment_reminders` must be a JSON boolean. Reminders go from your own
    verified mail account when you have one.

    Args:
        body (UpdateSeoDeskSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDeskSettings]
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
    body: UpdateSeoDeskSettingsBody,
) -> Error | SeoDeskSettings | None:
    """Switch e-mailed payment reminders to your clients on or off.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. `email_payment_reminders` must be a JSON boolean. Reminders go from your own
    verified mail account when you have one.

    Args:
        body (UpdateSeoDeskSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDeskSettings
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSeoDeskSettingsBody,
) -> Response[Error | SeoDeskSettings]:
    """Switch e-mailed payment reminders to your clients on or off.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. `email_payment_reminders` must be a JSON boolean. Reminders go from your own
    verified mail account when you have one.

    Args:
        body (UpdateSeoDeskSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDeskSettings]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSeoDeskSettingsBody,
) -> Error | SeoDeskSettings | None:
    """Switch e-mailed payment reminders to your clients on or off.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. `email_payment_reminders` must be a JSON boolean. Reminders go from your own
    verified mail account when you have one.

    Args:
        body (UpdateSeoDeskSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDeskSettings
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
