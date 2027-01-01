# @scry.entry
# id: code.provider-seam~23d74c7e
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:providers", "providers", "topic:vendor-lock-in",
#        "vendor-lock-in", "topic:control-session", "control-session",
#        "topic:openrouter", "openrouter", "topic:spend-guard",
#        "spend-guard", "scope:lib", "lib"]
# summary: >
#   The provider seam. resolve_provider(role) reads providers.yaml and
#   returns what a control session or a voice-ask fork needs to run on a
#   named inference provider: base_url, api_key, model,
#   max_output_tokens and an env dict for ClaudeAgentOptions. A role with
#   no entry and no override returns None and the caller changes nothing,
#   and so does an entry that sets only max_turns. turn_limit(role) is
#   the SDK turn cap of a control or ask session: 0 in the entry means no
#   limit (None), unset means 50.
#   Roles: control, ask, and the background callers planner (dispatch
#   planning pass), progress (wake progress summarizer), summary
#   (running-context and call summary writers) and query (the Overseer's
#   scry query tool, voice_query.py), added by directive 306ab606
#   addenda b08ce37e and a7f9095b, and look (vision: look_at_page and
#   attached images, voice_look.py), and capture (the capture pass over
#   calls and typed chat, agent/lib/capture; REFLECT_CAPTURE_MODEL, box
#   login for a bare Claude name). resolve_caller(role, default) gives
#   a one-call caller its model and, for a named provider or a qwen/...
#   slug, the provider; any other model stays on the box login.
#   role_model(role, default) is the
#   background callers' one-line read: the role's model in effect, else
#   the caller's own default. resolve_model_provider(model) picks the
#   provider entry a provider-qualified slug (qwen/...) routes through
#   in agent/lib/llm.py. REFLECT_CONTROL_MODEL / REFLECT_ASK_MODEL /
#   REFLECT_PLANNER_MODEL / REFLECT_PROGRESS_MODEL / REFLECT_SUMMARY_MODEL
#   / REFLECT_QUERY_MODEL / REFLECT_LOOK_MODEL /
#   REFLECT_PHOTO_SPLIT_MODEL (the photo splitter's vision call)
#   (read from reflect.env by the one reader, so an edit applies without
#   a restart) override the role's model; with an override and no role
#   entry the provider is the table's sole provider. model_source(role)
#   reports the model in effect and its source (env, providers.yaml,
#   default) for `reflect model show`.
#   A missing provider, key file or model raises ProviderError with a plain
#   message naming the role and model; it never falls back to Claude
#   silently. authorize_spend(role, what) passes one turn or ask through
#   the spend guard. The key is read from the secrets folder and is never
#   printed: the returned ProviderConfig masks it in repr and str.
#   Also: resolve_provider, ProviderError, ProviderConfig, model_source,
#   authorize_spend, providers.yaml, role control ask planner progress
#   summary query, role_model, resolve_model_provider, background caller
#   roles, Overseer query tool role, OpenRouter env, REFLECT_CONTROL_MODEL,
#   REFLECT_ASK_MODEL, REFLECT_PLANNER_MODEL, REFLECT_PROGRESS_MODEL,
#   REFLECT_SUMMARY_MODEL, REFLECT_QUERY_MODEL, REFLECT_LOOK_MODEL,
#   look role, vision model, resolve_caller, turn_limit, max_turns 0,
#   unlimited turns, no turn limit,
#   reflect model set, ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN,
#   vendor lock-in.
# rationale: >
#   Control sessions and voice-ask forks read one process-wide
#   environment and name no model, so they could not use another
#   provider. This module is the one place that turns a role into a
#   provider's settings and keeps the key out of logs.
# applies: >
#   running a control session or ask fork on another provider, adding a
#   provider or role, changing the env a provider needs, setting the box
#   model with REFLECT_CONTROL_MODEL or REFLECT_ASK_MODEL, wiring a
#   background caller (planner, progress, summary, query, look) to its role,
#   routing a provider-qualified model slug in llm.py, reviewing how keys
#   are kept out of logs
# seeded_questions:
#   - "How does a control session pick its provider?"
#   - "Which roles does providers.yaml hold for background callers?"
#   - "role_model planner progress summary query default"
#   - "max_turns 0 means no turn limit"
#   - "Which role sets the vision model?"
#   - "Which role sets the Overseer query tool's model?"
#   - "resolve_model_provider qwen slug routing"
#   - "What env does OpenRouter need for the Claude Agent SDK?"
#   - "resolve_provider role control ask"
#   - "Why did resolve_provider raise ProviderError?"
#   - "How do I override reflect chat's model without a restart?"
#   - "REFLECT_CONTROL_MODEL REFLECT_ASK_MODEL override providers.yaml"
#   - "Where does reflect model show read the model from?"
# @scry.entry.end
"""Turn a role ("control", "ask") into the settings of an inference provider.

    from agent.lib import provider
    cfg = provider.resolve_provider("ask")
    if cfg is not None:
        options = ClaudeAgentOptions(model=cfg["model"], env=cfg["env"], ...)

``None`` means the role has no entry in ``providers.yaml``: change nothing.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

PROVIDERS_FILE = "providers.yaml"
ROLES = ("control", "ask", "planner", "progress", "summary", "query", "look",
         "photo_split", "answers", "model3d", "router", "capture")
# One-call roles whose bare Claude model name runs on the box's login.
BOX_LOGIN_ROLES = ("look", "answers", "model3d", "router", "capture")
DEFAULT_ESTIMATE_USD = 0.50
DEFAULT_MAX_OUTPUT_TOKENS = 4000
# The box-wide model override for each role, read from reflect.env (or a
# real process environment). Set by `reflect model set`; see model_source.
ENV_MODEL_KEYS = {"control": "REFLECT_CONTROL_MODEL", "ask": "REFLECT_ASK_MODEL",
                  "planner": "REFLECT_PLANNER_MODEL",
                  "progress": "REFLECT_PROGRESS_MODEL",
                  "summary": "REFLECT_SUMMARY_MODEL",
                  "query": "REFLECT_QUERY_MODEL",
                  "look": "REFLECT_LOOK_MODEL",
                  "photo_split": "REFLECT_PHOTO_SPLIT_MODEL",
                  "answers": "REFLECT_ANSWERS_MODEL",
                  "model3d": "REFLECT_MODEL3D_MODEL",
                  "router": "REFLECT_ROUTER_MODEL",
                  "capture": "REFLECT_CAPTURE_MODEL"}
_SECRET_KEYS = ("api_key",)
_SECRET_ENV = ("ANTHROPIC_AUTH_TOKEN",)


class ProviderError(Exception):
    """The provider table names something that is missing or malformed."""


class ProviderConfig(dict):
    """A resolved provider. A dict, but its repr and str hide the key and
    the token in ``env``, so a log line that formats it leaks nothing."""

    def _masked(self) -> dict:
        out = dict(self)
        for k in _SECRET_KEYS:
            if out.get(k):
                out[k] = "***"
        env = dict(out.get("env") or {})
        for k in _SECRET_ENV:
            if env.get(k):
                env[k] = "***"
        out["env"] = env
        return out

    def __repr__(self) -> str:
        return f"ProviderConfig({self._masked()!r})"

    __str__ = __repr__


def _root(root: str | Path | None) -> Path:
    if root:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def providers_path(root: str | Path | None = None) -> Path:
    return _root(root) / PROVIDERS_FILE


def _load(root: str | Path | None) -> dict:
    import yaml
    path = providers_path(root)
    if not path.is_file():
        return {}
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ProviderError(f"{PROVIDERS_FILE} cannot be read: {exc}") from None
    if not isinstance(raw, dict):
        raise ProviderError(f"{PROVIDERS_FILE} must be a mapping")
    return raw


def _secrets_dir(root: Path) -> Path:
    override = os.environ.get("REFLECT_SECRETS_DIR", "").strip()
    return Path(override) if override else root / "agent" / "secrets"


def _read_key(root: Path, filename: str, provider: str) -> str:
    name = Path(filename).name
    if not name or name != filename:
        raise ProviderError(
            f"provider {provider!r}: api_key_file must be a plain file name, "
            f"got {filename!r}")
    try:
        key = (_secrets_dir(root) / name).read_text(encoding="utf-8").strip()
    except OSError:
        raise ProviderError(
            f"provider {provider!r}: the key file {name!r} is missing from "
            f"the secrets folder. Save the key with: reflect secret put {name}"
        ) from None
    if not key:
        raise ProviderError(
            f"provider {provider!r}: the key file {name!r} is empty")
    return key


def _positive_int(value: Any, field: str, role: str) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = 0
    if n <= 0:
        raise ProviderError(
            f"role {role!r}: {field} must be a whole number above zero, "
            f"got {value!r}")
    return n


DEFAULT_MAX_TURNS = 50


def _turn_cap(value: Any, role: str) -> int:
    """A role's ``max_turns``: a whole number, 0 meaning no limit."""
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ProviderError(
            f"role {role!r}: max_turns must be a whole number, zero (no "
            f"limit) or above, got {value!r}")
    return value


