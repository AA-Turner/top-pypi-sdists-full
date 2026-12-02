from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_moz_account_settings_body import UpdateMozAccountSettingsBody
from ...models.update_moz_account_settings_response_200 import UpdateMozAccountSettingsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateMozAccountSettingsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/vendor-usage/moz/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateMozAccountSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateMozAccountSettingsResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateMozAccountSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMozAccountSettingsBody,
) -> Response[Error | UpdateMozAccountSettingsResponse200]:
    """Change the accepted monthly Moz ceiling the overage alert compares against (staff).

     s1014 MOZCEIL (owner 2026-11-05: "raise the Moz allowance to 200,000 rows a month"; he accepts
    paying overage up to it). `accepted_monthly_rows` 0-5,000,000. The plan allotment is Moz's own
    figure and is not edited here; the report keeps showing it and the overage cost. Audit-logged
    (`platform.moz_accepted_ceiling_changed`, before and after). Requires staff + `platform.seo.manage`.

    Args:
        body (UpdateMozAccountSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateMozAccountSettingsResponse200]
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
    body: UpdateMozAccountSettingsBody,
) -> Error | UpdateMozAccountSettingsResponse200 | None:
    """Change the accepted monthly Moz ceiling the overage alert compares against (staff).

     s1014 MOZCEIL (owner 2026-11-05: "raise the Moz allowance to 200,000 rows a month"; he accepts
    paying overage up to it). `accepted_monthly_rows` 0-5,000,000. The plan allotment is Moz's own
    figure and is not edited here; the report keeps showing it and the overage cost. Audit-logged
    (`platform.moz_accepted_ceiling_changed`, before and after). Requires staff + `platform.seo.manage`.

    Args:
        body (UpdateMozAccountSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateMozAccountSettingsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMozAccountSettingsBody,
) -> Response[Error | UpdateMozAccountSettingsResponse200]:
    """Change the accepted monthly Moz ceiling the overage alert compares against (staff).

     s1014 MOZCEIL (owner 2026-11-05: "raise the Moz allowance to 200,000 rows a month"; he accepts
    paying overage up to it). `accepted_monthly_rows` 0-5,000,000. The plan allotment is Moz's own
    figure and is not edited here; the report keeps showing it and the overage cost. Audit-logged
    (`platform.moz_accepted_ceiling_changed`, before and after). Requires staff + `platform.seo.manage`.

    Args:
        body (UpdateMozAccountSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateMozAccountSettingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMozAccountSettingsBody,
) -> Error | UpdateMozAccountSettingsResponse200 | None:
    """Change the accepted monthly Moz ceiling the overage alert compares against (staff).

     s1014 MOZCEIL (owner 2026-11-05: "raise the Moz allowance to 200,000 rows a month"; he accepts
    paying overage up to it). `accepted_monthly_rows` 0-5,000,000. The plan allotment is Moz's own
    figure and is not edited here; the report keeps showing it and the overage cost. Audit-logged
    (`platform.moz_accepted_ceiling_changed`, before and after). Requires staff + `platform.seo.manage`.

    Args:
        body (UpdateMozAccountSettingsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateMozAccountSettingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
