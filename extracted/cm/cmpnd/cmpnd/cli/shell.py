"""Interactive `cmpnd` shell.

Bare ``cmpnd`` (no subcommand) drops into a Python REPL with platform
entities preloaded as tab-completable registries (``deps`` for
deployments, future: ``progs``, ``traces``, ``datasets``, ``evals``,
``opts``). Actions live as methods on entity objects:

    d = deps.d_a1b2c3d4    # tab-complete from live deployments
    d.status()
    d.run({"question": "..."})

We reuse the Python REPL rather than building a custom prompt_toolkit
shell — the audience is DSPy engineers who already think in Python, and
attribute-style tab-completion via ``__dir__`` works in both IPython and
the stdlib ``code`` fallback.

Adding a new entity type
------------------------
Subclass :class:`Entity` with action methods, then instantiate
:class:`Registry` with a ``fetch`` callable, a ``key`` function that
returns a Python-safe attribute name per record, and the entity class.
The registry handles caching, ``__dir__``, ``__iter__``, indexing,
``refresh()``, and ``AttributeError`` semantics for free.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

from .. import _account, _traces
from . import api_client, commands, credentials, trace_render, verbs
from .commands import feedback as feedback_commands

# --------------------------------------------------------------------------
# Config + dismissible-tips marker
# --------------------------------------------------------------------------


def _config_dir() -> Path:
    return credentials.config_dir()


def _tips_marker() -> Path:
    return _config_dir() / "shell_tips_dismissed"


def _tips_dismissed() -> bool:
    return _tips_marker().exists()


def _dismiss_tips() -> None:
    d = _config_dir()
    d.mkdir(parents=True, exist_ok=True)
    _tips_marker().touch()


def _restore_tips() -> None:
    m = _tips_marker()
    if m.exists():
        m.unlink()


# --------------------------------------------------------------------------
# Banner rendering
# --------------------------------------------------------------------------


_USE_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None
_CODES = {
    "reset": "\x1b[0m",
    "bold": "\x1b[1m",
    "dim": "\x1b[2m",
    "yellow": "\x1b[33m",
    "green": "\x1b[32m",
}


def _c(s: str, color: str) -> str:
    if not _USE_COLOR:
        return s
    return f"{_CODES[color]}{s}{_CODES['reset']}"


def _logged_out_banner(endpoint: str) -> str:
    return (
        f"{_c('cmpnd shell', 'bold')} — not signed in ({endpoint}).\n"
        f"  Run {_c('cmpnd login', 'bold')}, or set {_c('CMPND_API_KEY', 'bold')} (and optionally "
        f"{_c('CMPND_ENDPOINT', 'bold')}), then restart.\n"
    )


def _tips_banner(endpoint: str) -> str:
    example = _c("d = deps.<TAB>; d.status(); d.run({'q': '...'})", "dim")
    return (
        f"{_c('cmpnd shell', 'bold')} — {endpoint}\n"
        f"  Tab-completable: deps. Functions: ps(), deploy(path), whoami().\n"
        f"  Example: {example}\n"
        f"  {_c('tips_off()', 'dim')} to hide this banner next time; "
        f"{_c('tips()', 'dim')} to show it.\n"
    )


def _short_banner(endpoint: str) -> str:
    return f"{_c('cmpnd shell', 'bold')} — {endpoint}. {_c('tips()', 'dim')} to see them.\n"


# --------------------------------------------------------------------------
# Reusable entity + registry primitives
# --------------------------------------------------------------------------


def _args(**kw: Any) -> SimpleNamespace:
    """Build a fake argparse Namespace for reusing the CLI top-level handlers."""
    kw.setdefault("json", False)
    return SimpleNamespace(**kw)


class Entity:
    """Base for a single platform entity exposed through a registry.

    Subclasses set ``_id_field`` and ``_label_field`` and add action
    methods. ``record`` is the raw API dict; subclasses may pull fields
    out into attributes for nicer REPL discovery.
    """

    _id_field: str = "id"
    _label_field: str | None = None

    def __init__(self, client: api_client.ApiClient, record: dict[str, Any]):
        self._client = client
        self._record = record
        self.id = record[self._id_field]
        if self._label_field:
            self.label = record.get(self._label_field)

    def __repr__(self) -> str:
        label = getattr(self, "label", None)
        suffix = f" {label!r}" if label else ""
        return f"<{type(self).__name__} {self.id}{suffix}>"


class Registry:
    """Lazy, tab-completable registry of entities keyed by attribute name.

    ``fetch(client) -> list[dict]`` is called once per session (until
    ``refresh()``). ``key(record) -> str`` must return a Python-safe
    identifier; collisions get a numeric suffix.
    """

    def __init__(
        self,
        client: api_client.ApiClient,
        *,
        fetch: Callable[[api_client.ApiClient], list[dict[str, Any]]],
        key: Callable[[dict[str, Any]], str],
        wrap: Callable[[api_client.ApiClient, dict[str, Any]], Entity],
    ) -> None:
        self._client = client
        self._fetch = fetch
        self._key = key
        self._wrap = wrap
        self._cache: dict[str, Entity] | None = None

    def _load(self) -> dict[str, Entity]:
        if self._cache is None:
            cache: dict[str, Entity] = {}
            for record in self._fetch(self._client):
                base = self._key(record)
                name = base
                # Resolve collisions deterministically; the first-seen record
                # keeps the short name, subsequent ones get _2, _3, ...
                i = 2
                while name in cache:
                    name = f"{base}_{i}"
                    i += 1
                cache[name] = self._wrap(self._client, record)
            self._cache = cache
        return self._cache

    def __dir__(self) -> list[str]:
        return [*self._load().keys(), "refresh", "all", "ids"]

    def __getattr__(self, name: str) -> Entity:
        # __getattr__ is only consulted when normal lookup fails, so
        # _cache / _client / _fetch resolve via the instance dict first.
        # Dunders and leading-underscore names must not trigger a fetch.
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._load()[name]
        except KeyError:
            raise AttributeError(name) from None

    def __iter__(self):
        return iter(self._load().values())

    def __len__(self) -> int:
        return len(self._load())

    def __getitem__(self, k: int | str) -> Entity:
        if isinstance(k, int):
            return list(self._load().values())[k]
        return self._load()[k]

    def __repr__(self) -> str:
        # Don't fetch from __repr__; debuggers / exception printing call
        # repr() and shouldn't trigger network. Tab-completion (which
        # already had to run for the user to type a useful expression)
        # populates the cache.
        if self._cache is None:
            return "<Registry (unloaded; tab-complete or call .all() to fetch)>"
        render = getattr(self._wrap, "_render_table", None)
        if render is not None:
            try:
                return render(list(self._cache.values()))
            except Exception:
                pass
        return f"<Registry n={len(self._cache)}>"

    def refresh(self) -> "Registry":
        """Drop the cache; the next access re-fetches from the API."""
        self._cache = None
        return self

    def all(self) -> list[Entity]:
        return list(self._load().values())

    def ids(self) -> list[str]:
        return list(self._load().keys())


# --------------------------------------------------------------------------
# Trace entity
# --------------------------------------------------------------------------


def _trace_key(record: dict[str, Any]) -> str:
    """Python-safe attribute name for a trace record.

    Delegates to ``top._trace_attr_name`` so the shell and CLI agree on
    the form (the CLI uses it when rendering tables in shell mode).
    """
    return commands.top._trace_attr_name(record["trace_id"])


class Trace(Entity):
    """A single trace, addressable as ``deps.d_xxx.traces.t_abc12345``."""

    _id_field = "trace_id"

    def __init__(self, client: api_client.ApiClient, record: dict[str, Any]):
        super().__init__(client, record)
        self.status_str = record.get("status")
        self.start_time = record.get("start_time")
        # The program's own name (None when it has none) and the root module's
        # class.
        self.program_name, self.module_class = trace_render.program_and_module(record)

    def __repr__(self) -> str:
        short = self.id.replace("-", "")[:12]
        program, module = commands.top.trace_program_cells(self._record)
        age = commands.top._age(self.start_time)
        return f"<Trace {short} status={self.status_str} program={program!r} module={module!r} age={age}>"

    def inspect(self, expand: bool = False) -> dict[str, Any]:
        """Return the trace and every span, bodies as stored unless ``expand``
        (what ``cmpnd.traces.show`` returns)."""
        document = _traces.read_document(self._client, self.id)
        return _traces.expand_document(document) if expand else document

    @classmethod
    def _render_table(cls, entities: list["Trace"]) -> str:
        return commands.top.render_traces_table([e._record for e in entities])


# --------------------------------------------------------------------------
# Deployment entity
# --------------------------------------------------------------------------


def _deployment_key(record: dict[str, Any]) -> str:
    """Python-safe attribute name for a deployment record.

    Delegates to ``top._attr_name``; the CLI uses the same helper when
    rendering tables in shell mode so the column shows the exact string
    the user can tab-complete.
    """
    return commands.top._attr_name(record["deployment_id"])


def _deployment_fetch(client: api_client.ApiClient) -> list[dict[str, Any]]:
    page = client.get("/api/v1/deployments", params={"per_page": "200"})
    return page.get("deployments", [])


@verbs.assert_entity_methods
class Deployment(Entity):
    """A single deployment, addressable by its id, as ``deps.d_4DXD794zNvJTab``.

    Decorated with :func:`cmpnd.cli.verbs.assert_entity_methods` so the
    class fails to import if VERBS declares an entity verb that doesn't
    have a matching method here — closing the "shell verb silently
    disappeared" drift mode at class-definition time.
    """

    _id_field = "deployment_id"
    _label_field = "program_name"

    def __init__(self, client: api_client.ApiClient, record: dict[str, Any]):
        super().__init__(client, record)
        self.status_str = record.get("status")
        self.model = record.get("litellm_model")
        self._run_signature_bound = False
        self._run_signature_error: api_client.CliError | None = None

    def __getattribute__(self, name: str) -> Any:
        if name == "run":
            bound = object.__getattribute__(self, "_run_signature_bound")
            if not bound:
                object.__getattribute__(self, "_bind_run_signature")()
        return super().__getattribute__(name)

    def _bind_run_signature(self) -> None:
        """Advertise the program's input fields on ``self.run``.

        IPython / Jedi introspects ``inspect.signature(d.run)`` to drive
        tab-completion. Python's call machinery uses the underlying
        function's real parameters at runtime, so setting __signature__
        is purely a hint — the implementation still routes through
        ``**kwargs`` and the body / kwargs validation in ``run``.
        """
        self._run_signature_bound = True
        try:
            schema = commands.top._schema_data(self._client, self.id)
        except api_client.CliError as exc:
            self._run_signature_error = exc
            return
        inputs = schema["input_fields"]
        if inputs is None:
            return
        import keyword

        if "body" in inputs or any(not name.isidentifier() or keyword.iskeyword(name) for name in inputs):
            return

        import inspect

        cls_run = type(self).run

        def run(body: Any = None, **kwargs: Any) -> None:
            return cls_run(self, body, **kwargs)

        params = [
            inspect.Parameter("body", inspect.Parameter.POSITIONAL_OR_KEYWORD, default=None),
            *[inspect.Parameter(n, inspect.Parameter.KEYWORD_ONLY) for n in inputs],
        ]
        # setattr instead of direct assignment: FunctionType doesn't declare
        # __signature__ in its stubs, but the runtime honors it via
        # inspect.signature(). setattr sidesteps reportFunctionMemberAccess.
        setattr(run, "__signature__", inspect.Signature(params))
        run.__doc__ = cls_run.__doc__
        run.__name__ = "run"
        self.run = run

    def __repr__(self) -> str:
        label = self.label or "—"
        return f"<Deployment {commands.top._short_id(self.id)} status={self.status_str} program={label!r}>"

    def status(self, follow: bool = False, timeout: int = 600) -> None:
        """Print lifecycle status. ``follow=True`` polls until terminal."""
        commands.top.cmd_status(self._client, _args(id=self.id, follow=follow, timeout=timeout))

    def logs(self) -> None:
        """Narrative timeline + per-deployment trace summary."""
        commands.top.cmd_logs(self._client, _args(id=self.id))

    def inspect(self, source: bool | str = False) -> dict[str, Any] | bytes:
        """Return the record, or authored source with ``source=True`` or a path."""
        if source:
            member = source if isinstance(source, str) else ""
            if member == "":
                listing = self._client.get(f"/api/v1/deployments/{self.id}/source")
                member = listing["program"]
            return self._client.get_bytes(f"/api/v1/deployments/{self.id}/source", params={"path": member})
        return self._client.get(f"/api/v1/deployments/{self.id}")

    def schema(self) -> dict[str, Any]:
        """Return the program's input/output field names (no printing)."""
        return commands.top._schema_data(self._client, self.id)

    def download(self, directory: str | None = None, zip: str | None = None) -> str:
        """Save this deployment's download and return where it landed.

        Unpacks into ``directory`` (default: the deployment id), or writes the ZIP to
        ``zip``. The download runs outside cmpnd: its source as deployed, program.json,
        main.py, .env.example, requirements.txt, README.md, and mcp_servers.json for a
        program with MCP tools.
        """
        return str(commands.top.download_deployment(self._client, self.id, directory, zip))

    def sample(self) -> dict[str, Any]:
        """Return one recorded example input for this program (no printing)."""
        return commands.top._sample_data(self._client, self.id)

    def run(self, body: Any = None, **kwargs: Any) -> None:
        """Run this deployment.

        Accepts either a dict / JSON-string body::

            d.run({"question": "what is 2+2?"})

        or named kwargs matching the program's input fields::

            d.run(question="what is 2+2?")

        Mixing the two forms raises TypeError — the dispatch is meant to
        be unambiguous at the call site, not "merge if both."
        """
        if body is not None and kwargs:
            raise TypeError("pass either a body dict or kwargs, not both")
        if body is None:
            body = kwargs
        body_str = body if isinstance(body, str) else json.dumps(body)
        commands.top.cmd_run(self._client, _args(id=self.id, body=body_str))

    def watch(self, timeout: int = 600) -> None:
        """Block until ready / failed."""
        self.status(follow=True, timeout=timeout)

    @classmethod
    def _render_table(cls, entities: list["Deployment"]) -> str:
        """Render a list of Deployments as the `cmpnd ps` table.

        Used by `Registry.__repr__` so that typing `deps` at the REPL
        prints the same table the CLI shows.
        """
        return commands.top.render_deployments_table([e._record for e in entities])

    @property
    def traces(self) -> "Registry":
        """Tab-completable registry of traces stamped with this deployment_id.

        Lazy: the first attribute access fetches; subsequent ones hit the
        cache until ``.traces.refresh()``.
        """
        cached = self.__dict__.get("_traces_registry")
        if cached is not None:
            return cached

        deployment_id = self.id

        def _fetch(client: api_client.ApiClient) -> list[dict[str, Any]]:
            resp = client.post(
                # max_window: this registry is scoped to one deployment, so the
                # route's default window would hide the traces of anything not
                # run recently. It widens the window rather than removing it.
                "/api/v1/traces/search",
                json={"deployment_id": deployment_id, "page_size": 200, "max_window": True},
            )
            return resp.get("traces", [])

        reg = Registry(self._client, fetch=_fetch, key=_trace_key, wrap=Trace)
        self.__dict__["_traces_registry"] = reg
        return reg