def _limits_only(entry: dict) -> bool:
    """True for a role entry that sets only ``max_turns``: it names no
    provider and no model, so the role runs where it did without it."""
    return set(entry) == {"max_turns"}


def turn_limit(role: str, *, root: str | Path | None = None) -> int | None:
    """The SDK ``max_turns`` for *role*'s session: None (no limit) when the
    entry says 0, the entry's number when it gives one, and
    DEFAULT_MAX_TURNS when it gives none."""
    roles = _load(_root(root)).get("roles") or {}
    raw = roles.get(role) if isinstance(roles, dict) else None
    value = raw.get("max_turns") if isinstance(raw, dict) else None
    if value is None:
        return DEFAULT_MAX_TURNS
    return _turn_cap(value, role) or None


def _model_override(role: str, root: Path) -> str | None:
    """The role's model from REFLECT_CONTROL_MODEL / REFLECT_ASK_MODEL, or
    None. Read through the one reflect.env reader, so a line edited in
    agent/runtime/reflect.env applies without a restart: a stale copy of
    the file in the process environment does not outrank the file now."""
    key = ENV_MODEL_KEYS.get(role)
    if not key:
        return None
    from agent.lib import reflect_env
    value = reflect_env.get(key, global_path=reflect_env.global_file(root))
    value = (value or "").strip()
    return value or None


