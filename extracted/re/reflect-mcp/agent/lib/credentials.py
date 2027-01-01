# @scry.bind impl.credentials~b8ad17e2 spec.pre-wake-llm-gate~48e30afb#FR10
"""Shared credential bootstrap for reflect subprocesses.

Both the wake supervisor (`agent/runtime/wake.py`) and the pre-wake LLM gate
(`agent/lib/gate.py`) need to authenticate against the same Anthropic
endpoint with the same credential scheme. Historically wake.py loaded
`agent/runtime/reflect.env` and configured env vars at module-import time,
but the gate runs in a separate process forked by the dispatcher BEFORE
the wake supervisor exists, so the gate never inherited wake.py's setup
and every gate call fail-opened with a no-credentials SDK error.

This module is the shared bootstrap: idempotent, setdefault-semantic, and
callable from any subprocess entry point that needs reflect's credentials.

Usage:
    from agent.lib.credentials import bootstrap_reflect_credentials
    bootstrap_reflect_credentials()  # safe to call multiple times

    import anthropic
    client = anthropic.Anthropic()  # now authenticated
"""
# @scry.entry
# id: code.credentials-module~b8ad17e2
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:credentials"
#   - "credentials"
#   - "topic:auth"
#   - "auth"
#   - "topic:reflect-env"
#   - "reflect-env"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:gate"
#   - "gate"
#   - "topic:model-agnostic"
#   - "model-agnostic"
#   - "per-track-credentials"
# summary: >
#   Shared credential bootstrap for reflect subprocesses. Loads
#   agent/runtime/reflect.env and applies the REFLECT_CREDENTIAL_SCHEME
#   selector (proxy / api / aws_bedrock / cli). Also provides
#   configure_per_track_credentials() for per-track base_url + api_key_env
#   + api_key_file overrides (model-agnostic wake support). api_key_file
#   reads directly from agent/secrets/<name>; integrates with the dashboard
#   drop-secret form. Called from wake.py at module load and from gate.py
#   before instantiating anthropic.Anthropic(). Idempotent and
#   setdefault-semantic so prior env wins.
#   Also: credentials.py, credential-bootstrap, reflect.env loader,
#   ANTHROPIC_BASE_URL, ANTHROPIC_API_KEY, AWS_PROFILE, AWS_REGION,
#   REFLECT_USE_API, REFLECT_CREDENTIAL_SCHEME, aws_bedrock, proxy, cli,
#   load_reflect_env, configure_credentials, bootstrap,
#   configure_per_track_credentials, base_url, api_key_env, api_key_file,
#   OpenRouter, per-track base_url override, model-agnostic credentials,
#   agent/secrets drop-secret form integration.
# rationale: >
#   The pre-wake LLM gate fork happens before wake.py loads, so gate.py
#   had no path to inherit reflect.env or the credential scheme. This
#   module is the shared bootstrap both call sites import. Centralizing
#   also prevents future drift between wake.py and any new subprocess
#   that needs auth. configure_per_track_credentials() extends this for
#   per-track provider overrides (model-agnostic pilot, 2026-12-15).
# applies: >
#   instantiating anthropic.Anthropic() in any reflect subprocess,
#   debugging "Could not resolve authentication method" errors in gate
#   logs, adding a new credential scheme, moving credential code,
#   ensuring reflect.env is loaded, configuring per-track provider override,
#   pointing a track at OpenRouter or LiteLLM, dropping an API key via
#   the dashboard drop-secret form for a track's api_key_file config
# seeded_questions:
#   - "Why does gate.py fail-open with api-error?"
#   - "Where is reflect.env loaded?"
#   - "How does the proxy credential scheme work?"
#   - "REFLECT_CREDENTIAL_SCHEME aws_bedrock"
#   - "bootstrap_reflect_credentials"
#   - "shared credential bootstrap"
#   - "How do I configure a per-track base_url for OpenRouter?"
#   - "configure_per_track_credentials base_url api_key_env"
#   - "per-track credential override model-agnostic"
#   - "How do I use the drop-secret form to supply a per-track API key?"
#   - "api_key_file vs api_key_env per-track credential"
#   - "drop openrouter.api_key for track config"
# @scry.entry.end

from __future__ import annotations

import os
import sys
from pathlib import Path

from agent.lib import reflect_env
from agent.lib.root import resolve_project_root

# Variables cleared under the ``cli`` scheme so the bundled CLI can use its
# own login rather than being redirected to a proxy or API key.
_CLI_SCHEME_CLEARED_VARS = (
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
)


def load_reflect_env() -> None:
    """Load agent/runtime/reflect.env if it exists.

    Provides a project-level credential config file so all reflect
    subprocesses — wake supervisor, pre-wake LLM gate, future
    helpers — read from the same source of truth. A variable already
    set in the process environment is never overwritten. The parser and
    the precedence order are in agent/lib/reflect_env.py.

    Never raises — credential resolution is best-effort here and any
    downstream API error will surface in the caller's own error path.
    """
    try:
        root = resolve_project_root()
    except Exception:
        return
    reflect_env.load(reflect_env.global_file(root))


