"""CLI configuration management — stores API key and settings in ~/.cekura/config.toml."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from cekura.cli._output import print_error


def get_config_dir() -> Path:
    return Path.home() / ".cekura"


def get_config_path() -> Path:
    return get_config_dir() / "config.toml"


def _read_config() -> Dict[str, str]:
    path = get_config_path()
    if not path.exists():
        return {}
    config: Dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            config[key.strip()] = value.strip().strip('"').strip("'")
    return config


def _write_config(config: Dict[str, str]) -> None:
    path = get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'{k} = "{v}"' for k, v in sorted(config.items())]
    path.write_text("\n".join(lines) + "\n")
    os.chmod(path, 0o600)


def get_api_key() -> Optional[str]:
    env_key = os.environ.get("CEKURA_API_KEY")
    if env_key:
        return env_key
    config = _read_config()
    return config.get("api_key")


def get_base_url() -> str:
    env_url = os.environ.get("CEKURA_API_URL")
    if env_url:
        return env_url
    config = _read_config()
    return config.get("api_url", "https://api.cekura.ai")


def get_dashboard_url() -> str:
    env_url = os.environ.get("CEKURA_DASHBOARD_URL")
    if env_url:
        return env_url
    config = _read_config()
    return config.get("dashboard_url", "https://dashboard.cekura.ai")


def get_default_project_id() -> Optional[int]:
    """Return the default project_id from env or config (set automatically on `auth login`)."""
    env_val = os.environ.get("CEKURA_PROJECT_ID")
    if env_val:
        try:
            return int(env_val)
        except ValueError:
            return None
    config = _read_config()
    val = config.get("default_project_id")
    return int(val) if val and val.isdigit() else None


def get_default_organization_id() -> Optional[int]:
    """Return the default organization_id from env or config (set automatically on `auth login`)."""
    env_val = os.environ.get("CEKURA_ORGANIZATION_ID")
    if env_val:
        try:
            return int(env_val)
        except ValueError:
            return None
    config = _read_config()
    val = config.get("default_organization_id")
    return int(val) if val and val.isdigit() else None


def apply_scope_defaults(params: Dict[str, Any]) -> Dict[str, Any]:
    """Inject default project_id (or organization_id fallback) into a params dict if neither is set.

    Used by list endpoints that require one of these as a query parameter.
    """
    if "project_id" in params or "organization_id" in params:
        return params
    proj = get_default_project_id()
    if proj:
        params["project_id"] = proj
        return params
    org = get_default_organization_id()
    if org:
        params["organization_id"] = org
    return params


def require_project_id(project_id: Optional[int]) -> int:
    """Resolve the project scope, falling back to the configured default.

    Stricter sibling of `apply_scope_defaults`, for endpoints that are
    tenant-scoped by `project` and return nothing (or reject the request)
    without it — fail with the fix rather than send a request that silently
    comes back empty.
    """
    if project_id is not None:
        return project_id
    default = get_default_project_id()
    if default:
        return default

    print_error(
        "A project is required. Pass --project-id or set one with "
        "'cekura config set default_project_id <id>'."
    )
    raise SystemExit(2)


def set_config(key: str, value: str) -> None:
    config = _read_config()
    config[key] = value
    _write_config(config)


def get_config(key: Optional[str] = None) -> Any:
    config = _read_config()
    if key:
        return config.get(key)
    return config


def remove_config(key: str) -> None:
    config = _read_config()
    config.pop(key, None)
    _write_config(config)


# ── OAuth token helpers ──────────────────────────────────────────────────────

def save_oauth_tokens(access_token: str, refresh_token: str, expires_in: int) -> None:
    expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expires_in)).isoformat()
    config = _read_config()
    config["access_token"] = access_token
    config["refresh_token"] = refresh_token
    config["token_expires_at"] = expires_at
    _write_config(config)


def clear_oauth_tokens() -> None:
    config = _read_config()
    for key in ("access_token", "refresh_token", "token_expires_at"):
        config.pop(key, None)
    _write_config(config)


def get_bearer_token(api_url: Optional[str] = None) -> Optional[str]:
    """
    Return a valid access token for the CLI, refreshing automatically if needed.
    Returns None if no OAuth session exists (caller should fall back to API key).
    """
    config = _read_config()
    access_token = config.get("access_token")
    refresh_token = config.get("refresh_token")

    if not access_token and not refresh_token:
        return None

    # Check if access token is still valid (with 60s buffer)
    expires_at_str = config.get("token_expires_at", "")
    if access_token and expires_at_str:
        try:
            expires_at = datetime.fromisoformat(expires_at_str)
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) < expires_at - timedelta(seconds=60):
                return access_token
        except (ValueError, TypeError):
            pass

    # Token expired — try refresh
    if refresh_token:
        try:
            from cekura.cli._oauth import refresh_oauth_token
            resolved_url = api_url or get_base_url()
            token_data = refresh_oauth_token(resolved_url, refresh_token)
            save_oauth_tokens(
                token_data["access_token"],
                token_data["refresh_token"],
                token_data.get("expires_in", 3600),
            )
            return token_data["access_token"]
        except Exception:
            clear_oauth_tokens()

    return None
