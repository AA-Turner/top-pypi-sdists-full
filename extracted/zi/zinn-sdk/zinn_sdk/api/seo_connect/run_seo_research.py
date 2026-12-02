from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_seo_research_response_202 import RunSeoResearchResponse202
from ...models.run_seo_research_tool import RunSeoResearchTool
from ...models.seo_research_input import SeoResearchInput
from ...types import UNSET, Response, Unset


def _get_kwargs(
    tool: RunSeoResearchTool,
    *,
    body: SeoResearchInput | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/research/{tool}".format(
            tool=quote(str(tool), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RunSeoResearchResponse202 | None:
    if response.status_code == 202:
        response_202 = RunSeoResearchResponse202.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RunSeoResearchResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tool: RunSeoResearchTool,
    *,
    client: AuthenticatedClient,
    body: SeoResearchInput | Unset = UNSET,
) -> Response[Error | RunSeoResearchResponse202]:
    """Run one research report on the site. Spends credits when the plan lacks it.

     The same run as `runVisibilityAudit` (`keyword_research`, `domain_score`, `competitors`) on the
    site's own target, with the same refusals, workflow id and audit row; read the result from
    `listVisibilityAudits`. When the organization's plan does not include the product it is pay-per-use
    (one `keyword_list` or `domain_report` unit), needs `seo.spend`, and does NOT add the product to the
    site's schedule — one question is not a subscription.

    Args:
        tool (RunSeoResearchTool):
        body (SeoResearchInput | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunSeoResearchResponse202]
    """

    kwargs = _get_kwargs(
        tool=tool,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tool: RunSeoResearchTool,
    *,
    client: AuthenticatedClient,
    body: SeoResearchInput | Unset = UNSET,
) -> Error | RunSeoResearchResponse202 | None:
    """Run one research report on the site. Spends credits when the plan lacks it.

     The same run as `runVisibilityAudit` (`keyword_research`, `domain_score`, `competitors`) on the
    site's own target, with the same refusals, workflow id and audit row; read the result from
    `listVisibilityAudits`. When the organization's plan does not include the product it is pay-per-use
    (one `keyword_list` or `domain_report` unit), needs `seo.spend`, and does NOT add the product to the
    site's schedule — one question is not a subscription.

    Args:
        tool (RunSeoResearchTool):
        body (SeoResearchInput | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunSeoResearchResponse202
    """

    return sync_detailed(
        tool=tool,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tool: RunSeoResearchTool,
    *,
    client: AuthenticatedClient,
    body: SeoResearchInput | Unset = UNSET,
) -> Response[Error | RunSeoResearchResponse202]:
    """Run one research report on the site. Spends credits when the plan lacks it.

     The same run as `runVisibilityAudit` (`keyword_research`, `domain_score`, `competitors`) on the
    site's own target, with the same refusals, workflow id and audit row; read the result from
    `listVisibilityAudits`. When the organization's plan does not include the product it is pay-per-use
    (one `keyword_list` or `domain_report` unit), needs `seo.spend`, and does NOT add the product to the
    site's schedule — one question is not a subscription.

    Args:
        tool (RunSeoResearchTool):
        body (SeoResearchInput | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunSeoResearchResponse202]
    """

    kwargs = _get_kwargs(
        tool=tool,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tool: RunSeoResearchTool,
    *,
    client: AuthenticatedClient,
    body: SeoResearchInput | Unset = UNSET,
) -> Error | RunSeoResearchResponse202 | None:
    """Run one research report on the site. Spends credits when the plan lacks it.

     The same run as `runVisibilityAudit` (`keyword_research`, `domain_score`, `competitors`) on the
    site's own target, with the same refusals, workflow id and audit row; read the result from
    `listVisibilityAudits`. When the organization's plan does not include the product it is pay-per-use
    (one `keyword_list` or `domain_report` unit), needs `seo.spend`, and does NOT add the product to the
    site's schedule — one question is not a subscription.

    Args:
        tool (RunSeoResearchTool):
        body (SeoResearchInput | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunSeoResearchResponse202
    """

    return (
        await asyncio_detailed(
            tool=tool,
            client=client,
            body=body,
        )
    ).parsed
