from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_ai_complete_input import PluginAiCompleteInput
from ...models.plugin_ai_complete_result import PluginAiCompleteResult
from ...types import Response


def _get_kwargs(
    *,
    body: PluginAiCompleteInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/plugin-ai/complete",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginAiCompleteResult | None:
    if response.status_code == 200:
        response_200 = PluginAiCompleteResult.from_dict(response.json())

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
) -> Response[Error | PluginAiCompleteResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PluginAiCompleteInput,
) -> Response[Error | PluginAiCompleteResult]:
    """Run the Zinn® SEO plugin's AI on Zinn® credits. Spends credits.

     The alternative to the site owner's own AI key in the plugin (zs-197): up to 20 independent requests
    in one call, run concurrently, each metered on the one Zinn® AI meter (surface `plugin_ai`) and
    debited from the connected site's org — filed against the site, so its monthly limit and the agency
    overview count it. A request that fails is reported in place (`ok: false` with a `failure`) and
    charged nothing; the others still return. A `schema` (a JSON object schema) asks for a structured
    answer, returned as `data`. The model is the cheapest one we have verified and can price. Needs the
    `seo.spend` scope.

    Refused before anything is sent or spent (`403`, with a `failure` of class `refused`): no Zinn®
    credit (the app's free daily allowance is never used by the plugin), the site's monthly limit, or an
    account not in good standing. When EVERY request failed, `503` with the `failure` of the first:
    `provider_outage` names the AI vendor and its status page; `our_fault` names nobody.

    Args:
        body (PluginAiCompleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginAiCompleteResult]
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
    client: AuthenticatedClient,
    body: PluginAiCompleteInput,
) -> Error | PluginAiCompleteResult | None:
    """Run the Zinn® SEO plugin's AI on Zinn® credits. Spends credits.

     The alternative to the site owner's own AI key in the plugin (zs-197): up to 20 independent requests
    in one call, run concurrently, each metered on the one Zinn® AI meter (surface `plugin_ai`) and
    debited from the connected site's org — filed against the site, so its monthly limit and the agency
    overview count it. A request that fails is reported in place (`ok: false` with a `failure`) and
    charged nothing; the others still return. A `schema` (a JSON object schema) asks for a structured
    answer, returned as `data`. The model is the cheapest one we have verified and can price. Needs the
    `seo.spend` scope.

    Refused before anything is sent or spent (`403`, with a `failure` of class `refused`): no Zinn®
    credit (the app's free daily allowance is never used by the plugin), the site's monthly limit, or an
    account not in good standing. When EVERY request failed, `503` with the `failure` of the first:
    `provider_outage` names the AI vendor and its status page; `our_fault` names nobody.

    Args:
        body (PluginAiCompleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginAiCompleteResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PluginAiCompleteInput,
) -> Response[Error | PluginAiCompleteResult]:
    """Run the Zinn® SEO plugin's AI on Zinn® credits. Spends credits.

     The alternative to the site owner's own AI key in the plugin (zs-197): up to 20 independent requests
    in one call, run concurrently, each metered on the one Zinn® AI meter (surface `plugin_ai`) and
    debited from the connected site's org — filed against the site, so its monthly limit and the agency
    overview count it. A request that fails is reported in place (`ok: false` with a `failure`) and
    charged nothing; the others still return. A `schema` (a JSON object schema) asks for a structured
    answer, returned as `data`. The model is the cheapest one we have verified and can price. Needs the
    `seo.spend` scope.

    Refused before anything is sent or spent (`403`, with a `failure` of class `refused`): no Zinn®
    credit (the app's free daily allowance is never used by the plugin), the site's monthly limit, or an
    account not in good standing. When EVERY request failed, `503` with the `failure` of the first:
    `provider_outage` names the AI vendor and its status page; `our_fault` names nobody.

    Args:
        body (PluginAiCompleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginAiCompleteResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: PluginAiCompleteInput,
) -> Error | PluginAiCompleteResult | None:
    """Run the Zinn® SEO plugin's AI on Zinn® credits. Spends credits.

     The alternative to the site owner's own AI key in the plugin (zs-197): up to 20 independent requests
    in one call, run concurrently, each metered on the one Zinn® AI meter (surface `plugin_ai`) and
    debited from the connected site's org — filed against the site, so its monthly limit and the agency
    overview count it. A request that fails is reported in place (`ok: false` with a `failure`) and
    charged nothing; the others still return. A `schema` (a JSON object schema) asks for a structured
    answer, returned as `data`. The model is the cheapest one we have verified and can price. Needs the
    `seo.spend` scope.

    Refused before anything is sent or spent (`403`, with a `failure` of class `refused`): no Zinn®
    credit (the app's free daily allowance is never used by the plugin), the site's monthly limit, or an
    account not in good standing. When EVERY request failed, `503` with the `failure` of the first:
    `provider_outage` names the AI vendor and its status page; `our_fault` names nobody.

    Args:
        body (PluginAiCompleteInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginAiCompleteResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
