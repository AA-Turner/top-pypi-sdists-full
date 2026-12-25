from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_link_preview_json_body import GetLinkPreviewJsonBody
from ...models.get_link_preview_response_200 import GetLinkPreviewResponse200
from ...types import Response


def _get_kwargs(
    workspace: str,
    *,
    json_body: GetLinkPreviewJsonBody,
) -> Dict[str, Any]:
    pass

    json_json_body = json_body.to_dict()

    return {
        "method": "post",
        "url": "/w/{workspace}/link_preview".format(
            workspace=workspace,
        ),
        "json": json_json_body,
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetLinkPreviewResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetLinkPreviewResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetLinkPreviewResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_body: GetLinkPreviewJsonBody,
) -> Response[GetLinkPreviewResponse200]:
    """get the title and description of a public web page

     Fetches the page from the Windmill server, refusing private addresses at every redirect, and reads
    its Open Graph tags, falling back to its title and meta description. A page that cannot be previewed
    returns an empty object. Results are cached for an hour. The URL is sent in the body so that it
    stays out of request logs.

    Args:
        workspace (str):
        json_body (GetLinkPreviewJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetLinkPreviewResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        json_body=json_body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_body: GetLinkPreviewJsonBody,
) -> Optional[GetLinkPreviewResponse200]:
    """get the title and description of a public web page

     Fetches the page from the Windmill server, refusing private addresses at every redirect, and reads
    its Open Graph tags, falling back to its title and meta description. A page that cannot be previewed
    returns an empty object. Results are cached for an hour. The URL is sent in the body so that it
    stays out of request logs.

    Args:
        workspace (str):
        json_body (GetLinkPreviewJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetLinkPreviewResponse200
    """

    return sync_detailed(
        workspace=workspace,
        client=client,
        json_body=json_body,
    ).parsed


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_body: GetLinkPreviewJsonBody,
) -> Response[GetLinkPreviewResponse200]:
    """get the title and description of a public web page

     Fetches the page from the Windmill server, refusing private addresses at every redirect, and reads
    its Open Graph tags, falling back to its title and meta description. A page that cannot be previewed
    returns an empty object. Results are cached for an hour. The URL is sent in the body so that it
    stays out of request logs.

    Args:
        workspace (str):
        json_body (GetLinkPreviewJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetLinkPreviewResponse200]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        json_body=json_body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_body: GetLinkPreviewJsonBody,
) -> Optional[GetLinkPreviewResponse200]:
    """get the title and description of a public web page

     Fetches the page from the Windmill server, refusing private addresses at every redirect, and reads
    its Open Graph tags, falling back to its title and meta description. A page that cannot be previewed
    returns an empty object. Results are cached for an hour. The URL is sent in the body so that it
    stays out of request logs.

    Args:
        workspace (str):
        json_body (GetLinkPreviewJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetLinkPreviewResponse200
    """

    return (
        await asyncio_detailed(
            workspace=workspace,
            client=client,
            json_body=json_body,
        )
    ).parsed
