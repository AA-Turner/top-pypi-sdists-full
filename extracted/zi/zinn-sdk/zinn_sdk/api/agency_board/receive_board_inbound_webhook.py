from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.board_inbound_accepted import BoardInboundAccepted
from ...models.board_inbound_payload import BoardInboundPayload
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    endpoint_key: str,
    *,
    body: BoardInboundPayload,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-hooks/{endpoint_key}".format(
            endpoint_key=quote(str(endpoint_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BoardInboundAccepted | Error | None:
    if response.status_code == 200:
        response_200 = BoardInboundAccepted.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = BoardInboundAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BoardInboundAccepted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundPayload,
) -> Response[BoardInboundAccepted | Error]:
    """The public inbound door — n8n, Zapier, Make, GitHub.

     **Unauthenticated by design: the HMAC signature IS the authentication**, exactly as
    `/v1/webhooks/stripe` is. Send `X-Zinn-Signature: sha256=<hmac-sha256 over "<timestamp>.<raw
    body>">` and `X-Zinn-Timestamp` (unix seconds, within five minutes of now), signed with the
    endpoint's secret.

    The body must be a JSON object. Five top-level values — `event`, `status`, `title`, `body`, `ref` —
    are projected into the rule's condition surface as `payload_*`, so a rule can branch on them.
    Anything else in the body is stored in the request log and is not conditionable.

    ⛔ An unknown endpoint key and a bad signature both answer **404 with the same body**, deliberately:
    distinguishing them would turn this into an oracle for whether a key exists. The endpoint's OWNER
    sees the real reason on their own screen.

    Args:
        endpoint_key (str):
        body (BoardInboundPayload): Any JSON object. `event`, `status`, `title`, `body` and `ref`
            are projected into the rule's condition surface as `payload_*`; everything else is logged
            and is not conditionable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardInboundAccepted | Error]
    """

    kwargs = _get_kwargs(
        endpoint_key=endpoint_key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundPayload,
) -> BoardInboundAccepted | Error | None:
    """The public inbound door — n8n, Zapier, Make, GitHub.

     **Unauthenticated by design: the HMAC signature IS the authentication**, exactly as
    `/v1/webhooks/stripe` is. Send `X-Zinn-Signature: sha256=<hmac-sha256 over "<timestamp>.<raw
    body>">` and `X-Zinn-Timestamp` (unix seconds, within five minutes of now), signed with the
    endpoint's secret.

    The body must be a JSON object. Five top-level values — `event`, `status`, `title`, `body`, `ref` —
    are projected into the rule's condition surface as `payload_*`, so a rule can branch on them.
    Anything else in the body is stored in the request log and is not conditionable.

    ⛔ An unknown endpoint key and a bad signature both answer **404 with the same body**, deliberately:
    distinguishing them would turn this into an oracle for whether a key exists. The endpoint's OWNER
    sees the real reason on their own screen.

    Args:
        endpoint_key (str):
        body (BoardInboundPayload): Any JSON object. `event`, `status`, `title`, `body` and `ref`
            are projected into the rule's condition surface as `payload_*`; everything else is logged
            and is not conditionable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardInboundAccepted | Error
    """

    return sync_detailed(
        endpoint_key=endpoint_key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundPayload,
) -> Response[BoardInboundAccepted | Error]:
    """The public inbound door — n8n, Zapier, Make, GitHub.

     **Unauthenticated by design: the HMAC signature IS the authentication**, exactly as
    `/v1/webhooks/stripe` is. Send `X-Zinn-Signature: sha256=<hmac-sha256 over "<timestamp>.<raw
    body>">` and `X-Zinn-Timestamp` (unix seconds, within five minutes of now), signed with the
    endpoint's secret.

    The body must be a JSON object. Five top-level values — `event`, `status`, `title`, `body`, `ref` —
    are projected into the rule's condition surface as `payload_*`, so a rule can branch on them.
    Anything else in the body is stored in the request log and is not conditionable.

    ⛔ An unknown endpoint key and a bad signature both answer **404 with the same body**, deliberately:
    distinguishing them would turn this into an oracle for whether a key exists. The endpoint's OWNER
    sees the real reason on their own screen.

    Args:
        endpoint_key (str):
        body (BoardInboundPayload): Any JSON object. `event`, `status`, `title`, `body` and `ref`
            are projected into the rule's condition surface as `payload_*`; everything else is logged
            and is not conditionable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoardInboundAccepted | Error]
    """

    kwargs = _get_kwargs(
        endpoint_key=endpoint_key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    endpoint_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: BoardInboundPayload,
) -> BoardInboundAccepted | Error | None:
    """The public inbound door — n8n, Zapier, Make, GitHub.

     **Unauthenticated by design: the HMAC signature IS the authentication**, exactly as
    `/v1/webhooks/stripe` is. Send `X-Zinn-Signature: sha256=<hmac-sha256 over "<timestamp>.<raw
    body>">` and `X-Zinn-Timestamp` (unix seconds, within five minutes of now), signed with the
    endpoint's secret.

    The body must be a JSON object. Five top-level values — `event`, `status`, `title`, `body`, `ref` —
    are projected into the rule's condition surface as `payload_*`, so a rule can branch on them.
    Anything else in the body is stored in the request log and is not conditionable.

    ⛔ An unknown endpoint key and a bad signature both answer **404 with the same body**, deliberately:
    distinguishing them would turn this into an oracle for whether a key exists. The endpoint's OWNER
    sees the real reason on their own screen.

    Args:
        endpoint_key (str):
        body (BoardInboundPayload): Any JSON object. `event`, `status`, `title`, `body` and `ref`
            are projected into the rule's condition surface as `payload_*`; everything else is logged
            and is not conditionable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoardInboundAccepted | Error
    """

    return (
        await asyncio_detailed(
            endpoint_key=endpoint_key,
            client=client,
            body=body,
        )
    ).parsed
