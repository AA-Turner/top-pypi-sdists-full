from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_readiness_report import AiReadinessReport
from ...models.check_ai_readiness_body import CheckAiReadinessBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CheckAiReadinessBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ai-readiness/check",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiReadinessReport | Error | None:
    if response.status_code == 200:
        response_200 = AiReadinessReport.from_dict(response.json())

        return response_200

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
) -> Response[AiReadinessReport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CheckAiReadinessBody,
) -> Response[AiReadinessReport | Error]:
    """Check how ready any public address is for AI agents (free).

     The free AI agent readiness checker (P7-255). Fetches the home page, robots.txt, llms files, sitemap
    and MCP descriptor of the address (SSRF-fenced, our published user agent, the target's robots rules
    honoured) and returns the versioned report. Check, score and findings are free. Refusals come back
    as 422 with one stable key in `url`: bad_address, private_address, robots_disallow. Cached per
    address for an hour. Anonymous.

    Args:
        body (CheckAiReadinessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiReadinessReport | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CheckAiReadinessBody,
) -> AiReadinessReport | Error | None:
    """Check how ready any public address is for AI agents (free).

     The free AI agent readiness checker (P7-255). Fetches the home page, robots.txt, llms files, sitemap
    and MCP descriptor of the address (SSRF-fenced, our published user agent, the target's robots rules
    honoured) and returns the versioned report. Check, score and findings are free. Refusals come back
    as 422 with one stable key in `url`: bad_address, private_address, robots_disallow. Cached per
    address for an hour. Anonymous.

    Args:
        body (CheckAiReadinessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiReadinessReport | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CheckAiReadinessBody,
) -> Response[AiReadinessReport | Error]:
    """Check how ready any public address is for AI agents (free).

     The free AI agent readiness checker (P7-255). Fetches the home page, robots.txt, llms files, sitemap
    and MCP descriptor of the address (SSRF-fenced, our published user agent, the target's robots rules
    honoured) and returns the versioned report. Check, score and findings are free. Refusals come back
    as 422 with one stable key in `url`: bad_address, private_address, robots_disallow. Cached per
    address for an hour. Anonymous.

    Args:
        body (CheckAiReadinessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiReadinessReport | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CheckAiReadinessBody,
) -> AiReadinessReport | Error | None:
    """Check how ready any public address is for AI agents (free).

     The free AI agent readiness checker (P7-255). Fetches the home page, robots.txt, llms files, sitemap
    and MCP descriptor of the address (SSRF-fenced, our published user agent, the target's robots rules
    honoured) and returns the versioned report. Check, score and findings are free. Refusals come back
    as 422 with one stable key in `url`: bad_address, private_address, robots_disallow. Cached per
    address for an hour. Anonymous.

    Args:
        body (CheckAiReadinessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiReadinessReport | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
