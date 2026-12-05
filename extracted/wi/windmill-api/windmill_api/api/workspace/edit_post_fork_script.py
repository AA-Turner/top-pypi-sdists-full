from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.edit_post_fork_script_json_body import EditPostForkScriptJsonBody
from ...types import Response


def _get_kwargs(
    workspace: str,
    *,
    json_body: EditPostForkScriptJsonBody,
) -> Dict[str, Any]:
    pass

    json_json_body = json_body.to_dict()

    return {
        "method": "post",
        "url": "/w/{workspace}/workspaces/edit_post_fork_script".format(
            workspace=workspace,
        ),
        "json": json_json_body,
    }


def _parse_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Optional[Any]:
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: Union[AuthenticatedClient, Client], response: httpx.Response) -> Response[Any]:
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
    json_body: EditPostForkScriptJsonBody,
) -> Response[Any]:
    """set the script or flow every new fork of this workspace runs

     Every fork created from this workspace then runs it in itself, with no arguments, once its data
    tables are copied, as the group `g/post_fork_script` (created with no access; grant it what the
    script needs), or as the user a script is set to run as. It is not checked to exist when saved: a
    fork that lacks it reports a warning instead of running it. The fork is kept whatever the script
    does. The setting is copied into each fork, so forks of a fork run it too. Workspace-admin gated.

    Args:
        workspace (str):
        json_body (EditPostForkScriptJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        json_body=json_body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    workspace: str,
    *,
    client: Union[AuthenticatedClient, Client],
    json_body: EditPostForkScriptJsonBody,
) -> Response[Any]:
    """set the script or flow every new fork of this workspace runs

     Every fork created from this workspace then runs it in itself, with no arguments, once its data
    tables are copied, as the group `g/post_fork_script` (created with no access; grant it what the
    script needs), or as the user a script is set to run as. It is not checked to exist when saved: a
    fork that lacks it reports a warning instead of running it. The fork is kept whatever the script
    does. The setting is copied into each fork, so forks of a fork run it too. Workspace-admin gated.

    Args:
        workspace (str):
        json_body (EditPostForkScriptJsonBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        workspace=workspace,
        json_body=json_body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
