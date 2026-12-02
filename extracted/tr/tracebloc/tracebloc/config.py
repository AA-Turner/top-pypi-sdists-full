"""Configuration for the tracebloc SDK.

:class:`TraceblocConfig` centralizes the API and frontend URLs and the
default HTTP timeout. It replaces the scattered environment→URL
mappings that used to live in ``utils/general_utils.env_url`` and
inline in the training-plan facade. (The ``env_url`` shim was kept
until all call sites were wired to this config, then deleted in #266.)
"""

from __future__ import annotations

import ipaddress
import json
from dataclasses import dataclass
from importlib import resources
from typing import Any, ClassVar, Mapping, Optional
from urllib.parse import urlparse

from .exceptions import TraceblocError

#: The backend's stage -> API base URL contract, vendored byte-for-byte and
#: pinned by ``contracts/stage_urls.v1.source.json`` beside it. The API half
#: of every stage row below comes from it, so the SDK cannot drift from the
#: backend's own table; ``tests/test_stage_urls_contract.py`` holds the pin.
_STAGE_URLS_CONTRACT = ("contracts", "stage_urls.v1.json")

#: The frontend each canonical stage serves. The contract carries API URLs
#: only, so this half stays here, keyed by the contract's canonical names.
_STAGE_FRONTENDS: Mapping[str, str] = {
    "local": "http://localhost:3000/",
    "stg": "https://stg.tracebloc.io/",
    "prod": "https://ai.tracebloc.io/",
}

#: A name the SDK accepted before the contract existed that the contract does
#: not carry: ``""`` is production, for compatibility with the original
#: ``env_url``.
_SDK_ONLY_ALIASES: Mapping[str, str] = {"": "prod"}

#: The dev deployment is switched off. Its stage and every name for it
#: (the contract's ``"development"``, the SDK's legacy ``"ds"``) raise
#: :class:`RetiredStageError`, whether or not the vendored contract still
#: lists it, so the backend dropping it from the contract changes nothing.
_RETIRED_STAGES = frozenset({"dev", "development", "ds"})

_RETIRED_MESSAGE = "the dev environment was retired; use staging"


class RetiredStageError(TraceblocError, ValueError):
    """A stage names a tracebloc deployment that was switched off."""


def _stage_contract() -> dict[str, Any]:
    """The vendored stage contract, parsed."""
    raw = resources.files("tracebloc").joinpath(*_STAGE_URLS_CONTRACT)
    return json.loads(raw.read_text(encoding="utf-8"))


_CONTRACT = _stage_contract()


def _contract_aliases(contract: dict[str, Any]) -> dict[str, str]:
    """The contract's aliases, without any of a retired stage."""
    return {
        alias: stage
        for alias, stage in contract.get("aliases", {}).items()
        if stage not in _RETIRED_STAGES and alias not in _RETIRED_STAGES
    }


def _stage_table(contract: dict[str, Any]) -> dict[str, tuple[str, str]]:
    """name -> (api_base_url, frontend_url) for every stage and alias.

    Each contract URL is a bare origin; the SDK joins request paths onto
    its base URL, so the trailing slash it always carried is appended here.
    A contract stage with no frontend above is left out rather than given
    an invented one — the contract test fails on it instead.
    """
    canonical = {
        stage: (url + "/", _STAGE_FRONTENDS[stage])
        for stage, url in contract["stages"].items()
        if stage in _STAGE_FRONTENDS and stage not in _RETIRED_STAGES
    }
    aliases = {**_SDK_ONLY_ALIASES, **_contract_aliases(contract)}
    table = dict(canonical)
    for alias, stage in aliases.items():
        if stage in canonical:
            table[alias] = canonical[stage]
    return table


_STAGES = _stage_table(_CONTRACT)

#: The contract's own aliases (``"staging"`` -> ``"stg"``), without the SDK-only
#: ones: the tracebloc CLI folds its profile keys with exactly these.
_CONTRACT_ALIASES: Mapping[str, str] = _contract_aliases(_CONTRACT)


#: Host names that are this machine, so plain http:// never leaves it.
_LOOPBACK_NAMES = frozenset({"localhost"})

#: Kubernetes Service DNS, which resolves only inside a cluster: the embedded
#: notebook reaches its in-cluster backend Service this way, over plain HTTP.
_IN_CLUSTER_SUFFIX = ".svc.cluster.local"


class InsecureURLError(TraceblocError, ValueError):
    """A base URL would send credentials over plain HTTP off this machine."""


