"""The proxy options of a scope: how the proxy in front of the deployed app reaches it, applied by the deploy target on every deploy. `protocol` is http or h2c, `connect_timeout` the seconds to open the connection to the app, `response_timeout` the seconds the app has to start its answer; one left out stays as the proxy has it."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any

from action_platform.core.exception import ConfigError

if TYPE_CHECKING:
    from action_platform.abc.deploy_target import DeployTarget

PROTOCOLS = ("http", "h2c")
TIMEOUTS = ("connect_timeout", "response_timeout")
OPTIONS = ("protocol", *TIMEOUTS)
MAX_TIMEOUT = 3600


@dataclass(frozen=True)
class ProxySpec:
    """An empty `protocol` and a timeout of 0 leave that option to the proxy."""

    protocol: str = ""
    connect_timeout: int = 0
    response_timeout: int = 0

    @property
    def options(self) -> dict[str, str | int]:
        """The options that are set."""
        return {name: value for name, value in asdict(self).items() if value}

    def __str__(self) -> str:
        return ", ".join(
            f"{name} {value}s" if name in TIMEOUTS else f"{name} {value}"
            for name, value in self.options.items()
        )


def parse_proxy(raw: Any, scope: str) -> ProxySpec:
    """The `proxy` table of the scope called `scope`."""
    if raw is None:
        return ProxySpec()

    if not isinstance(raw, dict):
        raise ConfigError(f"scope {scope!r}: proxy must be a table")

    unknown = sorted(set(raw) - set(OPTIONS))

    if unknown:
        raise ConfigError(
            f"scope {scope!r}: proxy has no option {', '.join(unknown)}; it takes {', '.join(OPTIONS)}"
        )

    protocol = raw.get("protocol") or ""

    if protocol and protocol not in PROTOCOLS:
        raise ConfigError(
            f"scope {scope!r}: proxy protocol {protocol!r} is not one of {', '.join(PROTOCOLS)}"
        )

    return ProxySpec(protocol, *(_seconds(raw, name, scope) for name in TIMEOUTS))


def _seconds(raw: dict[str, Any], name: str, scope: str) -> int:
    value = raw.get(name) or 0

    if type(value) is not int or not 0 <= value <= MAX_TIMEOUT:
        raise ConfigError(
            f"scope {scope!r}: proxy {name} must be whole seconds up to {MAX_TIMEOUT}, not {value!r}"
        )

    return value


def unsupported(target: DeployTarget, proxy: ProxySpec) -> list[str]:
    """The options set in `proxy` that `target` does not apply."""
    supported: frozenset[str] = getattr(target, "proxy_options", frozenset())

    return [name for name in proxy.options if name not in supported]


def proxy_problem(
    targets: list[DeployTarget], proxy: ProxySpec, scope: str
) -> str | None:
    """Why the proxy options of `scope` would be lost: the ones none of `targets` applies; None when each has a target."""
    lost = [
        name
        for name in proxy.options
        if all(name in unsupported(t, proxy) for t in targets)
    ]

    if not lost:
        return None

    names = ", ".join(t.name for t in targets) or "none"

    return f"scope {scope!r} sets the proxy {', '.join(lost)} and no deploy target of it applies that (targets: {names}): update the target's plugin, or clear the option on the scope"