def _sole_provider(providers: dict) -> str | None:
    names = list(providers.keys())
    return str(names[0]) if len(names) == 1 else None


def model_source(role: str, *, root: str | Path | None = None) -> dict:
    """The model in effect for *role* and where it came from, for
    `reflect model show`. Reads no key and raises nothing for a missing
    one. ``source`` is "env" (the reflect.env override), "providers.yaml"
    (a role entry) or "default" (no model named: the process's own Claude
    environment). ``model`` is None under "default"."""
    r = _root(root)
    table = _load(r)
    roles = table.get("roles") or {}
    raw = roles.get(role) if isinstance(roles, dict) else None
    entry = raw if isinstance(raw, dict) else {}
    providers = table.get("providers") or {}
    providers = providers if isinstance(providers, dict) else {}
    override = _model_override(role, r)
    if override:
        source, model = "env", override
    elif str(entry.get("model") or "").strip():
        source, model = "providers.yaml", str(entry["model"]).strip()
    else:
        source, model = "default", None
    name = str(entry.get("provider") or "").strip()
    # A look or answers override with a bare Claude model name stays on the
    # box's login (resolve_caller), so it names no provider.
    if not name and override and (role not in BOX_LOGIN_ROLES or "/" in override):
        name = _sole_provider(providers) or ""
    return {"role": role, "env_key": ENV_MODEL_KEYS.get(role), "model": model,
            "source": source, "provider": name or None}


