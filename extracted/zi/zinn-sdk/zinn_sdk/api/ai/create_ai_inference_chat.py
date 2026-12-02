from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_inference_chat_request import AiInferenceChatRequest
from ...models.ai_inference_reply import AiInferenceReply
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AiInferenceChatRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/inference/chat",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiInferenceReply | Error | None:
    if response.status_code == 200:
        response_200 = AiInferenceReply.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiInferenceReply | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiInferenceChatRequest,
) -> Response[AiInferenceReply | Error]:
    """Run one chat completion on an open model, paid from Zinn® AI credits.

     Serverless AI inference for Zinn® AI Hosting plans (every AI Hosting plan grants
    `serverless_inference`). Runs in the request, on actual tokens, billed from the org's Zinn® AI
    credits: plan-included credits first spend here (this is an AI Hosting surface), then bought top-up
    credit. The platform's small daily included allowance never funds it, and a customer's own provider
    key is not used.

    Gates, each before anything is sent or charged: the plan grants `serverless_inference` (else `422
    FEATURE_NOT_INCLUDED`); the model is offered and priced (else `422`,
    `refusal.aiInference.unknownModel`); the org is in good standing (else `422
    AI_NOT_IN_GOOD_STANDING`); credit is left (else `422 AI_CREDIT_REQUIRED`, `details[].can_buy`). An
    answer that stops at the caller's own `max_output_tokens` before it finishes (a reasoning model can
    spend a small cap thinking) answers `422` with `details[]` `{field: max_output_tokens, maximum}` and
    a `failure` of class `refused`, code `output_cap_reached` (`aiError.outputCapReached`): raise the
    cap and send it again. Any other failed model call answers `503` with a `failure` whose class is
    `our_fault` and names no supplier. Neither charges anything. At most 64 messages of 32,000
    characters; `max_output_tokens` 1 to 4,096 (default 2,048). A reasoning model's thinking is off
    unless `reasoning` is `true`; opted in, the thinking counts against `max_output_tokens` and every
    token is billed. Requires `sites.create`.

    Args:
        body (AiInferenceChatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiInferenceReply | Error]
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
    body: AiInferenceChatRequest,
) -> AiInferenceReply | Error | None:
    """Run one chat completion on an open model, paid from Zinn® AI credits.

     Serverless AI inference for Zinn® AI Hosting plans (every AI Hosting plan grants
    `serverless_inference`). Runs in the request, on actual tokens, billed from the org's Zinn® AI
    credits: plan-included credits first spend here (this is an AI Hosting surface), then bought top-up
    credit. The platform's small daily included allowance never funds it, and a customer's own provider
    key is not used.

    Gates, each before anything is sent or charged: the plan grants `serverless_inference` (else `422
    FEATURE_NOT_INCLUDED`); the model is offered and priced (else `422`,
    `refusal.aiInference.unknownModel`); the org is in good standing (else `422
    AI_NOT_IN_GOOD_STANDING`); credit is left (else `422 AI_CREDIT_REQUIRED`, `details[].can_buy`). An
    answer that stops at the caller's own `max_output_tokens` before it finishes (a reasoning model can
    spend a small cap thinking) answers `422` with `details[]` `{field: max_output_tokens, maximum}` and
    a `failure` of class `refused`, code `output_cap_reached` (`aiError.outputCapReached`): raise the
    cap and send it again. Any other failed model call answers `503` with a `failure` whose class is
    `our_fault` and names no supplier. Neither charges anything. At most 64 messages of 32,000
    characters; `max_output_tokens` 1 to 4,096 (default 2,048). A reasoning model's thinking is off
    unless `reasoning` is `true`; opted in, the thinking counts against `max_output_tokens` and every
    token is billed. Requires `sites.create`.

    Args:
        body (AiInferenceChatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiInferenceReply | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AiInferenceChatRequest,
) -> Response[AiInferenceReply | Error]:
    """Run one chat completion on an open model, paid from Zinn® AI credits.

     Serverless AI inference for Zinn® AI Hosting plans (every AI Hosting plan grants
    `serverless_inference`). Runs in the request, on actual tokens, billed from the org's Zinn® AI
    credits: plan-included credits first spend here (this is an AI Hosting surface), then bought top-up
    credit. The platform's small daily included allowance never funds it, and a customer's own provider
    key is not used.

    Gates, each before anything is sent or charged: the plan grants `serverless_inference` (else `422
    FEATURE_NOT_INCLUDED`); the model is offered and priced (else `422`,
    `refusal.aiInference.unknownModel`); the org is in good standing (else `422
    AI_NOT_IN_GOOD_STANDING`); credit is left (else `422 AI_CREDIT_REQUIRED`, `details[].can_buy`). An
    answer that stops at the caller's own `max_output_tokens` before it finishes (a reasoning model can
    spend a small cap thinking) answers `422` with `details[]` `{field: max_output_tokens, maximum}` and
    a `failure` of class `refused`, code `output_cap_reached` (`aiError.outputCapReached`): raise the
    cap and send it again. Any other failed model call answers `503` with a `failure` whose class is
    `our_fault` and names no supplier. Neither charges anything. At most 64 messages of 32,000
    characters; `max_output_tokens` 1 to 4,096 (default 2,048). A reasoning model's thinking is off
    unless `reasoning` is `true`; opted in, the thinking counts against `max_output_tokens` and every
    token is billed. Requires `sites.create`.

    Args:
        body (AiInferenceChatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiInferenceReply | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AiInferenceChatRequest,
) -> AiInferenceReply | Error | None:
    """Run one chat completion on an open model, paid from Zinn® AI credits.

     Serverless AI inference for Zinn® AI Hosting plans (every AI Hosting plan grants
    `serverless_inference`). Runs in the request, on actual tokens, billed from the org's Zinn® AI
    credits: plan-included credits first spend here (this is an AI Hosting surface), then bought top-up
    credit. The platform's small daily included allowance never funds it, and a customer's own provider
    key is not used.

    Gates, each before anything is sent or charged: the plan grants `serverless_inference` (else `422
    FEATURE_NOT_INCLUDED`); the model is offered and priced (else `422`,
    `refusal.aiInference.unknownModel`); the org is in good standing (else `422
    AI_NOT_IN_GOOD_STANDING`); credit is left (else `422 AI_CREDIT_REQUIRED`, `details[].can_buy`). An
    answer that stops at the caller's own `max_output_tokens` before it finishes (a reasoning model can
    spend a small cap thinking) answers `422` with `details[]` `{field: max_output_tokens, maximum}` and
    a `failure` of class `refused`, code `output_cap_reached` (`aiError.outputCapReached`): raise the
    cap and send it again. Any other failed model call answers `503` with a `failure` whose class is
    `our_fault` and names no supplier. Neither charges anything. At most 64 messages of 32,000
    characters; `max_output_tokens` 1 to 4,096 (default 2,048). A reasoning model's thinking is off
    unless `reasoning` is `true`; opted in, the thinking counts against `max_output_tokens` and every
    token is billed. Requires `sites.create`.

    Args:
        body (AiInferenceChatRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiInferenceReply | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
