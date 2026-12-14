from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_standby_copy_switch_back import SiteStandbyCopySwitchBack
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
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
        "method": "post",
        "url": "/v1/sites/{site_id}/standby-copy/switch-back".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteStandbyCopySwitchBack | None:
    if response.status_code == 200:
        response_200 = SiteStandbyCopySwitchBack.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SiteStandbyCopySwitchBack.from_dict(response.json())

        return response_202

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteStandbyCopySwitchBack]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteStandbyCopySwitchBack]:
    """Move visitors from the standby copy back to the site now.

     Skips the wait for the site to stay up, never the check that it answers: if the site still does not
    answer, visitors stay on the copy and the switch happens on its own once it does. Runs in the
    background (202); a site not on its copy answers 200 with `switch_back_queued` false. Audit-logged.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStandbyCopySwitchBack]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteStandbyCopySwitchBack | None:
    """Move visitors from the standby copy back to the site now.

     Skips the wait for the site to stay up, never the check that it answers: if the site still does not
    answer, visitors stay on the copy and the switch happens on its own once it does. Runs in the
    background (202); a site not on its copy answers 200 with `switch_back_queued` false. Audit-logged.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStandbyCopySwitchBack
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SiteStandbyCopySwitchBack]:
    """Move visitors from the standby copy back to the site now.

     Skips the wait for the site to stay up, never the check that it answers: if the site still does not
    answer, visitors stay on the copy and the switch happens on its own once it does. Runs in the
    background (202); a site not on its copy answers 200 with `switch_back_queued` false. Audit-logged.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStandbyCopySwitchBack]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SiteStandbyCopySwitchBack | None:
    """Move visitors from the standby copy back to the site now.

     Skips the wait for the site to stay up, never the check that it answers: if the site still does not
    answer, visitors stay on the copy and the switch happens on its own once it does. Runs in the
    background (202); a site not on its copy answers 200 with `switch_back_queued` false. Audit-logged.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStandbyCopySwitchBack
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
