# @scry.entry
# id: code.cli-model~7c1e9a42
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:cli", "cli", "topic:providers", "providers",
#        "topic:reflect-env", "reflect-env", "topic:model", "model",
#        "reflect-model"]
# summary: >
#   `reflect model show|set|unset`: the box-wide model for reflect chat
#   (the control role), voice asks (the ask role), the background
#   callers (planner, progress, summary, query; directive 306ab606
#   addenda b08ce37e and a7f9095b), vision (look), the drop-0269 photo
#   splitter (photo_split), the typed-reply reader (answers) and the 3D
#   model maker (model3d), the voice ask router (router) and the capture
#   pass (capture); every role in provider.ROLES needs a _LABEL
#   entry here. A bare Claude model on look, answers, model3d, router or
#   capture reads as ready on the box's login. show prints each role's model in effect and its source (env, providers.yaml or the
#   default Claude environment) and whether the role is ready (provider,
#   key, spend cap). set control|ask <model> writes REFLECT_CONTROL_MODEL
#   or REFLECT_ASK_MODEL into agent/runtime/reflect.env, preserving every
#   other line; unset removes it. The key still comes from the secrets
#   store and the spend cap still applies; this never sets ANTHROPIC_*
#   variables. A change applies from the next voice ask without a
#   restart, and for reflect chat when its session next starts or
#   restarts. Also: reflect model, REFLECT_CONTROL_MODEL,
#   REFLECT_ASK_MODEL, REFLECT_LOOK_MODEL, reflect model set look,
#   reflect.env writer, model source, box model, _LABEL, model3d,
#   KeyError on a new role.
# rationale: >
#   The model reflect runs on is box-wide and spends money, so it belongs
#   in the box's configuration (reflect.env), not a per-person Settings
#   page (originator question 1154, answer ct).
# applies: >
#   changing reflect chat's or voice asks' model, reading which model a
#   role uses and where it came from, writing a reflect.env model line,
#   adding a role to provider.ROLES
# seeded_questions:
#   - "How do I set reflect chat's model?"
#   - "reflect model show source env providers.yaml"
#   - "Where does reflect model set write?"
#   - "REFLECT_CONTROL_MODEL REFLECT_ASK_MODEL CLI"
# implements:
#   - "code.provider-seam~23d74c7e"
# @scry.entry.end
"""`reflect model show`, `reflect model set` and `reflect model unset`."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

import typer

from agent.lib import provider

model_app = typer.Typer(
    no_args_is_help=True,
    help=(
        "The box-wide model for reflect chat (control) and voice asks "
        "(ask). show prints each role's model and its source; set writes "
        "REFLECT_CONTROL_MODEL / REFLECT_ASK_MODEL into "
        "agent/runtime/reflect.env; unset removes it. The key stays in the "
        "secrets store and the spend cap still applies."
    ),
    context_settings={"help_option_names": ["-h", "--help"]},
)

_LABEL = {"control": "reflect chat", "ask": "voice asks",
          "planner": "the dispatcher's planning pass",
          "progress": "the wake progress summarizer",
          "summary": "the running-context and call summary writers",
          "query": "the Overseer's scry query tool",
          "look": "vision: look_at_page and attached images",
          "photo_split": "the drop-0269 photo splitter's vision call",
          "answers": "the reader of typed inbox replies",
          "model3d": "the text-to-3D model maker's code writer",
          "router": "the voice ask router: same ask, addendum or new",
          "capture": "the capture pass: facts and loose ends from calls"}
_SOURCE = {
    "env": "env ({key} in agent/runtime/reflect.env)",
    "providers.yaml": "providers.yaml (roles.{role})",
    "default": "default (the process's own Claude environment)",
}
# The originator runs this; dashboard restarts are paused, so the command
# is printed, never run by `set`.
RESTART_CMD = 'bin/reflect-dash-restart --reason "model change"'


def _root(root: Optional[str]) -> Path:
    if root:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _check_role(role: str) -> None:
    if role not in provider.ROLES:
        typer.echo(f"role must be one of: {', '.join(provider.ROLES)}", err=True)
        raise typer.Exit(2)


def _write_env_line(path: Path, key: str, value: Optional[str]) -> None:
    """Set (value a string) or remove (value None) one KEY=value line,
    keeping every other line and comment. Atomic; keeps the file's mode
    (0600 for a new file)."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True) if path.is_file() else []
    mode = path.stat().st_mode & 0o777 if path.is_file() else 0o600
    out: list[str] = []
    found = False
    for ln in lines:
        stripped = ln.strip()
        name = ""
        if stripped and not stripped.startswith("#") and "=" in stripped:
            name = stripped.split("=", 1)[0].strip()
            if name.startswith("export "):
                name = name[len("export "):].strip()
        if name == key:
            found = True
            if value is None:
                continue
            out.append(f"{key}={value}\n")
        else:
            out.append(ln)
    if value is not None and not found:
        if out and not out[-1].endswith("\n"):
            out.append("\n")
        out.append(f"{key}={value}\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(out), encoding="utf-8")
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def _turns(role: str, r: Path) -> str:
    try:
        limit = provider.turn_limit(role, root=r)
    except provider.ProviderError as exc:
        return f"invalid: {exc}"
    return "unlimited" if limit is None else str(limit)


def _look_readiness(r: Path) -> str:
    try:
        _model, cfg = provider.resolve_caller("look", "", root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    via = ("the box's Claude login" if cfg is None
           else f"provider {cfg['provider']}, key from the secrets store")
    return f"ready ({via}, anthropic-overseer-look spend cap applies)"


def _answers_readiness(r: Path) -> str:
    try:
        model, cfg = provider.resolve_caller("answers", "", root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    if not model:
        return "NOT READY: the role names no model (roles.answers)"
    via = ("the box's Claude login" if cfg is None
           else f"provider {cfg['provider']}, key from the secrets store")
    return f"ready ({via}, calls logged as anthropic-inbox-answers, no cap)"


def _model3d_readiness(r: Path) -> str:
    try:
        _model, cfg = provider.resolve_caller("model3d", "", root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    if cfg is None:
        return "ready (the box's Claude login, no provider spend)"
    return (f"ready (provider {cfg['provider']}, key from the secrets store, "
            f"{cfg['spend_provider']} spend cap applies)")


def _router_readiness(r: Path) -> str:
    try:
        _model, cfg = provider.resolve_caller("router", "", root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    if cfg is None:
        return "ready (the box's Claude login, no provider spend)"
    return (f"ready (provider {cfg['provider']}, key from the secrets store, "
            f"{cfg['spend_provider']} spend cap applies)")


def _capture_readiness(r: Path) -> str:
    try:
        model, cfg = provider.resolve_caller("capture", "", root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    if not model:
        return "NOT READY: providers.yaml names no model for the role capture"
    if cfg is None:
        return "ready (the box's Claude login, no provider spend)"
    return (f"ready (provider {cfg['provider']}, key from the secrets store, "
            f"{cfg['spend_provider']} spend cap applies)")


def _readiness(role: str, r: Path) -> str:
    if role == "look":
        return _look_readiness(r)
    if role == "answers":
        return _answers_readiness(r)
    if role == "model3d":
        return _model3d_readiness(r)
    if role == "router":
        return _router_readiness(r)
    if role == "capture":
        return _capture_readiness(r)
    try:
        cfg = provider.resolve_provider(role, root=r)
    except provider.ProviderError as exc:
        return f"NOT READY: {exc}"
    if cfg is None:
        return "ready (default Claude, no provider spend)"
    return (f"ready (provider {cfg['provider']}, key from the secrets store, "
            f"{cfg['spend_provider']} spend cap applies)")


@model_app.command("show")
def model_show(
    root: Optional[str] = typer.Option(None, "--root", help="Project root (default: resolved)."),
) -> None:
    """Print each role's model in effect, its source, and whether it is ready."""
    r = _root(root)
    for role in provider.ROLES:
        info = provider.model_source(role, root=r)
        model = info["model"] or "Claude (no model named)"
        if role == "look" and not info["model"]:
            from agent.dashboard.voice_text import CLAUDE_MODEL
            model = f"{CLAUDE_MODEL} (built-in default)"
        source = _SOURCE[info["source"]].format(key=info["env_key"], role=role)
        typer.echo(f"{role} ({_LABEL[role]}):")
        typer.echo(f"  model:    {model}")
        typer.echo(f"  source:   {source}")
        if info["provider"]:
            typer.echo(f"  provider: {info['provider']}")
        if role in ("control", "ask"):
            typer.echo(f"  turns:    {_turns(role, r)}")
        typer.echo(f"  status:   {_readiness(role, r)}")
    typer.echo("")
    typer.echo("A set model applies from the next voice ask without a restart;")
    typer.echo("reflect chat uses it when its session next starts or restarts.")


@model_app.command("set")
def model_set(
    role: str = typer.Argument(..., help="control, ask, planner, progress, summary, query, look, photo_split, answers or model3d."),
    model: str = typer.Argument(..., help="The model slug the provider expects, e.g. qwen/qwen4-max."),
    root: Optional[str] = typer.Option(None, "--root", help="Project root (default: resolved)."),
) -> None:
    """Write REFLECT_CONTROL_MODEL / REFLECT_ASK_MODEL into reflect.env."""
    _check_role(role)
    model = model.strip()
    if not model:
        typer.echo("model must not be empty", err=True)
        raise typer.Exit(2)
    r = _root(root)
    from agent.lib import reflect_env
    path = reflect_env.global_file(r)
    key = provider.ENV_MODEL_KEYS[role]
    _write_env_line(path, key, model)
    typer.echo(f"Set {key}={model} in {path}")
    typer.echo(f"  status: {_readiness(role, r)}")
    typer.echo("")
    if role == "ask":
        typer.echo("Voice asks use this model from the next ask; no restart needed.")
    elif role == "control":
        typer.echo("Reflect chat uses this model when its session next starts or")
        typer.echo("restarts. To restart the dashboard now (the originator runs this;")
        typer.echo(f"restarts are paused): {RESTART_CMD}")
    else:
        typer.echo("This background caller reads its role on every call;")
        typer.echo("the change applies from the next call, no restart needed.")


@model_app.command("unset")
def model_unset(
    role: str = typer.Argument(..., help="control, ask, planner, progress, summary, query, look, photo_split, answers or model3d."),
    root: Optional[str] = typer.Option(None, "--root", help="Project root (default: resolved)."),
) -> None:
    """Remove the role's model override; providers.yaml or Claude decides again."""
    _check_role(role)
    r = _root(root)
    from agent.lib import reflect_env
    path = reflect_env.global_file(r)
    key = provider.ENV_MODEL_KEYS[role]
    _write_env_line(path, key, None)
    info = provider.model_source(role, root=r)
    typer.echo(f"Removed {key} from {path}")
    typer.echo(f"  now: {info['model'] or 'Claude (default)'} (source: {info['source']})")