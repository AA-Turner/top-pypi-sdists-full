"""Environment-variable login for the tracebloc SDK.

The embedded training notebook runs the SDK inside a pod
that already holds a scoped ``ClientAccessToken``: there is no human at
a prompt and no password to type. ``KubeSpawner`` injects that token as
``TRACEBLOC_TOKEN`` and the in-cluster backend URL as
``TRACEBLOC_API_URL``, and :class:`~tracebloc.user.User` picks both up
through this module.

**This is an additional path, not a replacement.** The positional
signature ``User(stage, username, password)`` is pinned by the
backend runner contract and does not change (the first parameter was
renamed ``environment`` -> ``stage`` in the SDK-wide naming pass; the
position is unchanged). Explicit credentials always win over
``TRACEBLOC_TOKEN``, so a caller that passes a username and a password
authenticates exactly as it did before this module existed. The
variables only fill in what the caller left unspecified — which is what
"prompt only when absent" means.

Resolution
----------

``TRACEBLOC_API_URL`` replaces the API base URL that ``stage``
resolved to. It overrides even an explicitly named ``stage``, because
it is a deployment-level fact rather than a hint — inside the notebook
pod the backend web Service is the only reachable backend at all, so a
named stage's public URL would simply time out.

``TRACEBLOC_APP_URL`` names the **frontend** of that same deployment —
the host a human opens, not a host the SDK ever calls. It exists
because the frontend URL is printed to the peer as the place to go
look: ``start()`` deep-links the new experiment there. This module
used to leave it alone on the grounds that "the frontend URL is not a
backend target", which is true of ROUTING and false of OUTPUT — the
measured result was a session authenticated against dev printing a
``https://ai.tracebloc.io/...`` link to an experiment that exists only
on dev (#533).

So the frontend URL now follows, by three rules in order:

1. ``TRACEBLOC_APP_URL``, when set. A deployment that knows its own
   app host says so. Unlike a scheme, this is a deployment fact the
   injector holds and the SDK cannot derive.
2. otherwise the frontend of ``TRACEBLOC_API_URL``, when that API URL
   is one :class:`TraceblocConfig` knows (an exact table match, never a
   host rewrite — see ``frontend_for_api_url``).
3. otherwise **nothing**, and ``start()`` prints no link at all.

Rule 3 is the notebook pod: its API URL is an in-cluster Service name
with no frontend. Printing no link is the point — a wrong link sends
the peer to another environment entirely, while no link costs them a
line of output they did not need, since in the Run tab they are
already inside the app.

Error verbosity follows the same deployment (#534). It used to key off
the stage *name*, which ``User()`` defaults to ``"production"`` and which
nothing sets in the notebook pod, so a session against dev got
production-terse errors. It is now ``TraceblocConfig.verbose_errors``, and
an API URL override re-derives it: verbose unless that URL is KNOWN to be
the production API (``TraceblocConfig.serves_production``). The stage name
itself still does not move, and nothing reads it for this any more.

``TRACEBLOC_TOKEN`` authenticates directly when **neither**
``username`` nor ``password`` was supplied. No ``api-token-auth/``
round trip happens, and no prompt is shown.

Blank is not absent, and neither is malformed
---------------------------------------------

A variable that is *set but empty* is a deployment bug, and both are
rejected loudly rather than treated as unset. Falling through to
``input()`` / ``getpass()`` there would hang the notebook kernel
forever: the pod has no TTY, so the prompt never returns.

The same rule extends inside the value. Surrounding whitespace is
trimmed — a trailing newline off a mounted secret is normal — but an
*interior* whitespace or control character is refused, because a token
carrying one reaches ``requests``, which raises ``InvalidHeader``
quoting the whole ``Bearer <token>`` header, which
``TraceblocClient.request`` then wraps into an ``APIError`` message. A
*non-ASCII* character in the token is refused too: no tracebloc token holds
one, and most fail the first request with a bare ``UnicodeEncodeError``.
That message is exactly what a user pastes into a ticket, so the
credential has to be stopped here, where it can be named without being
echoed. **No error raised by this module ever prints the value of
either variable**: not the token, and not the URL, whose userinfo and
query string can carry a credential just as easily.
"""