def resolve_provider(role: str, *, root: str | Path | None = None):
    """The provider settings for *role*, or None when it has no entry and
    no REFLECT_<ROLE>_MODEL override.

    The override (REFLECT_CONTROL_MODEL / REFLECT_ASK_MODEL, read from
    reflect.env) replaces the role's model. The provider is the role
    entry's; with an override and no entry it is the table's sole provider.
    The key always comes from the secrets store and the spend cap always
    applies.

    Raises ProviderError when the role names a provider, model or key that
    is missing. It never falls back to another provider: a role that is
    configured but broken stops with a message instead of quietly running
    somewhere else.
    """
    r = _root(root)
    table = _load(r)
    roles = table.get("roles") or {}
    raw = roles.get(role) if isinstance(roles, dict) else None
    override = _model_override(role, r)
    if not raw and override is None:
        return None
    if raw is not None and not isinstance(raw, dict):
        raise ProviderError(f"role {role!r} must be a mapping")
    entry = raw if isinstance(raw, dict) else {}
    if entry and _limits_only(entry):
        _turn_cap(entry["max_turns"], role)
        if override is None:
            return None
        entry = {"max_turns": entry["max_turns"]}
        raw = None

    providers = table.get("providers") or {}
    providers = providers if isinstance(providers, dict) else {}
    name = str(entry.get("provider") or "").strip()
    if not name and override is not None:
        name = _sole_provider(providers) or ""
        if not name:
            raise ProviderError(
                f"{ENV_MODEL_KEYS[role]} is set but role {role!r} has no entry "
                f"in {PROVIDERS_FILE} and the table does not name exactly one "
                f"provider; add a roles.{role} entry naming one provider")
    spec = providers.get(name) if name else None
    if not name or not isinstance(spec, dict):
        raise ProviderError(
            f"role {role!r} names provider {name!r}, which is not under "
            f"providers in {PROVIDERS_FILE}")
    model = override or str(entry.get("model") or "").strip()
    if not model:
        raise ProviderError(f"role {role!r} has no model")
    base_url = str(spec.get("base_url") or "").strip()
    if not base_url:
        raise ProviderError(f"provider {name!r} has no base_url")
    key_file = str(spec.get("api_key_file") or "").strip()
    if not key_file:
        raise ProviderError(f"provider {name!r} has no api_key_file")
    raw_max = entry.get("max_output_tokens")
    if raw_max is None and override is not None and not raw:
        raw_max = DEFAULT_MAX_OUTPUT_TOKENS
    max_out = _positive_int(raw_max, "max_output_tokens", role)
    max_turns = entry.get("max_turns")
    if max_turns is not None:
        max_turns = _turn_cap(max_turns, role)
    try:
        estimate = float(entry.get("estimate_usd", DEFAULT_ESTIMATE_USD))
    except (TypeError, ValueError):
        estimate = 0.0
    if not estimate > 0:
        raise ProviderError(f"role {role!r}: estimate_usd must be above zero")

    try:
        key = _read_key(r, key_file, name)
    except ProviderError as exc:
        raise ProviderError(f"role {role!r} model {model!r}: {exc}") from None
    env = {
        "ANTHROPIC_BASE_URL": base_url,
        "ANTHROPIC_AUTH_TOKEN": key,
        "ANTHROPIC_API_KEY": "",
        "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(max_out),
        # Background calls would otherwise go to a Claude model name the
        # provider does not know.
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": model,
        "ANTHROPIC_SMALL_FAST_MODEL": model,
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
    }
    return ProviderConfig(
        role=role, provider=name, base_url=base_url, api_key=key,
        model=model, max_output_tokens=max_out, max_turns=max_turns,
        spend_provider=str(spec.get("spend_provider") or name).lower(),
        estimate_usd=estimate, env=env,
    )


def role_model(role: str, default: str, *, root: str | Path | None = None) -> str:
    """The model a background caller uses: the role's model in effect
    (the reflect.env override, else the providers.yaml entry), or
    *default* when the role has no entry and no override — today's
    behavior. Reads no key; a malformed table raises ProviderError."""
    return model_source(role, root=root)["model"] or default


