"""Whether an address carries a credential, and the address without it: the one rule for the client and the server, which reads the generated copy in
`probe_contracts.scrubber.uri_credentials`. A name is a credential's when the scrubber says so (`is_sensitive_key`).
Why: `app/core/security/DESIGN.md`."""

from __future__ import annotations

import re
from urllib.parse import unquote_plus, urlsplit

from probe.foundation.transcripts.credential_scan import is_count, is_token_shaped
from ..redaction import is_sensitive_key, scrub_string

#: Schemes whose userinfo is a plain name, never a secret: an ssh git remote
#: (`ssh://git@host/...`, `git+ssh://...`), a database's user, an Azure
#: filesystem's container (`abfss://container@account...`). A PASSWORD is
#: never stored on these either. On every other scheme no userinfo is:
#: `https://<token>@github.com/...` is how a token rides in a url.
NAME_ONLY_USERINFO_SCHEMES: frozenset[str] = frozenset(
    {
        "ssh",
        "git+ssh",
        "abfs",
        "abfss",
        "wasb",
        "wasbs",
        "postgres",
        "postgresql",
        "mysql",
        "mariadb",
        "mssql",
        "sqlserver",
        "redshift",
        "snowflake",
        "clickhouse",
        "mongodb",
        "mongodb+srv",
    }
)
#: `<form>:<anything>` prefixes a caller may wrap a uri in (`sources.canonicalize`'s explicit
#: providers): the credential check reads the uri inside.
EXPLICIT_FORMS: frozenset[str] = frozenset({"other", "local", "database"})
#: What the scrubber leaves where it hid a credential, raw or url-encoded. A uri carrying it HAD one.
SCRUB_MARKER = re.compile(r"(?:<|%3c)redacted(?:(?::|%3a)[a-z0-9-]+)?(?:>|%3e)", re.IGNORECASE)
#: Between two parameters of a query or fragment.
PARAMETER_BREAK = re.compile(r"([&;])")

#: What a presigned address starts its own parameters with.
SIGNED_PREFIXES = ("x-amz-", "x-goog-")
#: Ordinary words too (`sig=v2`): a signature only when the value is a machine-made token, or on Azure's hosts.
_SIGNATURE_NAMES = frozenset({"sig", "signature"})
_AZURE_HOST = re.compile(r"(?:^|\.)core\.(?:windows\.net|chinacloudapi\.cn|usgovcloudapi\.net)$", re.IGNORECASE)
#: No real address is longer; the scrubber takes seconds on some long texts, so a longer one counts as a secret.
_MAX_ADDRESS_CHARS = 8_192
#: A `sig` that is a count or a version.
_PLAIN_NUMBER = re.compile(r"[-+]?[0-9.]{1,12}")
#: `name=value` as one whole piece of an address. The next folder is judged by itself: a path can hold a hash.
_PIECE = re.compile(r"(?<![^/?&;#])(?P<name>[^/?&;#=\s]{1,64})=(?P<value>[^/?&;#=\s]{1,24})(?![^/?&;#])")
_NAMED_USER = re.compile(r"(?<![A-Za-z0-9+.-])(?P<scheme>[A-Za-z][A-Za-z0-9+.-]{1,20}://)(?P<name>[^/?#@:\s]+)@")

#: What a signature signs: without it these name nothing, and a new one is made for every download.
_SIGNED_QUERY_NAMES = frozenset({"awsaccesskeyid", "googleaccessid", "expires"})
#: Azure's, two and three letters long: read as that only on its hosts (`?st=CA` is a state anywhere else).
_AZURE_SIGNED_NAMES = frozenset(
    {"sv", "ss", "srt", "sr", "sp", "st", "se", "sip", "spr", "ses", "skoid", "sktid", "skt", "ske", "sks", "skv"}
)
_SIGNATURES = frozenset({"x-amz-signature", "x-goog-signature", "sig", "signature"})

#: `urlsplit` reads a uri as if these were not in it.
_IGNORED_CHARS = re.compile(r"[\t\r\n]")


def find_uri_credential(uri: str) -> str | None:
    """Why `uri` carries a credential (never the credential itself), or None when it does not."""
    if SCRUB_MARKER.search(uri):
        return "a credential (blanked by the request scrubber)"
    text = uri.strip()
    try:
        parts = urlsplit(text)
        username, password = parts.username, parts.password
    except ValueError:  # not a url at all: only the scrubber can say
        return "a secret in its text" if is_hidden_by_scrub(text) else None
    scheme = parts.scheme.lower()
    rest = text[len(scheme) + 1 :]
    if scheme in EXPLICIT_FORMS and not rest.startswith("//"):
        # `other:dataset://user:pass@host/x`: the wrapped uri is what reaches the team.
        return find_uri_credential(rest)
    if password:
        return "a password in the url (user:password@)"
    if username and scheme not in NAME_ONLY_USERINFO_SCHEMES:
        return "a user or token before @ in the url"
    is_azure = is_azure_host(parts.netloc)
    for section in (parts.query, parts.fragment):
        for item in PARAMETER_BREAK.split(section)[::2]:
            name, value = read_parameter(item)
            if is_credential_parameter(name, value, is_azure=is_azure):
                return f"a `{name}` parameter (a signature or token)"
    return "a secret in its text" if is_hidden_by_scrub(text) else None