from __future__ import annotations

import dataclasses
import os
from typing import Mapping, Optional, Protocol
from urllib.parse import urlparse

from tracebloc.config import TraceblocConfig, require_secure_transport
from tracebloc.exceptions import AuthenticationError

#: Scoped ``ClientAccessToken`` for a notebook session.
TOKEN_ENV_VAR = "TRACEBLOC_TOKEN"

#: API base URL, overriding whatever ``environment`` maps to.
API_URL_ENV_VAR = "TRACEBLOC_API_URL"

#: Frontend base URL of the same deployment — where a human goes to
#: look at what the SDK created. Never requested by the SDK; it only
#: ever appears in printed output. A second variable rather than a
#: derivation because a deployment's app host is a fact the injector
#: holds, in the same way its API host is: see the module docstring's
#: rule 1. (Contrast ``ENV_TOKEN_SCHEME`` below, which is deliberately
#: NOT a variable — a scheme is a protocol detail a caller could only
#: ever set wrong, whereas an app URL is a deployment detail only the
#: deployment knows.)
APP_URL_ENV_VAR = "TRACEBLOC_APP_URL"

# ``ClientAccessToken`` is the client-access credential, which the backend
# presents as ``Bearer`` in every login payload that mints one (see
# ``TraceblocClient.login``). The environment path never sees a login
# payload, so the scheme is named here instead of read from one. It is
# deliberately NOT a third environment variable: a caller who could set
# the scheme could only ever set it wrong.
ENV_TOKEN_SCHEME = "Bearer"

_ALLOWED_URL_SCHEMES = ("http", "https")


class TokenHolder(Protocol):
    """What :meth:`EnvironmentLogin.authenticate` installs the token on.

    ``TraceblocClient`` satisfies it; a Protocol keeps ``auth`` from importing it.
    """

    def set_token(self, token: str | None, token_scheme: str | None = None) -> None: ...


def _has_forbidden_character(value: str) -> bool:
    """Whether ``value`` holds whitespace or a C0/C1 control character.

    These are the characters an HTTP header value cannot carry. Checked
    after stripping, so a mounted secret's trailing newline is still
    fine — this catches the interior ones, which is where the leak in
    the module docstring comes from.
    """
    return any(
        character.isspace()
        or ord(character) < 0x20
        or 0x7F <= ord(character) <= 0x9F
        for character in value
    )


def _read_var(environ: Mapping[str, str], name: str) -> Optional[str]:
    """Return a stripped environment value, or ``None`` when unset.

    Raises:
        ValueError: ``name`` is set but blank, holds an interior
            whitespace or control character, or is the token and holds a
            non-ASCII one. No message echoes the value — see the module
            docstring.
    """
    if name not in environ:
        return None
    value = environ[name].strip()
    if not value:
        raise ValueError(
            f"{name} is set but empty. Unset it to log in interactively, "
            f"or set it to a usable value."
        )
    if _has_forbidden_character(value):
        raise ValueError(
            f"{name} contains whitespace or control characters and cannot be "
            f"sent. Its value is not shown here because it may be a "
            f"credential; a wrapped or concatenated secret is the usual cause."
        )
    # Only the token goes into a header; a URL's host may be non-ASCII.
    if name == TOKEN_ENV_VAR and not value.isascii():
        raise ValueError(
            f"{name} contains a character no tracebloc token has. Its value is "
            f"not shown here because it is a credential; curly quotes pasted "
            f"around it are the usual cause."
        )
    return value


