"""Route: how one process's requests leave the machine, from ITS environment: its proxy and its CA files. The Probe
service asks for a chat the way the chat's own processes would. Stdlib only."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

from probe.foundation.tls.tls import CA_ENV_NAMES

#: What places the config a server's own CA is saved in (`tls.load_cas`).
_CONFIG_PATH_NAMES = ("XDG_CONFIG_HOME", "PROBE_CONFIG_PATH")
_TRUST_NAMES = (*CA_ENV_NAMES, *_CONFIG_PATH_NAMES, "PROBE_BASE_URL")


def get_env_proxies(env: Mapping[str, str]) -> dict[str, str]:
    """`env`'s proxies by scheme (`no` too), as urllib and httpx read their own environment
    (`urllib.request.getproxies_environment`): every `*_proxy` variable, the lower case winning and an empty
    lower-case one turning its other case's off. The relay's service, the daemon's jail and httpx agree on it."""
    named = [(name, value, name[:-6].lower()) for name, value in env.items() if name.lower().endswith("_proxy")]
    found = {scheme: value for _, value, scheme in named if value}
    for name, value, scheme in named:
        if name.endswith("_proxy"):
            if value:
                found[scheme] = value
            else:
                found.pop(scheme, None)
    return found


def get_proxies(env: Mapping[str, str]) -> dict[str, str]:
    """The proxies, by scheme, a process with `env` sends through, as httpx picks them (`urllib.request.getproxies`):
    `env`'s; with none, on a Mac, System Settings'."""
    return get_env_proxies(env) or get_system_proxies()


def get_system_proxies() -> dict[str, str]:
    if sys.platform != "darwin":
        return {}
    import urllib.request

    try:
        return dict(urllib.request.getproxies_macosx_sysconf())
    except Exception:  # noqa: BLE001 -- settings that can't be read: no proxy, never a failed request
        return {}


def is_system_bypassed(host: str) -> bool:
    """Do a Mac's System Settings leave `host` out of their proxy?"""
    if sys.platform != "darwin":
        return False
    import urllib.request

    try:
        return bool(urllib.request.proxy_bypass_macosx_sysconf(host))
    except Exception:  # noqa: BLE001 -- as `get_system_proxies`
        return False


@dataclass(frozen=True)
class Route:
    """`proxy`: its URL, or None for a direct connection. `trust`: the variables that say which CAs to trust;
    empty for this process's own. Never printed: a proxy URL may hold a password."""

    proxy: str | None = None
    trust: tuple[tuple[str, str], ...] = ()

    def __repr__(self) -> str:
        return f"Route(proxy={'yes' if self.proxy else 'no'}, trust={len(self.trust)})"

    def get_proxy_headers(self) -> dict[str, str]:
        """`Proxy-Authorization` for a proxy URL that names a user."""
        url = urlsplit(self.proxy or "")
        if not url.username:
            return {}
        import base64

        pair = f"{unquote(url.username)}:{unquote(url.password or '')}"
        return {"Proxy-Authorization": "Basic " + base64.b64encode(pair.encode("utf-8")).decode("ascii")}


#: This process's own trust and no proxy: what the service itself uses.
DIRECT = Route()


def make_route(env: Mapping[str, str], base_url: str) -> Route:
    """How a process with `env` reaches `base_url`."""
    url = urlsplit(base_url)
    proxies = get_proxies(env)
    proxy = proxies.get(url.scheme) or proxies.get("all")
    if proxy and "://" not in proxy:
        proxy = f"http://{proxy}"
    if proxy and _is_bypassed(url.hostname or "", url.port, proxies.get("no")):
        proxy = None
    if proxy and not get_env_proxies(env) and is_system_bypassed(url.hostname or ""):
        proxy = None
    has_own_trust = any(env.get(name) for name in CA_ENV_NAMES) or any(
        env.get(name) and env[name] != os.environ.get(name) for name in _CONFIG_PATH_NAMES)
    trust = tuple((name, env[name]) for name in _TRUST_NAMES if env.get(name)) if has_own_trust else ()
    return Route(proxy, trust)


def _is_bypassed(host: str, port: int | None, no_proxy: str | None) -> bool:
    if not no_proxy:
        return False
    from urllib.request import proxy_bypass_environment  # only for a chat behind a proxy: it is a big module

    return bool(proxy_bypass_environment(f"{host}:{port}" if port else host, {"no": no_proxy}))
