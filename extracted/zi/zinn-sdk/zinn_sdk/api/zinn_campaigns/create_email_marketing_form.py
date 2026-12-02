from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_form import EmailMarketingForm
from ...models.email_marketing_form_write import EmailMarketingFormWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingFormWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/forms",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingForm | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingForm.from_dict(response.json())

        return response_201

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
) -> Response[EmailMarketingForm | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingForm | Error]:
    """Create a sign-up form that adds confirmed people to one list.

     Gated on `email_marketing.manage`. A person who submits the form is sent a confirmation e-mail; only
    a click on its link adds them to the list, with the form, page, time and consent wording recorded as
    their consent. `redirect_url` must be https.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingFormWrite): On create `list_id`, `title`, `consent_text` and
            `sender_name` are required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingForm | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingForm | Error | None:
    """Create a sign-up form that adds confirmed people to one list.

     Gated on `email_marketing.manage`. A person who submits the form is sent a confirmation e-mail; only
    a click on its link adds them to the list, with the form, page, time and consent wording recorded as
    their consent. `redirect_url` must be https.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingFormWrite): On create `list_id`, `title`, `consent_text` and
            `sender_name` are required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingForm | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingForm | Error]:
    """Create a sign-up form that adds confirmed people to one list.

     Gated on `email_marketing.manage`. A person who submits the form is sent a confirmation e-mail; only
    a click on its link adds them to the list, with the form, page, time and consent wording recorded as
    their consent. `redirect_url` must be https.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingFormWrite): On create `list_id`, `title`, `consent_text` and
            `sender_name` are required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingForm | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingFormWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingForm | Error | None:
    """Create a sign-up form that adds confirmed people to one list.

     Gated on `email_marketing.manage`. A person who submits the form is sent a confirmation e-mail; only
    a click on its link adds them to the list, with the form, page, time and consent wording recorded as
    their consent. `redirect_url` must be https.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingFormWrite): On create `list_id`, `title`, `consent_text` and
            `sender_name` are required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingForm | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