def configure_credentials() -> None:
    """Apply the REFLECT_CREDENTIAL_SCHEME selector.

    Four schemes:

      proxy (default)  Route through localhost:9000 OAuth proxy. Bills
                       against the Claude Max subscription. No API key
                       needed. Sets ANTHROPIC_BASE_URL and a dummy
                       ANTHROPIC_API_KEY.

      api              Use ANTHROPIC_API_KEY from environment directly.
                       Activated by REFLECT_USE_API=1 (legacy switch)
                       or REFLECT_CREDENTIAL_SCHEME=api.

      aws_bedrock      Authenticate via AWS Bedrock (SigV4). Reads
                       REFLECT_AWS_PROFILE and REFLECT_AWS_REGION and
                       propagates them as AWS_* env vars. Does not set
                       ANTHROPIC_BASE_URL or ANTHROPIC_API_KEY — the
                       SDK uses AWS credentials instead.

      cli              Let the bundled Claude Code CLI authenticate with
                       its own login (Keychain on macOS, file on Linux).
                       Pops the five variables in _CLI_SCHEME_CLEARED_VARS
                       so an exported shell variable cannot redirect the
                       CLI to a proxy or API key. No ANTHROPIC_* vars are
                       set. Use when REFLECT_CREDENTIAL_SCHEME=cli.

    All env writes for proxy and aws_bedrock use setdefault so prior
    process env wins (matches wake.py's prior behavior exactly).
    The cli scheme *pops* rather than setdefault-ing — an inherited
    variable must be cleared, not left in place.
    """
    scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    if scheme == "cli":
        # Let the Claude Code CLI authenticate with its own login.
        # Pop rather than setdefault: an inherited variable must not
        # redirect the CLI or replace its login.
        for var in _CLI_SCHEME_CLEARED_VARS:
            os.environ.pop(var, None)
        return
    if scheme == "aws_bedrock":
        aws_profile = os.environ.get("REFLECT_AWS_PROFILE", "")
        aws_region = os.environ.get("REFLECT_AWS_REGION", "us-east-1")
        if aws_profile:
            os.environ.setdefault("AWS_PROFILE", aws_profile)
        if aws_region:
            os.environ.setdefault("AWS_REGION", aws_region)
            os.environ.setdefault("AWS_DEFAULT_REGION", aws_region)
        # ANTHROPIC_BASE_URL / ANTHROPIC_API_KEY intentionally unset —
        # Bedrock uses AWS credentials, not an Anthropic API key.
    elif scheme == "api" or os.environ.get("REFLECT_USE_API"):
        # api path — ANTHROPIC_API_KEY already in env, nothing to do.
        return
    else:
        # Proxy path (default).
        os.environ.setdefault("ANTHROPIC_BASE_URL", "http://localhost:9000")
        os.environ.setdefault("ANTHROPIC_API_KEY", "dummy")


def _read_secret_file(name: str) -> str:
    """Read the value from agent/secrets/<name>. Returns '' on any error."""
    try:
        secret_path = resolve_project_root() / "agent" / "secrets" / name
        return secret_path.read_text().strip()
    except Exception:
        return ""


