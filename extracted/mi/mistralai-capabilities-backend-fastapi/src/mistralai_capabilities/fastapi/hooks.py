"""Deterministic app-local extension hooks for the generated FastAPI host.

Each catalog runs in a fixed order: by the hook module's optional ``order`` (an ``int``, default
``0``), then by file name. Startup hooks run lowest first and shutdown hooks run in the reverse
order, so a hook with a lower ``order`` starts first and stops last. A hook that closes something
the other hooks or their background tasks still use declares a negative ``order`` so it stops after
them: fastapi-cache's ``cache`` hook (``-50``, closes the cache) and fastapi-postgres's ``database``
hook (``-100``, disposes the engine).
"""

import asyncio
import importlib
import importlib.util
import logging
import pkgutil
from collections.abc import Awaitable, Callable, Mapping
from types import MappingProxyType, ModuleType

from fastapi import FastAPI

ConfigureHook = Callable[[FastAPI], None]
AsyncHook = Callable[[FastAPI], Awaitable[None]]
Probe = Callable[[], Awaitable[bool]]
type HookEntry[H] = tuple[str, H] | tuple[str, H, int]
type OrderedEntry[H] = tuple[str, H, int]

logger = logging.getLogger(__name__)


class FastAPIHookDiscoveryError(RuntimeError):
    """A hook catalog or lifecycle transition could not be used safely."""


class FastAPIHooks:
    def __init__(
        self,
        *,
        configure_hooks: tuple[HookEntry[ConfigureHook], ...] = (),
        startup_hooks: tuple[HookEntry[AsyncHook], ...] = (),
        shutdown_hooks: tuple[HookEntry[AsyncHook], ...] = (),
        report_checks: tuple[HookEntry[Probe], ...] = (),
        readiness_checks: tuple[HookEntry[Probe], ...] = (),
        metadata_values: Mapping[str, str | None] | None = None,
    ) -> None:
        # The one canonical catalog per kind, with each entry's ``order``: the public pair catalogs
        # below are read-only views of it, and compose() reads it, so what runs is what composes.
        self._configure = _sorted_catalog("configure", configure_hooks)
        self._startup = _sorted_catalog("startup", startup_hooks)
        self._shutdown = _sorted_catalog("shutdown", shutdown_hooks)
        self._report = _sorted_catalog("report", report_checks)
        self._readiness = _sorted_catalog("readiness", readiness_checks)
        metadata = dict(metadata_values or {})
        self.metadata_values: Mapping[str, str | None] = MappingProxyType(
            dict(sorted(metadata.items()))
        )
        self._configured_app: FastAPI | None = None
        self._startup_attempted = False
        self._shutdown_complete = False

    @property
    def configure_hooks(self) -> tuple[tuple[str, ConfigureHook], ...]:
        return _pairs(self._configure)

    @property
    def startup_hooks(self) -> tuple[tuple[str, AsyncHook], ...]:
        return _pairs(self._startup)

    @property
    def shutdown_hooks(self) -> tuple[tuple[str, AsyncHook], ...]:
        return _pairs(self._shutdown)

    @property
    def report_checks(self) -> tuple[tuple[str, Probe], ...]:
        return _pairs(self._report)

    @property
    def readiness_checks(self) -> tuple[tuple[str, Probe], ...]:
        return _pairs(self._readiness)

    @classmethod
    def discover(cls, root: str = "api") -> "FastAPIHooks":
        metadata_providers = _discover(f"{root}.health.metadata", "metadata")
        return cls(
            configure_hooks=_discover(f"{root}.configure", "configure"),
            startup_hooks=_discover(f"{root}.lifespan.startup", "startup"),
            shutdown_hooks=_discover(f"{root}.lifespan.shutdown", "shutdown"),
            report_checks=_discover(f"{root}.health.report", "check"),
            readiness_checks=_discover(f"{root}.health.ready", "check"),
            metadata_values={
                name: provider() for name, provider, _ in metadata_providers
            },
        )

    @classmethod
    def empty(cls) -> "FastAPIHooks":
        return cls()

    @classmethod
    def compose(cls, *hook_sets: "FastAPIHooks") -> "FastAPIHooks":
        metadata: dict[str, str | None] = {}
        for hooks in hook_sets:
            for key, value in hooks.metadata_values.items():
                if key in metadata:
                    raise FastAPIHookDiscoveryError(f"duplicate metadata hook {key!r}")
                metadata[key] = value
        return cls(
            configure_hooks=tuple(e for hooks in hook_sets for e in hooks._configure),
            startup_hooks=tuple(e for hooks in hook_sets for e in hooks._startup),
            shutdown_hooks=tuple(e for hooks in hook_sets for e in hooks._shutdown),
            report_checks=tuple(e for hooks in hook_sets for e in hooks._report),
            readiness_checks=tuple(e for hooks in hook_sets for e in hooks._readiness),
            metadata_values=metadata,
        )

    def configure(self, app: FastAPI) -> None:
        if self._configured_app is not None:
            detail = (
                "the same app" if self._configured_app is app else "a different app"
            )
            raise FastAPIHookDiscoveryError(f"configure hooks already ran for {detail}")
        self._configured_app = app
        for _, hook in self.configure_hooks:
            hook(app)

    async def startup(self, app: FastAPI) -> None:
        self._require_configured_app(app)
        if self._startup_attempted:
            raise FastAPIHookDiscoveryError("startup hooks were already attempted")
        self._startup_attempted = True
        for _, hook in self.startup_hooks:
            await hook(app)

    async def shutdown(self, app: FastAPI) -> None:
        self._require_configured_app(app)
        if not self._startup_attempted:
            raise FastAPIHookDiscoveryError("shutdown requires a startup attempt")
        if self._shutdown_complete:
            raise FastAPIHookDiscoveryError("shutdown hooks already ran")
        self._shutdown_complete = True
        failures: list[Exception] = []
        for _, hook in reversed(self.shutdown_hooks):
            try:
                await hook(app)
            except Exception as error:
                failures.append(error)
        if failures:
            raise ExceptionGroup("FastAPI shutdown hook failures", failures)

    async def report(self) -> dict[str, bool]:
        return await _run_probes(self.report_checks)

    async def ready(self) -> dict[str, bool]:
        return await _run_probes(self.readiness_checks)

    def _require_configured_app(self, app: FastAPI) -> None:
        if self._configured_app is None:
            raise FastAPIHookDiscoveryError("configure hooks have not run")
        if self._configured_app is not app:
            raise FastAPIHookDiscoveryError("hooks cannot run for a different app")


