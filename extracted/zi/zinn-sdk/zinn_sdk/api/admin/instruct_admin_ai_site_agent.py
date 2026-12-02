from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_instruct_write import AiSiteAgentInstructWrite
from ...models.ai_site_agent_instruction import AiSiteAgentInstruction
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AiSiteAgentInstructWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/site-agent/sites/{site_id}/instruct".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentInstruction | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentInstruction.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiSiteAgentInstruction | Error]:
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
    body: AiSiteAgentInstructWrite,
) -> Response[AiSiteAgentInstruction | Error]:
    """Tell the AI what is wrong with a site and let it go and look.

     The instruction steers **where the AI looks**, never what it finds. "The site is down" makes it read
    the error log and PHP faults first; it does not make it report that the site is down. The model is
    given the instruction as the reporter's claim to be tested against the evidence, and is required to
    answer "I looked and I cannot see that" when the evidence does not support it.

    Staff access is unmetered and reads every source. Applied fixes are recorded in the staff audit
    trail and are deliberately **not** surfaced to the customer.

    `confirmed_nothing` is true only when the AI genuinely looked and found nothing — it is false when
    the server could not be reached, so it can never be read as a clean bill of health for a site we
    failed to examine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AiSiteAgentInstructWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentInstruction | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentInstructWrite,
) -> AiSiteAgentInstruction | Error | None:
    """Tell the AI what is wrong with a site and let it go and look.

     The instruction steers **where the AI looks**, never what it finds. "The site is down" makes it read
    the error log and PHP faults first; it does not make it report that the site is down. The model is
    given the instruction as the reporter's claim to be tested against the evidence, and is required to
    answer "I looked and I cannot see that" when the evidence does not support it.

    Staff access is unmetered and reads every source. Applied fixes are recorded in the staff audit
    trail and are deliberately **not** surfaced to the customer.

    `confirmed_nothing` is true only when the AI genuinely looked and found nothing — it is false when
    the server could not be reached, so it can never be read as a clean bill of health for a site we
    failed to examine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AiSiteAgentInstructWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentInstruction | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentInstructWrite,
) -> Response[AiSiteAgentInstruction | Error]:
    """Tell the AI what is wrong with a site and let it go and look.

     The instruction steers **where the AI looks**, never what it finds. "The site is down" makes it read
    the error log and PHP faults first; it does not make it report that the site is down. The model is
    given the instruction as the reporter's claim to be tested against the evidence, and is required to
    answer "I looked and I cannot see that" when the evidence does not support it.

    Staff access is unmetered and reads every source. Applied fixes are recorded in the staff audit
    trail and are deliberately **not** surfaced to the customer.

    `confirmed_nothing` is true only when the AI genuinely looked and found nothing — it is false when
    the server could not be reached, so it can never be read as a clean bill of health for a site we
    failed to examine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AiSiteAgentInstructWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentInstruction | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AiSiteAgentInstructWrite,
) -> AiSiteAgentInstruction | Error | None:
    """Tell the AI what is wrong with a site and let it go and look.

     The instruction steers **where the AI looks**, never what it finds. "The site is down" makes it read
    the error log and PHP faults first; it does not make it report that the site is down. The model is
    given the instruction as the reporter's claim to be tested against the evidence, and is required to
    answer "I looked and I cannot see that" when the evidence does not support it.

    Staff access is unmetered and reads every source. Applied fixes are recorded in the staff audit
    trail and are deliberately **not** surfaced to the customer.

    `confirmed_nothing` is true only when the AI genuinely looked and found nothing — it is false when
    the server could not be reached, so it can never be read as a clean bill of health for a site we
    failed to examine.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AiSiteAgentInstructWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentInstruction | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
