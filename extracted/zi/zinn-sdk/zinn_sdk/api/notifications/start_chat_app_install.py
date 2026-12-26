from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_chat_app_install_provider import StartChatAppInstallProvider
from ...models.start_chat_app_install_response_200 import StartChatAppInstallResponse200
from ...models.start_chat_app_install_response_409 import StartChatAppInstallResponse409
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: StartChatAppInstallProvider,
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
        "url": "/v1/notification-connections/oauth/{provider}/start".format(
            provider=quote(str(provider), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409 | None:
    if response.status_code == 200:
        response_200 = StartChatAppInstallResponse200.from_dict(response.json())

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
        response_409 = StartChatAppInstallResponse409.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: StartChatAppInstallProvider,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409]:
    """Start "Add to Slack" or "Add to Discord" for the organisation.

     Returns the vendor's install URL for the Zinn Digital® Slack or Discord app (scope `incoming-
    webhook` / `webhook.incoming` only: post into the one channel the person picks). A signed, 10-minute
    `state` carries the organisation and the person. After consent the vendor returns the browser to the
    callback, which saves the channel as an organisation `slack` or `discord` notification connection
    (the same row a pasted webhook makes), sends a real test message to prove it and redirects to the
    dashboard's `/notification-channels?tab=add&chat_app=<outcome>&provider=<provider>`. 409
    `notConfigured` while our app for the vendor is not set up (the paste-a-webhook form still works).
    Any member of the organisation may connect, as with `createNotificationConnection`.

    Args:
        provider (StartChatAppInstallProvider):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409]
    """

    kwargs = _get_kwargs(
        provider=provider,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    provider: StartChatAppInstallProvider,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409 | None:
    """Start "Add to Slack" or "Add to Discord" for the organisation.

     Returns the vendor's install URL for the Zinn Digital® Slack or Discord app (scope `incoming-
    webhook` / `webhook.incoming` only: post into the one channel the person picks). A signed, 10-minute
    `state` carries the organisation and the person. After consent the vendor returns the browser to the
    callback, which saves the channel as an organisation `slack` or `discord` notification connection
    (the same row a pasted webhook makes), sends a real test message to prove it and redirects to the
    dashboard's `/notification-channels?tab=add&chat_app=<outcome>&provider=<provider>`. 409
    `notConfigured` while our app for the vendor is not set up (the paste-a-webhook form still works).
    Any member of the organisation may connect, as with `createNotificationConnection`.

    Args:
        provider (StartChatAppInstallProvider):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409
    """

    return sync_detailed(
        provider=provider,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    provider: StartChatAppInstallProvider,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409]:
    """Start "Add to Slack" or "Add to Discord" for the organisation.

     Returns the vendor's install URL for the Zinn Digital® Slack or Discord app (scope `incoming-
    webhook` / `webhook.incoming` only: post into the one channel the person picks). A signed, 10-minute
    `state` carries the organisation and the person. After consent the vendor returns the browser to the
    callback, which saves the channel as an organisation `slack` or `discord` notification connection
    (the same row a pasted webhook makes), sends a real test message to prove it and redirects to the
    dashboard's `/notification-channels?tab=add&chat_app=<outcome>&provider=<provider>`. 409
    `notConfigured` while our app for the vendor is not set up (the paste-a-webhook form still works).
    Any member of the organisation may connect, as with `createNotificationConnection`.

    Args:
        provider (StartChatAppInstallProvider):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409]
    """

    kwargs = _get_kwargs(
        provider=provider,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: StartChatAppInstallProvider,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409 | None:
    """Start "Add to Slack" or "Add to Discord" for the organisation.

     Returns the vendor's install URL for the Zinn Digital® Slack or Discord app (scope `incoming-
    webhook` / `webhook.incoming` only: post into the one channel the person picks). A signed, 10-minute
    `state` carries the organisation and the person. After consent the vendor returns the browser to the
    callback, which saves the channel as an organisation `slack` or `discord` notification connection
    (the same row a pasted webhook makes), sends a real test message to prove it and redirects to the
    dashboard's `/notification-channels?tab=add&chat_app=<outcome>&provider=<provider>`. 409
    `notConfigured` while our app for the vendor is not set up (the paste-a-webhook form still works).
    Any member of the organisation may connect, as with `createNotificationConnection`.

    Args:
        provider (StartChatAppInstallProvider):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StartChatAppInstallResponse200 | StartChatAppInstallResponse409
    """

    return (
        await asyncio_detailed(
            provider=provider,
            client=client,
            org_id=org_id,
        )
    ).parsed
