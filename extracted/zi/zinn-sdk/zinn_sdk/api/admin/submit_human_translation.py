from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.human_translation_result import HumanTranslationResult
from ...models.human_translation_submission import HumanTranslationSubmission
from ...types import Response


def _get_kwargs(
    translation_id: UUID,
    *,
    body: HumanTranslationSubmission,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/i18n/human-queue/{translation_id}".format(
            translation_id=quote(str(translation_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HumanTranslationResult | None:
    if response.status_code == 200:
        response_200 = HumanTranslationResult.from_dict(response.json())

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
) -> Response[Error | HumanTranslationResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: HumanTranslationSubmission,
) -> Response[Error | HumanTranslationResult]:
    """Write a translation by hand for a refused string (staff).

     Stores a person's translation through the ordinary pipeline, so the row becomes indistinguishable
    from a machine one to every consumer — same `text`, same `source_hash`, same `up_to_date` status.
    There is deliberately no second serving path for hand translations.

    `source_hash` is stamped from the string's **current** hash, so a later edit to the English source
    marks this stale exactly as it would a machine translation. A hand translation of superseded copy
    going stale is correct: the alternative is a legal clause frozen in 57 languages against wording
    nobody has read.

    Requires staff + `translations.human_translate` — its own permission, not
    `translations.retranslate`. That one spends LLM budget; this one decides what 57 locales render,
    with no model and no review between the operator and the page.

    On our own surfaces a Simplified Chinese row (`zh`, `zh_CN`, `zh-SG`, `zh-Hans`) is stored with
    帐户/帐号 written 账户/账号, the same rule as the translation store and the repository hand-back (docs/28,
    ZHDASH). Seller and customer copy (`listing_copy`, `site_content`) and Traditional locales keep the
    text as typed.

    Args:
        translation_id (UUID):
        body (HumanTranslationSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HumanTranslationResult]
    """

    kwargs = _get_kwargs(
        translation_id=translation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: HumanTranslationSubmission,
) -> Error | HumanTranslationResult | None:
    """Write a translation by hand for a refused string (staff).

     Stores a person's translation through the ordinary pipeline, so the row becomes indistinguishable
    from a machine one to every consumer — same `text`, same `source_hash`, same `up_to_date` status.
    There is deliberately no second serving path for hand translations.

    `source_hash` is stamped from the string's **current** hash, so a later edit to the English source
    marks this stale exactly as it would a machine translation. A hand translation of superseded copy
    going stale is correct: the alternative is a legal clause frozen in 57 languages against wording
    nobody has read.

    Requires staff + `translations.human_translate` — its own permission, not
    `translations.retranslate`. That one spends LLM budget; this one decides what 57 locales render,
    with no model and no review between the operator and the page.

    On our own surfaces a Simplified Chinese row (`zh`, `zh_CN`, `zh-SG`, `zh-Hans`) is stored with
    帐户/帐号 written 账户/账号, the same rule as the translation store and the repository hand-back (docs/28,
    ZHDASH). Seller and customer copy (`listing_copy`, `site_content`) and Traditional locales keep the
    text as typed.

    Args:
        translation_id (UUID):
        body (HumanTranslationSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HumanTranslationResult
    """

    return sync_detailed(
        translation_id=translation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: HumanTranslationSubmission,
) -> Response[Error | HumanTranslationResult]:
    """Write a translation by hand for a refused string (staff).

     Stores a person's translation through the ordinary pipeline, so the row becomes indistinguishable
    from a machine one to every consumer — same `text`, same `source_hash`, same `up_to_date` status.
    There is deliberately no second serving path for hand translations.

    `source_hash` is stamped from the string's **current** hash, so a later edit to the English source
    marks this stale exactly as it would a machine translation. A hand translation of superseded copy
    going stale is correct: the alternative is a legal clause frozen in 57 languages against wording
    nobody has read.

    Requires staff + `translations.human_translate` — its own permission, not
    `translations.retranslate`. That one spends LLM budget; this one decides what 57 locales render,
    with no model and no review between the operator and the page.

    On our own surfaces a Simplified Chinese row (`zh`, `zh_CN`, `zh-SG`, `zh-Hans`) is stored with
    帐户/帐号 written 账户/账号, the same rule as the translation store and the repository hand-back (docs/28,
    ZHDASH). Seller and customer copy (`listing_copy`, `site_content`) and Traditional locales keep the
    text as typed.

    Args:
        translation_id (UUID):
        body (HumanTranslationSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HumanTranslationResult]
    """

    kwargs = _get_kwargs(
        translation_id=translation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    translation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: HumanTranslationSubmission,
) -> Error | HumanTranslationResult | None:
    """Write a translation by hand for a refused string (staff).

     Stores a person's translation through the ordinary pipeline, so the row becomes indistinguishable
    from a machine one to every consumer — same `text`, same `source_hash`, same `up_to_date` status.
    There is deliberately no second serving path for hand translations.

    `source_hash` is stamped from the string's **current** hash, so a later edit to the English source
    marks this stale exactly as it would a machine translation. A hand translation of superseded copy
    going stale is correct: the alternative is a legal clause frozen in 57 languages against wording
    nobody has read.

    Requires staff + `translations.human_translate` — its own permission, not
    `translations.retranslate`. That one spends LLM budget; this one decides what 57 locales render,
    with no model and no review between the operator and the page.

    On our own surfaces a Simplified Chinese row (`zh`, `zh_CN`, `zh-SG`, `zh-Hans`) is stored with
    帐户/帐号 written 账户/账号, the same rule as the translation store and the repository hand-back (docs/28,
    ZHDASH). Seller and customer copy (`listing_copy`, `site_content`) and Traditional locales keep the
    text as typed.

    Args:
        translation_id (UUID):
        body (HumanTranslationSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HumanTranslationResult
    """

    return (
        await asyncio_detailed(
            translation_id=translation_id,
            client=client,
            body=body,
        )
    ).parsed