def resolve_model_provider(model: str, *, root: str | Path | None = None):
    """The provider entry a provider-qualified model slug (``qwen/...``)
    routes through: the table's sole provider, or the one named
    ``openrouter``. Returns a ProviderConfig with base_url, api_key and
    spend_provider; the key comes from the secrets store and is masked
    in repr. Raises ProviderError when no entry fits or the key is
    missing — it never falls back to Claude silently."""
    r = _root(root)
    table = _load(r)
    providers = table.get("providers") or {}
    providers = providers if isinstance(providers, dict) else {}
    name = _sole_provider(providers)
    if name is None and "openrouter" in providers:
        name = "openrouter"
    if not name or not isinstance(providers.get(name), dict):
        raise ProviderError(
            f"model {model!r} is provider-qualified but {PROVIDERS_FILE} "
            f"names no provider to route it through")
    return _provider_config(providers, r, name, model)


def _provider_config(providers: dict, r: Path, name: str, model: str):
    """A ProviderConfig for one call of *model* through entry *name*."""
    spec = providers.get(name)
    if not isinstance(spec, dict):
        raise ProviderError(
            f"model {model!r} names provider {name!r}, which is not under "
            f"providers in {PROVIDERS_FILE}")
    base_url = str(spec.get("base_url") or "").strip()
    if not base_url:
        raise ProviderError(f"provider {name!r} has no base_url")
    key_file = str(spec.get("api_key_file") or "").strip()
    if not key_file:
        raise ProviderError(f"provider {name!r} has no api_key_file")
    key = _read_key(r, key_file, name)
    return ProviderConfig(
        provider=name, base_url=base_url, api_key=key, model=model,
        spend_provider=str(spec.get("spend_provider") or name).lower(),
    )


def resolve_caller(role: str, default_model: str, *,
                   root: str | Path | None = None) -> tuple:
    """``(model, provider config or None)`` for a one-call caller (the
    ``look`` role's vision calls).

    With no entry and no override: ``(default_model, None)``, the box's
    Claude login. An entry that names a provider, or a provider-qualified
    model (``qwen/...``), returns that provider's ProviderConfig; any
    other model name runs on the box's login. Raises ProviderError when
    the named provider, model or key is missing."""
    r = _root(root)
    model = model_source(role, root=r)["model"]
    table = _load(r)
    roles = table.get("roles") or {}
    raw = roles.get(role) if isinstance(roles, dict) else None
    named = str(raw.get("provider") or "").strip() if isinstance(raw, dict) else ""
    if not model:
        if named:
            raise ProviderError(f"role {role!r} has no model")
        return default_model, None
    if named:
        providers = table.get("providers") or {}
        providers = providers if isinstance(providers, dict) else {}
        return model, _provider_config(providers, r, named, model)
    if "/" in model:
        return model, resolve_model_provider(model, root=r)
    return model, None


def authorize_spend(cfg, what: str):
    """Pass one turn or ask through the spend guard. Returns the Grant, or
    None when *cfg* is None (no provider, nothing to guard). Raises
    spend_guard.SpendRefused when the call must not be made."""
    if cfg is None:
        return None
    from agent.lib import spend_guard
    identity = None
    if not os.environ.get("REFLECT_WAKE_ID", "").strip():
        # The per-wake cap applies to wakes only, not to reflect chat or
        # voice asks (originator, 2026-12-27 23:09Z: "the spend cap is only
        # supposed to apply to wakes, not the control session"). Outside a
        # wake the guard would count a whole UTC day as one wake, so every
        # turn and ask shared one 5 usd cap. Each call now counts under its
        # own key: still logged, and still refused when it exceeds the
        # balance; asks keep their max_turns backstop.
        import uuid
        key = (os.environ.get("REFLECT_ASK_ID", "").strip()
               or uuid.uuid4().hex[:12])
        identity = {"track": cfg["role"], "instance": 0,
                    "wake": f"{cfg['role']}-{key}"}
    return spend_guard.authorize(
        cfg["spend_provider"], cfg["estimate_usd"], identity=identity,
        what=f"{cfg['role']} {what} via {cfg['provider']} {cfg['model']}")
