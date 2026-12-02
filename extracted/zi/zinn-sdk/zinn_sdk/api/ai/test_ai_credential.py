from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_credential_check import AiCredentialCheck
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    credential_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/credentials/{credential_id}/test".format(
            credential_id=quote(str(credential_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiCredentialCheck | Error | None:
    if response.status_code == 200:
        response_200 = AiCredentialCheck.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiCredentialCheck | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiCredentialCheck | Error]:
    """Test a stored AI provider key now.

     Runs a **real, tiny completion with our own prompts and tool format** on the key — not the free
    authentication probe. ⚖️ The owner's requirement, verbatim: *"it must test it works with our system
    and prompts."* Authenticating and *working with our prompts* are different claims, and a screen
    showing only the first as a green tick is a control that cannot see the failure it exists to catch.

    Costs a fraction of a cent on the customer's own key, which is why it is only ever run on save,
    weekly, or when a person presses the button. Requires `billing.payment.manage`.

    Args:
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCredentialCheck | Error]
    """

    kwargs = _get_kwargs(
        credential_id=credential_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiCredentialCheck | Error | None:
    """Test a stored AI provider key now.

     Runs a **real, tiny completion with our own prompts and tool format** on the key — not the free
    authentication probe. ⚖️ The owner's requirement, verbatim: *"it must test it works with our system
    and prompts."* Authenticating and *working with our prompts* are different claims, and a screen
    showing only the first as a green tick is a control that cannot see the failure it exists to catch.

    Costs a fraction of a cent on the customer's own key, which is why it is only ever run on save,
    weekly, or when a person presses the button. Requires `billing.payment.manage`.

    Args:
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCredentialCheck | Error
    """

    return sync_detailed(
        credential_id=credential_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiCredentialCheck | Error]:
    """Test a stored AI provider key now.

     Runs a **real, tiny completion with our own prompts and tool format** on the key — not the free
    authentication probe. ⚖️ The owner's requirement, verbatim: *"it must test it works with our system
    and prompts."* Authenticating and *working with our prompts* are different claims, and a screen
    showing only the first as a green tick is a control that cannot see the failure it exists to catch.

    Costs a fraction of a cent on the customer's own key, which is why it is only ever run on save,
    weekly, or when a person presses the button. Requires `billing.payment.manage`.

    Args:
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiCredentialCheck | Error]
    """

    kwargs = _get_kwargs(
        credential_id=credential_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    credential_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiCredentialCheck | Error | None:
    """Test a stored AI provider key now.

     Runs a **real, tiny completion with our own prompts and tool format** on the key — not the free
    authentication probe. ⚖️ The owner's requirement, verbatim: *"it must test it works with our system
    and prompts."* Authenticating and *working with our prompts* are different claims, and a screen
    showing only the first as a green tick is a control that cannot see the failure it exists to catch.

    Costs a fraction of a cent on the customer's own key, which is why it is only ever run on save,
    weekly, or when a person presses the button. Requires `billing.payment.manage`.

    Args:
        credential_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiCredentialCheck | Error
    """

    return (
        await asyncio_detailed(
            credential_id=credential_id,
            client=client,
        )
    ).parsed
