from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_form_parts import SiteFormParts
from ...models.site_form_result import SiteFormResult
from ...models.site_form_submission import SiteFormSubmission
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SiteFormSubmission | SiteFormParts | SiteFormSubmission | Unset = UNSET,
    origin: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(origin, Unset):
        headers["Origin"] = str(origin)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/site-forms/submit",
    }

    if isinstance(body, SiteFormSubmission):
        _kwargs["data"] = body.to_dict()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if isinstance(body, SiteFormParts):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"
    if isinstance(body, SiteFormSubmission):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | SiteFormResult | None:
    if response.status_code == 200:
        response_200 = SiteFormResult.from_dict(response.json())

        return response_200

    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 400:
        response_400 = SiteFormResult.from_dict(response.json())

        return response_400

    if response.status_code == 403:
        response_403 = SiteFormResult.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = SiteFormResult.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | SiteFormResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteFormSubmission | SiteFormParts | SiteFormSubmission | Unset = UNSET,
    origin: str | Unset = UNSET,
) -> Response[Any | Error | SiteFormResult]:
    """Send a static site's form to a mailbox on that site's own domain.

     **Anonymous** — the house form backend for a STATIC site we host. A plain HTML `<form
    method="post">` on the site posts here; the engine e-mails the answers to `<_to>@<the site's
    domain>` with the visitor as `Reply-To`, sends the visitor a short confirmation, and **stores
    nothing**.

    ⛔ The site is the one serving the request's `Origin` (else `Referer`) host, and the recipient must
    be an ACTIVE, receiving mailbox on that site's own domain in the SAME org — never any other address.
    A Cloudflare Turnstile token (`cf-turnstile-response`) is verified against the site's OWN widget; no
    widget, no form. A filled honeypot (`_website`) is accepted silently and sends nothing. Charged
    against a fail-closed per-IP and global budget before the body is parsed.

    A browser form gets a `303` back to the same site: `_next?sent=1` on success,
    `_back?sent=0&reason=<code>` on refusal. A caller sending `Accept: application/json` gets JSON and a
    status code instead. Every body field not starting with `_` is a question and its answer, mailed in
    the order sent, except the visitor opt-in box (`zinn_optin`, `zinn_optin_v`, `zinn_optin_locale`):
    when ticked, and only after every check above passed, the visitor's address is handed to the site
    opt-in intake as evidence; that box never blocks or changes the mail.

    Args:
        origin (str | Unset):
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.
        body (SiteFormParts): `SiteFormSubmission` as `multipart/form-data`. Each part is ONE
            string; a question with several answers (e.g. checkboxes) is that part repeated under the
            same name, which the engine reads as a list exactly as it does a repeated urlencoded key.
            ⛔ Kept a plain string on purpose: openapi-python-client 0.29.1 emits unparseable Python
            for a multipart body whose `additionalProperties` is a `oneOf` or an `array` (the zinn-sdk
            release failed on it); `scripts/sdk-release.py --check-spec` refuses that shape.
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteFormResult]
    """

    kwargs = _get_kwargs(
        body=body,
        origin=origin,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteFormSubmission | SiteFormParts | SiteFormSubmission | Unset = UNSET,
    origin: str | Unset = UNSET,
) -> Any | Error | SiteFormResult | None:
    """Send a static site's form to a mailbox on that site's own domain.

     **Anonymous** — the house form backend for a STATIC site we host. A plain HTML `<form
    method="post">` on the site posts here; the engine e-mails the answers to `<_to>@<the site's
    domain>` with the visitor as `Reply-To`, sends the visitor a short confirmation, and **stores
    nothing**.

    ⛔ The site is the one serving the request's `Origin` (else `Referer`) host, and the recipient must
    be an ACTIVE, receiving mailbox on that site's own domain in the SAME org — never any other address.
    A Cloudflare Turnstile token (`cf-turnstile-response`) is verified against the site's OWN widget; no
    widget, no form. A filled honeypot (`_website`) is accepted silently and sends nothing. Charged
    against a fail-closed per-IP and global budget before the body is parsed.

    A browser form gets a `303` back to the same site: `_next?sent=1` on success,
    `_back?sent=0&reason=<code>` on refusal. A caller sending `Accept: application/json` gets JSON and a
    status code instead. Every body field not starting with `_` is a question and its answer, mailed in
    the order sent, except the visitor opt-in box (`zinn_optin`, `zinn_optin_v`, `zinn_optin_locale`):
    when ticked, and only after every check above passed, the visitor's address is handed to the site
    opt-in intake as evidence; that box never blocks or changes the mail.

    Args:
        origin (str | Unset):
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.
        body (SiteFormParts): `SiteFormSubmission` as `multipart/form-data`. Each part is ONE
            string; a question with several answers (e.g. checkboxes) is that part repeated under the
            same name, which the engine reads as a list exactly as it does a repeated urlencoded key.
            ⛔ Kept a plain string on purpose: openapi-python-client 0.29.1 emits unparseable Python
            for a multipart body whose `additionalProperties` is a `oneOf` or an `array` (the zinn-sdk
            release failed on it); `scripts/sdk-release.py --check-spec` refuses that shape.
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteFormResult
    """

    return sync_detailed(
        client=client,
        body=body,
        origin=origin,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteFormSubmission | SiteFormParts | SiteFormSubmission | Unset = UNSET,
    origin: str | Unset = UNSET,
) -> Response[Any | Error | SiteFormResult]:
    """Send a static site's form to a mailbox on that site's own domain.

     **Anonymous** — the house form backend for a STATIC site we host. A plain HTML `<form
    method="post">` on the site posts here; the engine e-mails the answers to `<_to>@<the site's
    domain>` with the visitor as `Reply-To`, sends the visitor a short confirmation, and **stores
    nothing**.

    ⛔ The site is the one serving the request's `Origin` (else `Referer`) host, and the recipient must
    be an ACTIVE, receiving mailbox on that site's own domain in the SAME org — never any other address.
    A Cloudflare Turnstile token (`cf-turnstile-response`) is verified against the site's OWN widget; no
    widget, no form. A filled honeypot (`_website`) is accepted silently and sends nothing. Charged
    against a fail-closed per-IP and global budget before the body is parsed.

    A browser form gets a `303` back to the same site: `_next?sent=1` on success,
    `_back?sent=0&reason=<code>` on refusal. A caller sending `Accept: application/json` gets JSON and a
    status code instead. Every body field not starting with `_` is a question and its answer, mailed in
    the order sent, except the visitor opt-in box (`zinn_optin`, `zinn_optin_v`, `zinn_optin_locale`):
    when ticked, and only after every check above passed, the visitor's address is handed to the site
    opt-in intake as evidence; that box never blocks or changes the mail.

    Args:
        origin (str | Unset):
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.
        body (SiteFormParts): `SiteFormSubmission` as `multipart/form-data`. Each part is ONE
            string; a question with several answers (e.g. checkboxes) is that part repeated under the
            same name, which the engine reads as a list exactly as it does a repeated urlencoded key.
            ⛔ Kept a plain string on purpose: openapi-python-client 0.29.1 emits unparseable Python
            for a multipart body whose `additionalProperties` is a `oneOf` or an `array` (the zinn-sdk
            release failed on it); `scripts/sdk-release.py --check-spec` refuses that shape.
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteFormResult]
    """

    kwargs = _get_kwargs(
        body=body,
        origin=origin,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteFormSubmission | SiteFormParts | SiteFormSubmission | Unset = UNSET,
    origin: str | Unset = UNSET,
) -> Any | Error | SiteFormResult | None:
    """Send a static site's form to a mailbox on that site's own domain.

     **Anonymous** — the house form backend for a STATIC site we host. A plain HTML `<form
    method="post">` on the site posts here; the engine e-mails the answers to `<_to>@<the site's
    domain>` with the visitor as `Reply-To`, sends the visitor a short confirmation, and **stores
    nothing**.

    ⛔ The site is the one serving the request's `Origin` (else `Referer`) host, and the recipient must
    be an ACTIVE, receiving mailbox on that site's own domain in the SAME org — never any other address.
    A Cloudflare Turnstile token (`cf-turnstile-response`) is verified against the site's OWN widget; no
    widget, no form. A filled honeypot (`_website`) is accepted silently and sends nothing. Charged
    against a fail-closed per-IP and global budget before the body is parsed.

    A browser form gets a `303` back to the same site: `_next?sent=1` on success,
    `_back?sent=0&reason=<code>` on refusal. A caller sending `Accept: application/json` gets JSON and a
    status code instead. Every body field not starting with `_` is a question and its answer, mailed in
    the order sent, except the visitor opt-in box (`zinn_optin`, `zinn_optin_v`, `zinn_optin_locale`):
    when ticked, and only after every check above passed, the visitor's address is handed to the site
    opt-in intake as evidence; that box never blocks or changes the mail.

    Args:
        origin (str | Unset):
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.
        body (SiteFormParts): `SiteFormSubmission` as `multipart/form-data`. Each part is ONE
            string; a question with several answers (e.g. checkboxes) is that part repeated under the
            same name, which the engine reads as a list exactly as it does a repeated urlencoded key.
            ⛔ Kept a plain string on purpose: openapi-python-client 0.29.1 emits unparseable Python
            for a multipart body whose `additionalProperties` is a `oneOf` or an `array` (the zinn-sdk
            release failed on it); `scripts/sdk-release.py --check-spec` refuses that shape.
        body (SiteFormSubmission): Reserved fields start with `_`; every other field is one
            question and its answer (repeat a name for several answers, e.g. checkboxes). Up to 80
            questions, 5000 characters per answer.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteFormResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            origin=origin,
        )
    ).parsed
