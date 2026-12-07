from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_pro_licence import SeoProLicence
from ...models.verify_seo_pro_licence_body import VerifySeoProLicenceBody
from ...types import Response


def _get_kwargs(
    *,
    body: VerifySeoProLicenceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/pro-licence",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoProLicence | None:
    if response.status_code == 200:
        response_200 = SeoProLicence.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProLicence]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: VerifySeoProLicenceBody,
) -> Response[Error | SeoProLicence]:
    """Have the engine verify the site's Zinn® SEO Pro licence with Freemius.

     The plugin sends its Freemius install and licence ids, never a plan: the engine reads the install,
    the licence and the plan from Freemius itself. The licence counts only when Freemius verifies it, it
    is not a trial, and the install's URL is this connected site (`www.` ignored). Any other answer
    clears the stored licence at once and returns `verified: false` with a machine `reason`
    (`licence_other_site`, `install_not_found`, `licence_not_on_install`, `licence_cancelled`,
    `licence_expired`, `plan_unknown`, `vendor_unreachable`, ...) the plugin words. Exception: when
    Freemius could not be asked (`vendor_error`, `vendor_unreachable`, `no_credentials`) about the SAME
    install and licence ids, the last definite verdict is kept (it still lapses 26 h after it was
    verified). The plugin re-posts about daily. Needs `seo.read`.

    Args:
        body (VerifySeoProLicenceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProLicence]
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
    body: VerifySeoProLicenceBody,
) -> Error | SeoProLicence | None:
    """Have the engine verify the site's Zinn® SEO Pro licence with Freemius.

     The plugin sends its Freemius install and licence ids, never a plan: the engine reads the install,
    the licence and the plan from Freemius itself. The licence counts only when Freemius verifies it, it
    is not a trial, and the install's URL is this connected site (`www.` ignored). Any other answer
    clears the stored licence at once and returns `verified: false` with a machine `reason`
    (`licence_other_site`, `install_not_found`, `licence_not_on_install`, `licence_cancelled`,
    `licence_expired`, `plan_unknown`, `vendor_unreachable`, ...) the plugin words. Exception: when
    Freemius could not be asked (`vendor_error`, `vendor_unreachable`, `no_credentials`) about the SAME
    install and licence ids, the last definite verdict is kept (it still lapses 26 h after it was
    verified). The plugin re-posts about daily. Needs `seo.read`.

    Args:
        body (VerifySeoProLicenceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProLicence
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: VerifySeoProLicenceBody,
) -> Response[Error | SeoProLicence]:
    """Have the engine verify the site's Zinn® SEO Pro licence with Freemius.

     The plugin sends its Freemius install and licence ids, never a plan: the engine reads the install,
    the licence and the plan from Freemius itself. The licence counts only when Freemius verifies it, it
    is not a trial, and the install's URL is this connected site (`www.` ignored). Any other answer
    clears the stored licence at once and returns `verified: false` with a machine `reason`
    (`licence_other_site`, `install_not_found`, `licence_not_on_install`, `licence_cancelled`,
    `licence_expired`, `plan_unknown`, `vendor_unreachable`, ...) the plugin words. Exception: when
    Freemius could not be asked (`vendor_error`, `vendor_unreachable`, `no_credentials`) about the SAME
    install and licence ids, the last definite verdict is kept (it still lapses 26 h after it was
    verified). The plugin re-posts about daily. Needs `seo.read`.

    Args:
        body (VerifySeoProLicenceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProLicence]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: VerifySeoProLicenceBody,
) -> Error | SeoProLicence | None:
    """Have the engine verify the site's Zinn® SEO Pro licence with Freemius.

     The plugin sends its Freemius install and licence ids, never a plan: the engine reads the install,
    the licence and the plan from Freemius itself. The licence counts only when Freemius verifies it, it
    is not a trial, and the install's URL is this connected site (`www.` ignored). Any other answer
    clears the stored licence at once and returns `verified: false` with a machine `reason`
    (`licence_other_site`, `install_not_found`, `licence_not_on_install`, `licence_cancelled`,
    `licence_expired`, `plan_unknown`, `vendor_unreachable`, ...) the plugin words. Exception: when
    Freemius could not be asked (`vendor_error`, `vendor_unreachable`, `no_credentials`) about the SAME
    install and licence ids, the last definite verdict is kept (it still lapses 26 h after it was
    verified). The plugin re-posts about daily. Needs `seo.read`.

    Args:
        body (VerifySeoProLicenceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProLicence
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
