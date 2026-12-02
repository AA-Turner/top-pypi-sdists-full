from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_routing import MailRouting
from ...models.update_mail_catch_all_body import UpdateMailCatchAllBody
from ...types import Response


def _get_kwargs(
    fqdn: str,
    *,
    body: UpdateMailCatchAllBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/mail/routing/{fqdn}".format(
            fqdn=quote(str(fqdn), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailRouting | None:
    if response.status_code == 200:
        response_200 = MailRouting.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | MailRouting]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMailCatchAllBody,
) -> Response[Error | MailRouting]:
    """Re-point a forwarding domain's catch-all.

     Sets where everything addressed to this domain is delivered. Requires `mail.manage`.

    ⛔ **Taking ownership is part of the write.** The alias stops being system-managed, so the
    convergence sweep will never reassert our computed destination over the customer's choice —
    silently, which is the only way that failure would ever be noticed.

    ⛔ **Refused with 422 on a domain that stores its mail in mailboxes**, rather than accepted and
    ignored: a forwarding address on a mailbox domain is a control that appears to work while mail keeps
    arriving in the mailbox.

    Args:
        fqdn (str):
        body (UpdateMailCatchAllBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRouting]
    """

    kwargs = _get_kwargs(
        fqdn=fqdn,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMailCatchAllBody,
) -> Error | MailRouting | None:
    """Re-point a forwarding domain's catch-all.

     Sets where everything addressed to this domain is delivered. Requires `mail.manage`.

    ⛔ **Taking ownership is part of the write.** The alias stops being system-managed, so the
    convergence sweep will never reassert our computed destination over the customer's choice —
    silently, which is the only way that failure would ever be noticed.

    ⛔ **Refused with 422 on a domain that stores its mail in mailboxes**, rather than accepted and
    ignored: a forwarding address on a mailbox domain is a control that appears to work while mail keeps
    arriving in the mailbox.

    Args:
        fqdn (str):
        body (UpdateMailCatchAllBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRouting
    """

    return sync_detailed(
        fqdn=fqdn,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMailCatchAllBody,
) -> Response[Error | MailRouting]:
    """Re-point a forwarding domain's catch-all.

     Sets where everything addressed to this domain is delivered. Requires `mail.manage`.

    ⛔ **Taking ownership is part of the write.** The alias stops being system-managed, so the
    convergence sweep will never reassert our computed destination over the customer's choice —
    silently, which is the only way that failure would ever be noticed.

    ⛔ **Refused with 422 on a domain that stores its mail in mailboxes**, rather than accepted and
    ignored: a forwarding address on a mailbox domain is a control that appears to work while mail keeps
    arriving in the mailbox.

    Args:
        fqdn (str):
        body (UpdateMailCatchAllBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRouting]
    """

    kwargs = _get_kwargs(
        fqdn=fqdn,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    fqdn: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateMailCatchAllBody,
) -> Error | MailRouting | None:
    """Re-point a forwarding domain's catch-all.

     Sets where everything addressed to this domain is delivered. Requires `mail.manage`.

    ⛔ **Taking ownership is part of the write.** The alias stops being system-managed, so the
    convergence sweep will never reassert our computed destination over the customer's choice —
    silently, which is the only way that failure would ever be noticed.

    ⛔ **Refused with 422 on a domain that stores its mail in mailboxes**, rather than accepted and
    ignored: a forwarding address on a mailbox domain is a control that appears to work while mail keeps
    arriving in the mailbox.

    Args:
        fqdn (str):
        body (UpdateMailCatchAllBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRouting
    """

    return (
        await asyncio_detailed(
            fqdn=fqdn,
            client=client,
            body=body,
        )
    ).parsed