def configure_per_track_credentials(
    track_dir: Path,
    track_config: "dict | None" = None,
) -> str:
    """Apply per-track base_url / api_key_env / api_key_file overrides.

    Reads ``base_url:``, ``api_key_env:``, ``api_key_file:``, and
    ``max_output_tokens:`` from the track's ``config.yaml`` (or the
    already-parsed ``track_config`` dict) and applies them to the process
    environment:

    - ``base_url:`` → ``ANTHROPIC_BASE_URL`` (hard-set, overrides the
      global scheme so the SDK routes calls to the right endpoint).
      **Important for OpenRouter:** set this to
      ``https://openrouter.ai/api`` (no trailing ``/v1``). The bundled
      CLI appends ``/v1/messages`` automatically; a trailing ``/v1``
      doubles the path and produces 404s, surfaced as
      ``[claude-code:unrecognized_model]``.
    - ``api_key_env:`` → names the env var whose **value** is the API
      key; that value is copied into ``ANTHROPIC_API_KEY``.
      Requires the named env var to be set (e.g. via ``reflect.env``).
    - ``api_key_file:`` → filename inside ``agent/secrets/`` whose
      **contents** are the API key; copied into ``ANTHROPIC_API_KEY``.
      Integrates with the dashboard drop-secret form, which writes
      files into ``agent/secrets/`` using lowercase names
      (e.g. ``openrouter.api_key``).  Takes precedence over
      ``api_key_env:`` when both are set.
    - ``max_output_tokens:`` → sets ``CLAUDE_CODE_MAX_OUTPUT_TOKENS``
      env var, capping the token budget the bundled CLI requests per
      turn. Useful for providers with per-request credit limits (e.g.
      OpenRouter GPT-4o defaults to max_tokens=32000 which exceeds the
      account balance and produces a 402 billing error; set
      ``max_output_tokens: 4000`` to stay within typical credit
      balances). Only applied when ``base_url:`` is also present.

    Must be called **after** ``load_reflect_env()`` so key values
    written in ``reflect.env`` are already in the environment and
    visible via ``api_key_env`` lookup.

    Tracks without ``base_url:`` are unaffected — this function
    returns early without touching the environment.

    Args:
        track_dir:    Path to the track directory (used to find
                      ``config.yaml`` when ``track_config`` is None).
        track_config: Pre-parsed config dict. Pass if you have already
                      loaded ``config.yaml`` to avoid a redundant read.

    Returns:
        A one-line human-readable string describing what was applied,
        for use in startup log lines. Empty string if no override was
        applied.

    Never raises — credential resolution is best-effort; downstream
    API errors surface in the caller's own error path.
    """
    if track_config is None:
        try:
            import yaml
            cfg_path = track_dir / "config.yaml"
            if not cfg_path.exists():
                return ""
            track_config = yaml.safe_load(cfg_path.read_text()) or {}
        except Exception:
            return ""

    base_url = track_config.get("base_url")
    if not base_url:
        return ""  # No per-track override; global scheme already applied.

    base_url = str(base_url).strip()
    # Hard-set, not setdefault: the per-track override must win over any
    # inherited global ANTHROPIC_BASE_URL that bootstrap_reflect_credentials
    # may have already written.
    os.environ["ANTHROPIC_BASE_URL"] = base_url

    # Optional per-track output-token cap. Sets CLAUDE_CODE_MAX_OUTPUT_TOKENS
    # so the bundled CLI requests at most this many tokens per turn. Useful
    # for providers with per-request credit limits (e.g. OpenRouter GPT-4o
    # defaults to 32000 which may exceed account balance → 402 billing error).
    _max_output_tokens_note = ""
    max_output_tokens = track_config.get("max_output_tokens")
    if max_output_tokens is not None:
        try:
            max_output_tokens_int = int(max_output_tokens)
            os.environ["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(
                max_output_tokens_int
            )
            _max_output_tokens_note = (
                f" max_output_tokens={max_output_tokens_int}"
            )
        except (ValueError, TypeError):
            print(
                f"⚠️  per-track max_output_tokens={max_output_tokens!r} "
                f"is not a valid integer — ignored",
                file=sys.stderr,
            )

    # The CLI makes some calls on its small model. Left alone that is a
    # Claude model, billed by the other provider.
    model = str(track_config.get("model") or "").strip()
    if model and "claude" not in model.lower():
        os.environ["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = model
        os.environ["ANTHROPIC_SMALL_FAST_MODEL"] = model

    # api_key_file takes precedence over api_key_env when both are set.
    api_key_file_name = track_config.get("api_key_file")
    if api_key_file_name:
        api_key_file_name = str(api_key_file_name).strip()
        key_value = _read_secret_file(api_key_file_name)
        if key_value:
            os.environ["ANTHROPIC_API_KEY"] = key_value
        else:
            print(
                f"⚠️  per-track api_key_file={api_key_file_name!r} is set "
                f"but agent/secrets/{api_key_file_name} is missing or empty"
                f" — authentication will likely fail",
                file=sys.stderr,
            )
        return (
            f"per-track base_url={base_url!r} "
            f"api_key_file={api_key_file_name!r}"
            f"{_max_output_tokens_note}"
        )

    api_key_env_name = track_config.get("api_key_env")
    if api_key_env_name:
        api_key_env_name = str(api_key_env_name).strip()
        key_value = os.environ.get(api_key_env_name, "")
        if key_value:
            os.environ["ANTHROPIC_API_KEY"] = key_value
        else:
            print(
                f"⚠️  per-track api_key_env={api_key_env_name!r} is set "
                f"but the env var is empty or absent — authentication "
                f"will likely fail",
                file=sys.stderr,
            )
        return (
            f"per-track base_url={base_url!r} "
            f"api_key_env={api_key_env_name!r}"
            f"{_max_output_tokens_note}"
        )

    return (
        f"per-track base_url={base_url!r} (no api_key_env or api_key_file)"
        f"{_max_output_tokens_note}"
    )


def bootstrap_reflect_credentials() -> None:
    """One-shot bootstrap: load reflect.env then configure scheme.

    Idempotent. Safe to call multiple times. Safe to call from any
    subprocess before instantiating an Anthropic client.

    Note: this does NOT apply per-track base_url / api_key_env
    overrides — those require TRACK_DIR, which is not available at
    module-import time. Call configure_per_track_credentials(TRACK_DIR)
    separately after TRACK_DIR is established (early in main()).
    """
    load_reflect_env()
    configure_credentials()