def plain_http_allowed(host: str | None) -> bool:
    """Whether ``http://`` to ``host`` keeps traffic off any public network.

    A loopback name or address, or an in-cluster Kubernetes Service name;
    anything else would carry tokens and passwords in clear text.
    """
    if not host:
        return False
    host = host.lower().rstrip(".")
    if host in _LOOPBACK_NAMES or host.endswith(_IN_CLUSTER_SUFFIX):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def require_secure_transport(url: str, name: str) -> None:
    """Refuse ``url`` when it is ``http://`` to a host :func:`plain_http_allowed` refuses.

    The message names ``name``, never the value, which can carry a secret.

    Raises:
        InsecureURLError: ``url`` is plain HTTP to any other host.
    """
    parsed = urlparse(url)
    if parsed.scheme.lower() == "http" and not plain_http_allowed(parsed.hostname):
        raise InsecureURLError(
            f"{name} uses http://, which would send your credentials "
            "unencrypted. Use https://; plain http:// is allowed only for "
            "localhost, 127.0.0.1, ::1 or an in-cluster *.svc.cluster.local "
            "Service."
        )


@dataclass(frozen=True)
class TraceblocConfig:
    """Immutable URL + timeout configuration for a tracebloc environment.

    Use :meth:`for_environment` to construct an instance from a named
    stage (``"local"``, ``"stg"``, ``"prod"``, or their aliases
    ``"staging"``, ``"production"``). For
    custom setups, build the dataclass directly. The defaults are
    production's.
    """

    api_base_url: str = _STAGES["prod"][0]
    frontend_url: str = _STAGES["prod"][1]
    timeout_seconds: int = 30
    #: Whether a failed call shows the server's own message / response body
    #: instead of a terse generic line. A property of the DEPLOYMENT, set here
    #: once, so readers never branch on a stage name for it (#534): the name
    #: says "production" in the notebook pod, whose API is dev.
    verbose_errors: bool = False

    # Internal stage → (api_base_url, frontend_url) mapping: every stage and
    # alias of the backend's contract but a retired one (``_stage_table``
    # above), plus the SDK-only name ``""``.
    _ENVIRONMENTS: ClassVar[Mapping[str, tuple[str, str]]] = _STAGES

    def __post_init__(self) -> None:
        # Every client and every printed link is built from here, so this is
        # the one gate for plain HTTP, whichever way the config was made.
        require_secure_transport(self.api_base_url, "api_base_url")
        if self.frontend_url:
            require_secure_transport(self.frontend_url, "frontend_url")

    #: Port a scheme already implies, so naming it changes nothing about
    #: where a request goes (RFC 3986 §6.2.3, scheme-based normalization).
    _DEFAULT_PORTS: ClassVar[Mapping[str, int]] = {"http": 80, "https": 443}

    #: API spellings we DECLARE to name a known deployment, beyond the ones
    #: RFC 3986 normalization already makes equal. One entry: a local backend
    #: is reached as ``localhost`` as often as ``127.0.0.1``, and the table
    #: above already pairs the loopback API with a ``localhost`` frontend, so
    #: the two spellings of the local box are one deployment by our own
    #: declaration. It is a declaration and not an inference on purpose —
    #: ``localhost`` is a NAME, resolvable to ``::1`` or to anything
    #: ``/etc/hosts`` says, so code that reasoned "these must be the same
    #: host" would be guessing. A line in a table is a fact we maintain.
    _DECLARED_API_SPELLINGS: ClassVar[Mapping[str, str]] = {
        "http://localhost:8000/": "local",
    }

    @classmethod
    def _lookup_key(cls, url: str) -> str:
        """``url`` reduced to what RFC 3986 says is the SAME URL.

        Three normalizations, each of them a syntactic equivalence the
        spec grants rather than a judgement about deployments: the scheme
        and host are case-insensitive (§3.1, §3.2.2), and a port the
        scheme already implies may be dropped (§6.2.3). Nothing here
        rewrites one host into another.
        """
        parsed = urlparse(url.rstrip("/") + "/")
        scheme = parsed.scheme.lower()
        netloc = (parsed.hostname or "").lower()
        port = parsed.port
        if port is not None and port != cls._DEFAULT_PORTS.get(scheme):
            netloc = f"{netloc}:{port}"
        return f"{scheme}://{netloc}{parsed.path}"

    @classmethod
    def frontend_for_api_url(cls, api_base_url: str) -> Optional[str]:
        """The frontend URL that serves ``api_base_url``, or ``None``.

        The reverse of the table above, and deliberately an EXACT match on
        the whole base URL rather than a rewrite of the host
        (``stg-api.`` -> ``stg.``). A rewrite is a guess: it answers for
        hosts this table has never heard of, and answers confidently.
        ``None`` is the honest answer for a URL we do not recognise — the
        in-cluster Service name the notebook pod points at has no frontend
        at all, and inventing one for it is the very defect this method
        exists to fix.

        Exact, but on the NORMALIZED form — see :meth:`_lookup_key`.
        Refusing to rewrite a host and refusing to normalize one are
        different refusals, and only the first one is principled:
        ``https://STG-API.tracebloc.io/`` *is* the staging API by RFC 3986,
        `requests` sends it to the same place, and answering ``None``
        there drops the link for a session that is on a deployment we
        know perfectly well (review on #535).

        Args:
            api_base_url: An API base URL, with or without its trailing
                slash, in any spelling RFC 3986 calls equivalent.
        """
        target = cls._lookup_key(api_base_url)
        for api_url, frontend_url in cls._ENVIRONMENTS.values():
            if cls._lookup_key(api_url) == target:
                return frontend_url
        for spelling, stage in cls._DECLARED_API_SPELLINGS.items():
            if cls._lookup_key(spelling) == target:
                return cls._ENVIRONMENTS[stage][1]
        return None

    @classmethod
    def stage_for_api_url(cls, api_base_url: str) -> str | None:
        """The canonical stage (``local``, ``stg``, ``prod``) whose API
        ``api_base_url`` is, or ``None`` for a URL no stage serves.

        Same normalized exact match as :meth:`frontend_for_api_url`; never an
        alias, so the answer is a stage the backend's contract names.
        """
        target = cls._lookup_key(api_base_url)
        for stage in _STAGE_FRONTENDS:
            api_url = cls._ENVIRONMENTS.get(stage, ("",))[0]
            if api_url and cls._lookup_key(api_url) == target:
                return stage
        for spelling, stage in cls._DECLARED_API_SPELLINGS.items():
            if cls._lookup_key(spelling) == target:
                return stage
        return None

    @staticmethod
    def fold_stage_name(name: str) -> str:
        """``name`` trimmed, lower-cased and with a contract alias folded onto
        its stage (``" Staging"`` -> ``"stg"``), as the tracebloc CLI folds the
        stage keys of its profiles. Any other name comes back only normalised."""
        folded = name.strip().lower()
        return _CONTRACT_ALIASES.get(folded, folded)

    @classmethod
    def serves_production(cls, api_base_url: str) -> bool:
        """Whether ``api_base_url`` is KNOWN to be the production API.

        Same normalized exact match as :meth:`frontend_for_api_url`. An
        unrecognised URL (the notebook pod's in-cluster Service) is not the
        public production deployment by construction, so it answers False.
        """
        production_api = cls._ENVIRONMENTS["production"][0]
        return cls._lookup_key(api_base_url) == cls._lookup_key(production_api)

    @classmethod
    def for_environment(
        cls, stage: str, timeout_seconds: int = 30
    ) -> "TraceblocConfig":
        """Build a config for a named stage.

        Args:
            stage: A stage or alias of the backend's stage contract
                (``"local"``, ``"stg"``/``"staging"``,
                ``"prod"``/``"production"``), or ``""`` (empty string,
                treated as production for compatibility with the original
                ``env_url`` behavior). Named ``stage`` since the SDK-wide
                naming pass.
            timeout_seconds: HTTP timeout in seconds. Defaults to 30.

        Raises:
            RetiredStageError: If ``stage`` names the retired dev deployment
                (``"dev"``, ``"development"`` or ``"ds"``, in any case).
            ValueError: If ``stage`` is not recognized. The legacy
                ``env_url`` silently returned ``None`` for unknown names;
                we fail fast instead.
        """
        # str(): User passes whatever it was given, None included.
        if str(stage).strip().lower() in _RETIRED_STAGES:
            raise RetiredStageError(_RETIRED_MESSAGE)
        try:
            api_url, frontend_url = cls._ENVIRONMENTS[stage]
        except KeyError as error:
            known = ", ".join(sorted(k for k in cls._ENVIRONMENTS if k))
            raise ValueError(
                f"Unknown tracebloc environment {stage!r}. "
                f"Expected one of: {known}."
            ) from error

        return cls(
            api_base_url=api_url,
            frontend_url=frontend_url,
            timeout_seconds=timeout_seconds,
            verbose_errors=not cls.serves_production(api_url),
        )