def _validate_base_url(url: str, name: str) -> str:
    """Normalize a base URL, or explain why it is unusable.

    ``name`` is the environment variable the value came from, so the
    message names the variable the reader actually set. It is
    REQUIRED, with no default: a default is a place for a future third
    URL variable to hide, and the message it would then print names the
    wrong export — worse than no message, because it sends the reader
    somewhere their value never was. (Review on #535; this module's own
    "a rule with a condition in it has somewhere to hide" applies to
    its own signatures.) Both
    ``TRACEBLOC_API_URL`` and ``TRACEBLOC_APP_URL`` go through here:
    every rule below is a property of a BASE URL — appendable, no
    credentials, no delimiters — not a property of being an API, and an
    app URL that carries userinfo is the same leak in the same class of
    message.

    The URL is normalized to a single trailing slash so it matches the
    shape of every :class:`TraceblocConfig` built from a named
    environment. That normalization is why a query string has to be
    refused rather than tolerated: appending to ``https://host/?x=1``
    yields ``https://host/?x=1/``, and every request would then be
    issued against ``.../?x=1/api-token-auth/``.

    **No message here quotes the value back, not even a sanitized
    rendering of it.** An earlier version echoed the URL with userinfo
    stripped via ``urlparse``, which held only while ``urlparse`` found
    a netloc to strip it from: given ``user:pw@host/api`` — no ``://``
    — ``urlparse`` reads ``user`` as the *scheme* and puts ``pw@host``
    in the path, and the sanitized rendering printed the password
    (caught in review). A rule with a condition in it has somewhere
    to hide; this one has none.

    Raises:
        ValueError: The URL has no ``http``/``https`` scheme, no host,
            is ``http://`` to a host neither loopback nor in-cluster
            (:class:`~tracebloc.config.InsecureURLError`), or carries
            userinfo, a query string or a fragment. **No
            message echoes any part of the value** — see below.
    """
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_URL_SCHEMES or not parsed.netloc:
        raise ValueError(
            f"{name} must be an http:// or https:// URL "
            f"including a host, and nothing else — no path query, no "
            f"fragment, no credentials. Its value is not shown here; see "
            f"the module docstring."
        )
    # Tested on the RAW string, not on the parsed components: an EMPTY
    # query, fragment or userinfo parses to "", which is falsy, so
    # ``parsed.query or parsed.fragment`` waves through "https://host/?"
    # — and normalization then yields "https://host/?/", putting every
    # appended path inside the query string. The delimiter is the defect,
    # whether or not anything follows it. A legitimately encoded "?" or
    # "#" inside a path is "%3F"/"%23" and is untouched by this.
    if "@" in parsed.netloc:
        raise ValueError(
            f"{name} must not carry a username or password. "
            f"Authenticate with {TOKEN_ENV_VAR} instead."
        )
    if "?" in url or "#" in url:
        raise ValueError(
            f"{name} must be a base URL with no query string "
            f"and no fragment — paths are appended to it."
        )
    try:
        # ``parsed.port`` is a lazy property: it parses on access and
        # raises for a non-numeric or out-of-range port. Reading it here
        # is what turns "https://host:abc/" from a URL we accept and then
        # fail on obscurely, deep inside requests, into one we refuse by
        # name. The exception is re-raised as our own so the variable is
        # named; urllib's own text never mentions it.
        _ = parsed.port
    except ValueError as error:
        raise ValueError(
            f"{name} has an invalid port. It must be a number "
            f"from 0 to 65535."
        ) from error
    require_secure_transport(url, name)
    return url.rstrip("/") + "/"