# --------------------------------------------------------------------------
# Namespace assembly
# --------------------------------------------------------------------------


def _make_namespace(client: api_client.ApiClient, endpoint: str) -> dict[str, Any]:
    """Build the curated dict injected into the REPL's globals.

    Entity actions live on the entity objects (``deps.d_a1b2.status()``)
    rather than as string-id-taking free functions, so tab-completion
    from the registry is the only path users need.
    """
    deps = Registry(
        client,
        fetch=_deployment_fetch,
        key=_deployment_key,
        wrap=Deployment,
    )

    def ps(status: str | None = None, limit: int = 50) -> None:
        """List deployments as a table (Docker ``ps``-style)."""
        commands.top.cmd_ps(client, _args(status=status, limit=limit))

    def checkout(program: str) -> dict[str, Any]:
        """Check out the latest accepted program source locally."""
        from . import git_source

        return git_source.checkout(client, program)

    def deploy(
        source: str,
        entrypoint: str = "program",
        source_root: str | None = None,
        include: list[str] | None = None,
        program: str | None = None,
        *,
        frontend: bool = False,
        dry_run: bool = False,
        yes: bool = False,
    ) -> Deployment | dict[str, Any]:
        """Deploy a program directory, a Python file or ``"-"`` for stdin.

        A directory returns the Git review or publication record. Pass
        ``dry_run=True`` to review it without sharing history.

        ``program`` is the program name of the deployment. The platform makes the
        program the first time your organization uses the program name. A fresh
        child imports the staged bundle. The shell
        does not execute the file in its own process. Returns the
        new Deployment entity so you can chain ``.watch()`` / ``.run({...})``
        directly; also invalidates ``deps`` so the new deployment shows up
        on the next access.
        """
        from .. import authored, deployment

        if source and Path(source).expanduser().is_dir():
            from . import git_source

            if entrypoint != "program" or source_root or include:
                raise api_client.CliError("Directory deploys use the settings and files in the reviewed Git tree.")
            result = git_source.deploy(
                client, Path(source).expanduser(), program, frontend=frontend, dry_run=dry_run, yes=yes
            )
            if not dry_run:
                deps.refresh()
            return result
        if frontend or dry_run or yes:
            raise api_client.CliError("frontend, dry_run and yes require a program directory.")
        program_name = commands.top._program_args(_args(program_name=program), "deploy")
        if source in ("-", None):
            prepared = authored.prepare_stdin(
                sys.stdin.buffer.read(),
                entrypoint=entrypoint,
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
        else:
            prepared = authored.prepare_file(
                Path(source).expanduser(),
                entrypoint=entrypoint,
                source_root=Path(source_root).expanduser() if source_root else None,
                includes=[Path(item).expanduser() for item in include or []],
                api_key=client._api_key,
                endpoint=client.endpoints,
            )
        sys.stderr.write(_c("deploying…\n", "dim"))
        sys.stderr.flush()
        deployed = deployment.deploy_bundle(
            prepared.bundle, prepared.facts, program_name=program_name, config=commands.top.sdk_config(client)
        )

        record = client.get(f"/api/v1/deployments/{deployed.deployment_id}")
        deps.refresh()  # new deployment becomes visible in the registry
        return Deployment(client, record)

    def optimize(
        optimizer: str,
        source: str,
        deployment_id: str | None = None,
        reflection_model: str | None = None,
        source_root: str | None = None,
        include: list[str] | None = None,
        seed: int = 0,
        program: str | None = None,
        labels: dict[str, str | list[str]] | None = None,
        max_proposals: int | None = None,
        reflection_minibatch_size: int | None = None,
        check_fraction: float | None = None,
        n_folds: int | None = None,
        max_questions: int | None = None,
        C: float | None = None,
        class_weight: str | dict[int, float] | None = None,
    ) -> Deployment:
        """Optimize a DSPy program: ``optimize("gepa", "task.py")``.

        The optimizer is first (mirroring the API's ``/optimize/{optimizer}``).
        The file — a .py file or ``"-"`` for stdin — binds ``metric``, ``trainset``,
        ``valset``, ``program`` unless ``deployment_id`` names one, and ``proposer``
        when the run brings its own. It is staged and imported in a fresh child rather
        than executed here, so what scores the run is the file's own bytes. ``include``
        adds the siblings it imports and the files it reads. Returns the best
        deployment as a Deployment entity, as ``deploy`` does, so ``.run({...})``
        runs it, and prints the best score; ``deps`` is refreshed so the result
        deployment shows up. ``program`` is the
        program name of the program being optimized, as ``deploy`` takes it.
        ``labels`` label every trace the run produces, as ``--label`` does on
        ``cmpnd optimize``: ``labels={"experiment": "tone-v3"}``.
        """
        result = commands.top.cmd_optimize(
            client,
            _args(
                source=source,
                optimizer=optimizer,
                deployment_id=deployment_id,
                program_name=program,
                reflection_model=reflection_model,
                source_root=source_root,
                include=list(include or []),
                seed=seed,
                labels=labels,
                max_proposals=max_proposals,
                reflection_minibatch_size=reflection_minibatch_size,
                check_fraction=check_fraction,
                n_folds=n_folds,
                max_questions=max_questions,
                C=C,
                class_weight=class_weight,
            ),
        )
        record = client.get(f"/api/v1/deployments/{result.deployment_id}")
        deps.refresh()  # result deployment becomes visible in the registry
        return Deployment(client, record)

    def whoami() -> dict[str, Any]:
        return client.get("/api/v1/auth/me")

    def tips_off() -> None:
        _dismiss_tips()
        print("Tips dismissed. `tips()` still shows them; `tips_on()` restores the startup banner.")

    def tips_on() -> None:
        _restore_tips()
        print("Tips restored. They'll show again next time you start `cmpnd`.")

    def tips() -> None:
        # Deliberately not named `help`: shadowing the builtin would break
        # `help(SomeModule)` — the natural Python doc-lookup idiom DSPy
        # users reach for. Bare `tips()` re-displays the startup banner.
        print(_tips_banner(endpoint))

    def feedback(problem: str | None = None, idea: str | None = None) -> None:
        """Send feedback about Cmpnd to the Cmpnd team: ``feedback(idea="...")``.

        Give exactly one of ``problem`` and ``idea``. For feedback on a
        program's output, use ``cmpnd assessments create``.
        """
        if (problem is None) == (idea is None):
            raise ValueError("Give exactly one of problem and idea.")
        feedback_commands.cmd_feedback(client, _args(problem=problem, idea=idea, json=False))

    namespace: dict[str, object] = {
        "deps": deps,
        "ps": ps,
        "checkout": checkout,
        "deploy": deploy,
        "whoami": whoami,
        "tips_off": tips_off,
        "tips_on": tips_on,
        "tips": tips,
        "client": client,
    }
    namespace["optimize"] = optimize
    namespace["feedback"] = feedback
    return namespace


# --------------------------------------------------------------------------
# REPL launch
# --------------------------------------------------------------------------


def _enable_readline(namespace: dict[str, Any]) -> None:
    """Wire Tab completion + persistent history for the stdlib ``code`` REPL.

    Without this, hitting Tab inserts a literal tab character — `code` does
    not configure readline on its own. macOS Python typically links against
    libedit, which uses a different bind syntax than GNU readline; detect
    via ``readline.__doc__`` to pick the right one.
    """
    try:
        import readline
        import rlcompleter
    except ImportError:
        return

    readline.set_completer(rlcompleter.Completer(namespace).complete)
    if "libedit" in (readline.__doc__ or ""):
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")

    history = _config_dir() / "shell_history"
    try:
        history.parent.mkdir(parents=True, exist_ok=True)
        if history.exists():
            readline.read_history_file(str(history))
    except OSError:
        return

    import atexit

    def _save_history() -> None:
        try:
            readline.write_history_file(str(history))
        except OSError:
            pass

    atexit.register(_save_history)


_NO_IPYTHON_HINT = "IPython is not installed. For completion and history, run: pip install 'cmpnd[shell]'\n"


def _launch_repl(namespace: dict[str, Any], banner: str) -> None:
    """Prefer IPython (Jedi completion, history, multi-line); fall back to stdlib.

    IPython ships in the optional ``cmpnd[shell]`` extra. Without it, the shell
    prints one line that names the extra and runs on ``code.interact``.
    """
    try:
        import IPython
        import traitlets.config
    except ImportError:
        import code

        sys.stderr.write(_NO_IPYTHON_HINT)
        sys.stderr.flush()
        _enable_readline(namespace)
        sys.stdout.write(banner)
        sys.stdout.flush()
        code.interact(banner="", local=namespace, exitmsg="")
        return

    cfg = traitlets.config.Config()
    cfg.TerminalInteractiveShell.banner1 = banner
    cfg.TerminalInteractiveShell.banner2 = ""
    cfg.TerminalInteractiveShell.confirm_exit = False
    # IPython 9.x appends a random "Tip: use %timeit ..." after banner2.
    # Suppress — our own banner already tells users what to type.
    cfg.TerminalInteractiveShell.enable_tip = False
    IPython.start_ipython(argv=[], user_ns=namespace, config=cfg)


def launch(api_key: str | None = None, endpoint: str | None = None) -> None:
    """Entry point for the bare ``cmpnd`` invocation."""
    # Flip top.py into shell-aware hint mode so handler output suggests
    # `deps.d_xxx.run({...})` instead of `cmpnd run d_xxx '{...}'`.
    commands.top._SHELL_MODE = True

    # --endpoint wins over the API and ingest overrides; CMPND_ENDPOINT or the default takes them.
    addresses = _account.endpoints(endpoint)
    endpoint = addresses.app
    # Mirror resolve_config's precedence so `cmpnd login` carries into the
    # REPL: flag → env → stored credentials keyed by endpoint. Without the
    # credentials fallback, a stale CMPND_API_KEY env from another context
    # silently wins and produces a 401 on the first request.
    api_key = api_key or os.environ.get("CMPND_API_KEY") or credentials.load(endpoint)

    if not api_key:
        # No `help` shadow here — the logged-out banner is shown on launch
        # and the only useful next step is setting CMPND_API_KEY and
        # restarting, which the banner explains. `tips()` would only
        # re-print what's already on screen, and keeping builtin `help`
        # intact lets users still run `help(some_module)`.
        _launch_repl({}, _logged_out_banner(endpoint))
        return

    client = api_client.ApiClient(api_client.scope_key(api_key, endpoint), addresses)
    namespace = _make_namespace(client, endpoint)
    banner = _short_banner(endpoint) if _tips_dismissed() else _tips_banner(endpoint)
    _launch_repl(namespace, banner)