def strip_credential(uri: str) -> str:
    """`uri` without the user, password, signature or token in it; everything else as written. One in the path stays:
    the path is the location, so `find_uri_credential` still finds it."""
    text = _IGNORED_CHARS.sub("", uri.strip())
    try:
        parts = urlsplit(text)
        has_password = bool(parts.password)
    except ValueError:
        return uri
    scheme = parts.scheme.lower()
    form, colon, rest = text.partition(":")
    if scheme in EXPLICIT_FORMS and not rest.startswith("//"):
        return f"{form}{colon}{strip_credential(rest)}"
    userinfo, at, host = parts.netloc.rpartition("@")
    if at:
        name = userinfo.partition(":")[0]
        is_name = scheme in NAME_ONLY_USERINFO_SCHEMES and not SCRUB_MARKER.search(name)
        if not is_name:
            text = text.replace(parts.netloc, host, 1)
        elif has_password:
            text = text.replace(parts.netloc, f"{name}@{host}", 1)
    head, hash_mark, fragment = text.partition("#")
    head, question_mark, query = head.partition("?")
    query, fragment = (_strip_query(part, is_azure=is_azure_host(host)) for part in (query, fragment))
    return head + (question_mark + query if query else "") + (hash_mark + fragment if fragment else "")


def is_credential_parameter(name: str, value: str, *, is_azure: bool = False) -> bool:
    """Whether a query's `name=value`, both decoded, is a credential."""
    name, value = name.strip(), value.strip()
    if not value:
        return False
    if name.lower() in _SIGNATURE_NAMES:
        return is_azure or (is_token_shaped(value) and not _PLAIN_NUMBER.fullmatch(value))
    return is_sensitive_key(name) and not _is_address_count(name, value)


def is_hidden_by_scrub(text: str) -> bool:
    """Whether the scrubber hides any of `text`, once what an address may show is out of its sight: a plain number
    (`c_token=128`), and a name before `@` where a scheme takes one."""
    if len(text) > _MAX_ADDRESS_CHARS:
        return True
    shown = _NAMED_USER.sub(_show_user, _PIECE.sub(_show_count, text))
    return scrub_string(shown) != shown


def read_parameter(item: str) -> tuple[str, str]:
    """A query's `name=value`, decoded."""
    name, _, value = item.partition("=")
    return unquote_plus(name), unquote_plus(value)


def is_azure_host(netloc: str) -> bool:
    return _AZURE_HOST.search(netloc.rpartition("@")[2].partition(":")[0]) is not None


def _is_address_count(name: str, value: str) -> bool:
    return is_count(name, value) and not name.lower().startswith(SIGNED_PREFIXES)


def _show_count(match: re.Match[str]) -> str:
    is_shown = _is_address_count(unquote_plus(match["name"]), match["value"])
    return f"{match['name']}/{match['value']}" if is_shown else match[0]


def _show_user(match: re.Match[str]) -> str:
    is_name = match["scheme"][:-3].lower() in NAME_ONLY_USERINFO_SCHEMES
    return f"{match['scheme']}{match['name']}/" if is_name else match[0]


def _strip_query(section: str, *, is_azure: bool) -> str:
    """A query (or fragment) without each parameter that is or holds a credential, and without what a dropped
    signature signed."""
    if not section:
        return section
    pieces = PARAMETER_BREAK.split(section)
    items, breaks = pieces[::2], ["", *pieces[1::2]]
    pairs = [read_parameter(item) for item in items]
    names = [name.strip().lower() for name, _ in pairs]
    is_dropped = [is_credential_parameter(*pair, is_azure=is_azure) for pair in pairs]
    is_signed = any(name in _SIGNATURES and dropped for name, dropped in zip(names, is_dropped, strict=True))
    signed_names = _SIGNED_QUERY_NAMES | (_AZURE_SIGNED_NAMES if is_azure else frozenset())
    is_kept = [
        not (dropped or SCRUB_MARKER.search(item) or is_hidden_by_scrub(item))
        and not (is_signed and (name in signed_names or name.startswith(SIGNED_PREFIXES)))
        for item, name, dropped in zip(items, names, is_dropped, strict=True)
    ]
    kept = "".join(f"{before}{item}" for before, item, keep in zip(breaks, items, is_kept, strict=True) if keep)
    return kept if is_kept[0] else kept[1:]