def _sorted_catalog[H](
    name: str, entries: tuple[HookEntry[H], ...]
) -> tuple[OrderedEntry[H], ...]:
    """Sort by (order, name); an entry without an order has order 0."""
    normalised: list[OrderedEntry[H]] = []
    for entry in entries:
        key, hook, order = entry if len(entry) == 3 else (*entry, 0)
        _check_order(order, f"{name} hook {key!r}")
        normalised.append((key, hook, order))
    normalised.sort(key=lambda entry: (entry[2], entry[0]))
    seen: set[str] = set()
    for key, _, _ in normalised:
        if key in seen:
            raise FastAPIHookDiscoveryError(f"duplicate {name} hook {key!r}")
        seen.add(key)
    return tuple(normalised)


def _pairs[H](catalog: tuple[OrderedEntry[H], ...]) -> tuple[tuple[str, H], ...]:
    return tuple((key, hook) for key, hook, _ in catalog)


def _check_order(order: object, what: str) -> None:
    if type(order) is not int:
        raise FastAPIHookDiscoveryError(
            f"{what} declares order = {order!r}: order must be an int"
        )


def _discover(package: str, declaration: str):
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError as error:
        missing = error.name or ""
        if package == missing or package.startswith(f"{missing}."):
            spec = None
        else:
            raise FastAPIHookDiscoveryError(
                f"FastAPI hook package {package!r} could not be inspected: {error}"
            ) from error
    except Exception as error:
        raise FastAPIHookDiscoveryError(
            f"FastAPI hook package {package!r} could not be inspected: {error}"
        ) from error
    if spec is None:
        logger.debug(
            "no FastAPI hook package %r installed; using an empty catalog", package
        )
        return ()
    if spec.submodule_search_locations is None:
        raise FastAPIHookDiscoveryError(
            f"FastAPI hook package {package!r} is a module, not a package"
        )

    found = pkgutil.iter_modules(spec.submodule_search_locations, prefix=f"{package}.")
    hooks = []
    seen: set[str] = set()
    for _, module_name, _ in sorted(found, key=lambda entry: entry[1]):
        key = module_name.rpartition(".")[2]
        if key.startswith("_"):
            continue
        if key in seen:
            raise FastAPIHookDiscoveryError(f"duplicate {package} hook {key!r}")
        seen.add(key)
        module = _import_module(module_name)
        if not hasattr(module, declaration):
            raise FastAPIHookDiscoveryError(
                f"FastAPI hook module {module_name!r} does not declare {declaration!r}"
            )
        hook = getattr(module, declaration)
        if not callable(hook):
            raise FastAPIHookDiscoveryError(
                f"FastAPI hook declaration {module_name}.{declaration} is {type(hook).__name__}, not callable"
            )
        order = getattr(module, "order", 0)
        _check_order(order, f"FastAPI hook module {module_name!r}")
        hooks.append((key, hook, order))
    return tuple(hooks)


def _import_module(module_name: str) -> ModuleType:
    try:
        return importlib.import_module(module_name)
    except Exception as error:
        raise FastAPIHookDiscoveryError(
            f"FastAPI hook module {module_name!r} could not be imported: {error}"
        ) from error


async def _run_probes(probes: tuple[tuple[str, Probe], ...]) -> dict[str, bool]:
    async def run(name: str, probe: Probe) -> bool:
        try:
            return await probe()
        except Exception:
            logger.exception("FastAPI health probe %r failed", name)
            return False

    results = await asyncio.gather(*(run(name, probe) for name, probe in probes))
    return {name: result for (name, _), result in zip(probes, results, strict=True)}
