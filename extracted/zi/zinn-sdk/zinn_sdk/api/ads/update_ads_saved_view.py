from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_saved_view_patch import AdsSavedViewPatch
from ...models.error import Error
from ...models.update_ads_saved_view_response_200 import UpdateAdsSavedViewResponse200
from ...types import Response


def _get_kwargs(
    view_id: UUID,
    *,
    body: AdsSavedViewPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/analytics/views/{view_id}".format(
            view_id=quote(str(view_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsSavedViewResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsSavedViewResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateAdsSavedViewResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewPatch,
) -> Response[Error | UpdateAdsSavedViewResponse200]:
    """Rename, re-save or schedule a saved view (za-286).

     Gated on `ads.view`; any e-mail field needs `ads.manage` (`422 viewMailManage`), and so does `name`,
    `params` or `chart` on a view that is e-mailed (`422 viewMailedManage`): that is what its recipients
    receive (the name is their subject line). Every recipient must be a member of the view's
    organisation whose role grants `ads.view` there, checked when it is scheduled and again at every
    send (a member who loses it stops receiving it). Only the fields sent change. `mail_cadence` `daily`
    sends at 06:00 UTC each day, `weekly` on Monday at 06:00 UTC, `monthly` on the 1st at 06:00 UTC, by
    a Temporal workflow; `""` stops the e-mail. Each copy is in the recipient's own language and carries
    the view's headline figures, its top 10 leaderboard rows, a link to the view and the whole
    leaderboard as CSV. An organisation not in good standing is skipped for that period and resumes once
    it is. A refusal is per recipient: the others are still mailed, a retried send mails only the
    recipients not yet mailed that period, and a recipient refused 3 times is left until the next period
    (`mail_last_error` `recipientRefused`); while a refused recipient has had fewer than 3 refusals the
    view is retried within the hour. `mail_last_sent_at` moves only when a copy is accepted, and a
    period in which nobody received a copy is never reported as sent. Every copy carries its recipient's
    own one-click unsubscribe (`List-Unsubscribe` + `List-Unsubscribe-Post`, and a line in the body),
    `/v1/public/ads/views/u/{token}`. Audit action `ads.saved_view.save`.

    Args:
        view_id (UUID):
        body (AdsSavedViewPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsSavedViewResponse200]
    """

    kwargs = _get_kwargs(
        view_id=view_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewPatch,
) -> Error | UpdateAdsSavedViewResponse200 | None:
    """Rename, re-save or schedule a saved view (za-286).

     Gated on `ads.view`; any e-mail field needs `ads.manage` (`422 viewMailManage`), and so does `name`,
    `params` or `chart` on a view that is e-mailed (`422 viewMailedManage`): that is what its recipients
    receive (the name is their subject line). Every recipient must be a member of the view's
    organisation whose role grants `ads.view` there, checked when it is scheduled and again at every
    send (a member who loses it stops receiving it). Only the fields sent change. `mail_cadence` `daily`
    sends at 06:00 UTC each day, `weekly` on Monday at 06:00 UTC, `monthly` on the 1st at 06:00 UTC, by
    a Temporal workflow; `""` stops the e-mail. Each copy is in the recipient's own language and carries
    the view's headline figures, its top 10 leaderboard rows, a link to the view and the whole
    leaderboard as CSV. An organisation not in good standing is skipped for that period and resumes once
    it is. A refusal is per recipient: the others are still mailed, a retried send mails only the
    recipients not yet mailed that period, and a recipient refused 3 times is left until the next period
    (`mail_last_error` `recipientRefused`); while a refused recipient has had fewer than 3 refusals the
    view is retried within the hour. `mail_last_sent_at` moves only when a copy is accepted, and a
    period in which nobody received a copy is never reported as sent. Every copy carries its recipient's
    own one-click unsubscribe (`List-Unsubscribe` + `List-Unsubscribe-Post`, and a line in the body),
    `/v1/public/ads/views/u/{token}`. Audit action `ads.saved_view.save`.

    Args:
        view_id (UUID):
        body (AdsSavedViewPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsSavedViewResponse200
    """

    return sync_detailed(
        view_id=view_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewPatch,
) -> Response[Error | UpdateAdsSavedViewResponse200]:
    """Rename, re-save or schedule a saved view (za-286).

     Gated on `ads.view`; any e-mail field needs `ads.manage` (`422 viewMailManage`), and so does `name`,
    `params` or `chart` on a view that is e-mailed (`422 viewMailedManage`): that is what its recipients
    receive (the name is their subject line). Every recipient must be a member of the view's
    organisation whose role grants `ads.view` there, checked when it is scheduled and again at every
    send (a member who loses it stops receiving it). Only the fields sent change. `mail_cadence` `daily`
    sends at 06:00 UTC each day, `weekly` on Monday at 06:00 UTC, `monthly` on the 1st at 06:00 UTC, by
    a Temporal workflow; `""` stops the e-mail. Each copy is in the recipient's own language and carries
    the view's headline figures, its top 10 leaderboard rows, a link to the view and the whole
    leaderboard as CSV. An organisation not in good standing is skipped for that period and resumes once
    it is. A refusal is per recipient: the others are still mailed, a retried send mails only the
    recipients not yet mailed that period, and a recipient refused 3 times is left until the next period
    (`mail_last_error` `recipientRefused`); while a refused recipient has had fewer than 3 refusals the
    view is retried within the hour. `mail_last_sent_at` moves only when a copy is accepted, and a
    period in which nobody received a copy is never reported as sent. Every copy carries its recipient's
    own one-click unsubscribe (`List-Unsubscribe` + `List-Unsubscribe-Post`, and a line in the body),
    `/v1/public/ads/views/u/{token}`. Audit action `ads.saved_view.save`.

    Args:
        view_id (UUID):
        body (AdsSavedViewPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsSavedViewResponse200]
    """

    kwargs = _get_kwargs(
        view_id=view_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    view_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewPatch,
) -> Error | UpdateAdsSavedViewResponse200 | None:
    """Rename, re-save or schedule a saved view (za-286).

     Gated on `ads.view`; any e-mail field needs `ads.manage` (`422 viewMailManage`), and so does `name`,
    `params` or `chart` on a view that is e-mailed (`422 viewMailedManage`): that is what its recipients
    receive (the name is their subject line). Every recipient must be a member of the view's
    organisation whose role grants `ads.view` there, checked when it is scheduled and again at every
    send (a member who loses it stops receiving it). Only the fields sent change. `mail_cadence` `daily`
    sends at 06:00 UTC each day, `weekly` on Monday at 06:00 UTC, `monthly` on the 1st at 06:00 UTC, by
    a Temporal workflow; `""` stops the e-mail. Each copy is in the recipient's own language and carries
    the view's headline figures, its top 10 leaderboard rows, a link to the view and the whole
    leaderboard as CSV. An organisation not in good standing is skipped for that period and resumes once
    it is. A refusal is per recipient: the others are still mailed, a retried send mails only the
    recipients not yet mailed that period, and a recipient refused 3 times is left until the next period
    (`mail_last_error` `recipientRefused`); while a refused recipient has had fewer than 3 refusals the
    view is retried within the hour. `mail_last_sent_at` moves only when a copy is accepted, and a
    period in which nobody received a copy is never reported as sent. Every copy carries its recipient's
    own one-click unsubscribe (`List-Unsubscribe` + `List-Unsubscribe-Post`, and a line in the body),
    `/v1/public/ads/views/u/{token}`. Audit action `ads.saved_view.save`.

    Args:
        view_id (UUID):
        body (AdsSavedViewPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsSavedViewResponse200
    """

    return (
        await asyncio_detailed(
            view_id=view_id,
            client=client,
            body=body,
        )
    ).parsed
