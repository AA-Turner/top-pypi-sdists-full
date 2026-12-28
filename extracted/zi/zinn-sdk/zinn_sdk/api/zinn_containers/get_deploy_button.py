from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_button_snippets import DeployButtonSnippets
from ...models.get_deploy_button_response_400 import GetDeployButtonResponse400
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    repo: str,
    lang: str | Unset = UNSET,
    ref: str | Unset = UNSET,
    from_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["repo"] = repo

    params["lang"] = lang

    params["ref"] = ref

    params["from"] = from_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/deploy/button",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeployButtonSnippets | GetDeployButtonResponse400 | None:
    if response.status_code == 200:
        response_200 = DeployButtonSnippets.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = GetDeployButtonResponse400.from_dict(response.json())

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeployButtonSnippets | GetDeployButtonResponse400]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    repo: str,
    lang: str | Unset = UNSET,
    ref: str | Unset = UNSET,
    from_: str | Unset = UNSET,
) -> Response[DeployButtonSnippets | GetDeployButtonResponse400]:
    """Paste-ready "Deploy to Zinn®" button snippets for a repository.

     Markdown, HTML and the bare link for a public or private Git repository's README. A visitor who
    clicks the button opens the Zinn® Deploy create form with the repository filled in (signing in or up
    first) and the app is built with `zinn:auto`. Anonymous: it only reformats the address it was given.
    Refuses an address that is not https, carries a username or token, or names no repository.

    Args:
        repo (str):  Example: https://github.com/acme/shop.
        lang (str | Unset):  Example: en.
        ref (str | Unset):  Example: ZABCDEFGH2.
        from_ (str | Unset):  Example: lovable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployButtonSnippets | GetDeployButtonResponse400]
    """

    kwargs = _get_kwargs(
        repo=repo,
        lang=lang,
        ref=ref,
        from_=from_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    repo: str,
    lang: str | Unset = UNSET,
    ref: str | Unset = UNSET,
    from_: str | Unset = UNSET,
) -> DeployButtonSnippets | GetDeployButtonResponse400 | None:
    """Paste-ready "Deploy to Zinn®" button snippets for a repository.

     Markdown, HTML and the bare link for a public or private Git repository's README. A visitor who
    clicks the button opens the Zinn® Deploy create form with the repository filled in (signing in or up
    first) and the app is built with `zinn:auto`. Anonymous: it only reformats the address it was given.
    Refuses an address that is not https, carries a username or token, or names no repository.

    Args:
        repo (str):  Example: https://github.com/acme/shop.
        lang (str | Unset):  Example: en.
        ref (str | Unset):  Example: ZABCDEFGH2.
        from_ (str | Unset):  Example: lovable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployButtonSnippets | GetDeployButtonResponse400
    """

    return sync_detailed(
        client=client,
        repo=repo,
        lang=lang,
        ref=ref,
        from_=from_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    repo: str,
    lang: str | Unset = UNSET,
    ref: str | Unset = UNSET,
    from_: str | Unset = UNSET,
) -> Response[DeployButtonSnippets | GetDeployButtonResponse400]:
    """Paste-ready "Deploy to Zinn®" button snippets for a repository.

     Markdown, HTML and the bare link for a public or private Git repository's README. A visitor who
    clicks the button opens the Zinn® Deploy create form with the repository filled in (signing in or up
    first) and the app is built with `zinn:auto`. Anonymous: it only reformats the address it was given.
    Refuses an address that is not https, carries a username or token, or names no repository.

    Args:
        repo (str):  Example: https://github.com/acme/shop.
        lang (str | Unset):  Example: en.
        ref (str | Unset):  Example: ZABCDEFGH2.
        from_ (str | Unset):  Example: lovable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeployButtonSnippets | GetDeployButtonResponse400]
    """

    kwargs = _get_kwargs(
        repo=repo,
        lang=lang,
        ref=ref,
        from_=from_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    repo: str,
    lang: str | Unset = UNSET,
    ref: str | Unset = UNSET,
    from_: str | Unset = UNSET,
) -> DeployButtonSnippets | GetDeployButtonResponse400 | None:
    """Paste-ready "Deploy to Zinn®" button snippets for a repository.

     Markdown, HTML and the bare link for a public or private Git repository's README. A visitor who
    clicks the button opens the Zinn® Deploy create form with the repository filled in (signing in or up
    first) and the app is built with `zinn:auto`. Anonymous: it only reformats the address it was given.
    Refuses an address that is not https, carries a username or token, or names no repository.

    Args:
        repo (str):  Example: https://github.com/acme/shop.
        lang (str | Unset):  Example: en.
        ref (str | Unset):  Example: ZABCDEFGH2.
        from_ (str | Unset):  Example: lovable.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeployButtonSnippets | GetDeployButtonResponse400
    """

    return (
        await asyncio_detailed(
            client=client,
            repo=repo,
            lang=lang,
            ref=ref,
            from_=from_,
        )
    ).parsed
