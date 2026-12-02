from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.acknowledge_ops_alert_response_200 import AcknowledgeOpsAlertResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    alert_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ops-alerts/{alert_id}/acknowledge".format(
            alert_id=quote(str(alert_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AcknowledgeOpsAlertResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AcknowledgeOpsAlertResponse200.from_dict(response.json())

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
) -> Response[AcknowledgeOpsAlertResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    alert_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AcknowledgeOpsAlertResponse200 | Error]:
    """Mark the current occurrence of an alert as seen (staff, audited).

     Records who has seen it; idempotent. It does NOT resolve the alert - only the monitor that raised a
    condition can say it has cleared - and a reopen clears it. Requires staff + `ops.deploys.read`;
    written to the audit log as `ops.alert.acknowledged`.

    Args:
        alert_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcknowledgeOpsAlertResponse200 | Error]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    alert_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AcknowledgeOpsAlertResponse200 | Error | None:
    """Mark the current occurrence of an alert as seen (staff, audited).

     Records who has seen it; idempotent. It does NOT resolve the alert - only the monitor that raised a
    condition can say it has cleared - and a reopen clears it. Requires staff + `ops.deploys.read`;
    written to the audit log as `ops.alert.acknowledged`.

    Args:
        alert_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcknowledgeOpsAlertResponse200 | Error
    """

    return sync_detailed(
        alert_id=alert_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    alert_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AcknowledgeOpsAlertResponse200 | Error]:
    """Mark the current occurrence of an alert as seen (staff, audited).

     Records who has seen it; idempotent. It does NOT resolve the alert - only the monitor that raised a
    condition can say it has cleared - and a reopen clears it. Requires staff + `ops.deploys.read`;
    written to the audit log as `ops.alert.acknowledged`.

    Args:
        alert_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AcknowledgeOpsAlertResponse200 | Error]
    """

    kwargs = _get_kwargs(
        alert_id=alert_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    alert_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AcknowledgeOpsAlertResponse200 | Error | None:
    """Mark the current occurrence of an alert as seen (staff, audited).

     Records who has seen it; idempotent. It does NOT resolve the alert - only the monitor that raised a
    condition can say it has cleared - and a reopen clears it. Requires staff + `ops.deploys.read`;
    written to the audit log as `ops.alert.acknowledged`.

    Args:
        alert_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AcknowledgeOpsAlertResponse200 | Error
    """

    return (
        await asyncio_detailed(
            alert_id=alert_id,
            client=client,
        )
    ).parsed