@dataclasses.dataclass(frozen=True)
class EnvironmentLogin:
    """What the environment supplied, already validated.

    Every field is ``None`` when the corresponding variable is unset,
    which is the ordinary interactive case.
    """

    # Out of the repr: a traceback that shows locals would print the credential.
    token: Optional[str] = dataclasses.field(default=None, repr=False)
    api_base_url: Optional[str] = None
    app_url: Optional[str] = None

    @property
    def api_host(self) -> Optional[str]:
        """``host:port`` of the API override, or ``None`` when unset.

        For telling a human where their credentials are about to go. Host
        and port only — no path, and userinfo cannot appear because
        :func:`_validate_base_url` refuses it.
        """
        if self.api_base_url is None:
            return None
        return urlparse(self.api_base_url).netloc

    @property
    def frontend_url(self) -> Optional[str]:
        """Where a human goes to look, or ``None`` when unknown.

        ``None`` is a real answer, not a missing one: it means this
        session cannot say which frontend serves the API it is talking
        to, and callers must then print no link rather than fall back to
        the one the stage name mapped to (#533). See the module
        docstring for the three rules; this property is them.
        """
        if self.app_url is not None:
            return self.app_url
        if self.api_base_url is None:
            return None
        return TraceblocConfig.frontend_for_api_url(self.api_base_url)

    def apply_to(self, config: TraceblocConfig) -> TraceblocConfig:
        """Return ``config`` with the environment's URLs applied.

        Returns ``config`` unchanged when neither URL variable is set.

        ``api_base_url`` moves when ``TRACEBLOC_API_URL`` is set —
        that is routing, and it is the whole reason the variable
        exists. ``frontend_url`` moves too, and this is the part that
        changed in #533: it becomes :attr:`frontend_url`, and where
        that is ``None`` it becomes the **empty string** rather than
        keeping the stage's default.

        Empty is the load-bearing value here, and it is deliberately not
        ``None``: :class:`TraceblocConfig` types the field as ``str``,
        every reader does string work on it, and an empty string means
        "there is no frontend to link to" at every one of them — the
        deep link in ``LinkModelDataset`` becomes empty and
        ``ExperimentSubmitter`` prints no link line. Leaving the stage's
        default in place is what printed ``https://ai.tracebloc.io/...``
        to a peer whose experiment only existed on dev.

        ``verbose_errors`` follows the API URL when that moves: verbose
        unless it is the production API (#534). The stage *name* does
        not move.
        """
        if self.api_base_url is None and self.app_url is None:
            return config
        changes = {}
        if self.api_base_url is not None:
            changes["api_base_url"] = self.api_base_url
            changes["verbose_errors"] = not TraceblocConfig.serves_production(
                self.api_base_url
            )
        # Not `or config.frontend_url`: an unrecognised API URL must
        # CLEAR the frontend, not inherit the stage's. That fallback is
        # the bug.
        changes["frontend_url"] = self.frontend_url or ""
        return dataclasses.replace(config, **changes)

    def supersedes_prompt(
        self, username: Optional[str], password: Optional[str]
    ) -> bool:
        """Whether the token should be used instead of prompting.

        False whenever the caller supplied either credential: the
        pinned positional path keeps its exact behavior, including the
        prompt for the half it left out.
        """
        return self.token is not None and not username and not password

    def authenticate(self, client: TokenHolder) -> str:
        """Install the environment token on ``client`` and return it.

        No network call is made: a scoped notebook token is already an
        authenticated credential, so there is nothing to exchange. An
        unusable token therefore surfaces at the first real API call,
        as a 401 from that call.

        Raises:
            AuthenticationError: Called with no token available. This is
                a programming error — guard with :meth:`supersedes_prompt`.
        """
        if self.token is None:
            raise AuthenticationError(
                f"No {TOKEN_ENV_VAR} in the environment to authenticate with."
            )
        client.set_token(self.token, token_scheme=ENV_TOKEN_SCHEME)
        return self.token


def read_environment_login(
    environ: Optional[Mapping[str, str]] = None,
) -> EnvironmentLogin:
    """Read and validate the tracebloc login variables.

    Args:
        environ: Mapping to read from. Defaults to :data:`os.environ`.
            Injectable so tests never mutate the real process
            environment.

    Raises:
        ValueError: Any of the three variables is set but blank, or
            ``TRACEBLOC_API_URL`` / ``TRACEBLOC_APP_URL`` is not a
            usable http(s) base URL.
    """
    if environ is None:
        environ = os.environ

    api_base_url = _read_var(environ, API_URL_ENV_VAR)
    if api_base_url is not None:
        api_base_url = _validate_base_url(api_base_url, API_URL_ENV_VAR)

    app_url = _read_var(environ, APP_URL_ENV_VAR)
    if app_url is not None:
        app_url = _validate_base_url(app_url, APP_URL_ENV_VAR)

    return EnvironmentLogin(
        token=_read_var(environ, TOKEN_ENV_VAR),
        api_base_url=api_base_url,
        app_url=app_url,
    )
