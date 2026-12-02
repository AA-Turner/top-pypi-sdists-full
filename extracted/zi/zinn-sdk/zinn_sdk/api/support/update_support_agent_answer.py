from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.support_agent_answers import SupportAgentAnswers
from ...models.update_support_agent_answer_body import UpdateSupportAgentAnswerBody
from ...types import Response


def _get_kwargs(
    key: str,
    *,
    body: UpdateSupportAgentAnswerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/support/agent/answers/{key}".format(
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportAgentAnswers | None:
    if response.status_code == 200:
        response_200 = SupportAgentAnswers.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SupportAgentAnswers]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSupportAgentAnswerBody,
) -> Response[Error | SupportAgentAnswers]:
    """Edit, or restore to the default, one approved answer.

     An empty `body` or `active: false` restores the default wording. Audited
    (`support.agent.answer_edited`). Staff only (`tickets.manage`).

    Args:
        key (str):
        body (UpdateSupportAgentAnswerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentAnswers]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSupportAgentAnswerBody,
) -> Error | SupportAgentAnswers | None:
    """Edit, or restore to the default, one approved answer.

     An empty `body` or `active: false` restores the default wording. Audited
    (`support.agent.answer_edited`). Staff only (`tickets.manage`).

    Args:
        key (str):
        body (UpdateSupportAgentAnswerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentAnswers
    """

    return sync_detailed(
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSupportAgentAnswerBody,
) -> Response[Error | SupportAgentAnswers]:
    """Edit, or restore to the default, one approved answer.

     An empty `body` or `active: false` restores the default wording. Audited
    (`support.agent.answer_edited`). Staff only (`tickets.manage`).

    Args:
        key (str):
        body (UpdateSupportAgentAnswerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentAnswers]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateSupportAgentAnswerBody,
) -> Error | SupportAgentAnswers | None:
    """Edit, or restore to the default, one approved answer.

     An empty `body` or `active: false` restores the default wording. Audited
    (`support.agent.answer_edited`). Staff only (`tickets.manage`).

    Args:
        key (str):
        body (UpdateSupportAgentAnswerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentAnswers
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            body=body,
        )
    ).parsed
