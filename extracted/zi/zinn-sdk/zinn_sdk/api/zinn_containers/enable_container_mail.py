from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_mail import ContainerMail
from ...models.enable_container_mail_body import EnableContainerMailBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    body: EnableContainerMailBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/mail".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerMail | Error | None:
    if response.status_code == 200:
        response_200 = ContainerMail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerMail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EnableContainerMailBody | Unset = UNSET,
) -> Response[ContainerMail | Error]:
    """Start mail on one of a paid app's domains.

     Gated on `hosting.deploy.manage`. Starts the mail service (MX, SPF, DKIM and DMARC are published for
    you when the domain's DNS is on our nameservers) on `domain`, which must be one of the app's
    `domains` (default: the first). Idempotent: a domain that already has mail answers it. `402
    MAIL_FREE_PLAN` on the free plan, `422 MAIL_NO_DOMAIN` with no own domain, `422 MAIL_DOMAIN` for a
    domain that is not the app's, `422 MAIL_REFUSED` when the mail product refuses it (the message says
    why).

    Args:
        app_id (UUID):
        body (EnableContainerMailBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerMail | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EnableContainerMailBody | Unset = UNSET,
) -> ContainerMail | Error | None:
    """Start mail on one of a paid app's domains.

     Gated on `hosting.deploy.manage`. Starts the mail service (MX, SPF, DKIM and DMARC are published for
    you when the domain's DNS is on our nameservers) on `domain`, which must be one of the app's
    `domains` (default: the first). Idempotent: a domain that already has mail answers it. `402
    MAIL_FREE_PLAN` on the free plan, `422 MAIL_NO_DOMAIN` with no own domain, `422 MAIL_DOMAIN` for a
    domain that is not the app's, `422 MAIL_REFUSED` when the mail product refuses it (the message says
    why).

    Args:
        app_id (UUID):
        body (EnableContainerMailBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerMail | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EnableContainerMailBody | Unset = UNSET,
) -> Response[ContainerMail | Error]:
    """Start mail on one of a paid app's domains.

     Gated on `hosting.deploy.manage`. Starts the mail service (MX, SPF, DKIM and DMARC are published for
    you when the domain's DNS is on our nameservers) on `domain`, which must be one of the app's
    `domains` (default: the first). Idempotent: a domain that already has mail answers it. `402
    MAIL_FREE_PLAN` on the free plan, `422 MAIL_NO_DOMAIN` with no own domain, `422 MAIL_DOMAIN` for a
    domain that is not the app's, `422 MAIL_REFUSED` when the mail product refuses it (the message says
    why).

    Args:
        app_id (UUID):
        body (EnableContainerMailBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerMail | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EnableContainerMailBody | Unset = UNSET,
) -> ContainerMail | Error | None:
    """Start mail on one of a paid app's domains.

     Gated on `hosting.deploy.manage`. Starts the mail service (MX, SPF, DKIM and DMARC are published for
    you when the domain's DNS is on our nameservers) on `domain`, which must be one of the app's
    `domains` (default: the first). Idempotent: a domain that already has mail answers it. `402
    MAIL_FREE_PLAN` on the free plan, `422 MAIL_NO_DOMAIN` with no own domain, `422 MAIL_DOMAIN` for a
    domain that is not the app's, `422 MAIL_REFUSED` when the mail product refuses it (the message says
    why).

    Args:
        app_id (UUID):
        body (EnableContainerMailBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerMail | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
