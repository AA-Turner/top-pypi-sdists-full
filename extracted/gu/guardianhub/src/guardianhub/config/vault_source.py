"""
Vault as a configuration source.

Precedence (highest first), applied once when settings are built:

    environment / .env (GH_<SECTION>__<KEY>)  >  Vault tenant path  >  Vault system path  >  package defaults

The manifest (manifests/Infrastructure_keys_manifest.json) says which Vault secret feeds which settings key:
    required_urls       -> settings.endpoints.<KEY>
    required_cred_keys  -> settings.credentials.<KEY>
    required_keys       -> settings.<settings_path>.<key>   (only when settings_path is set)
Secrets live at <mount>/yantramops/tenants/<tenant|system>/<vault_path>.

Authentication, first that works:
    1. Kubernetes auth: the pod's service-account token with role GH_VAULT__ROLE / VAULT_ROLE
       (auth mount GH_VAULT__AUTH_MOUNT / VAULT_K8S_AUTH_MOUNT, default "kubernetes")
    2. a static token from VAULT_TOKEN / GH_VAULT__TOKEN (local .env, CI)
No token is ever defaulted in code.

Env:
    GH_VAULT__BOOTSTRAP   true (default) | false   read Vault when settings are built
    VAULT_ADDR / GH_VAULT__URL                     Vault address
    GH_VAULT__TIMEOUT     seconds per request (default 3)
Vault being unreachable is logged and the service starts on defaults plus env; it never blocks startup.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

NAMESPACE = "yantramops/tenants"
SYSTEM_TENANT = "system"
DEFAULT_VAULT_URL = "http://vault.vault.svc.cluster.local:8200"
SA_TOKEN_PATH = "/var/run/secrets/kubernetes.io/serviceaccount/token"
MANIFEST_PATH = Path(__file__).parent / "manifests" / "Infrastructure_keys_manifest.json"

# Sections whose keys are upper-case (free-form key/value maps); every other section uses lower-case field names
UPPER_SECTIONS = {"endpoints", "credentials"}


def _env(*names: str) -> Optional[str]:
    for n in names:
        v = os.environ.get(n)
        if v not in (None, ""):
            return v
    return None


def _truthy(v: Optional[str], default: bool) -> bool:
    return default if v is None else v.strip().lower() in ("1", "true", "yes", "on")


# --------------------------------------------------------------------------------------------------- merging
def _norm(section: Optional[str], key: str) -> str:
    if section in UPPER_SECTIONS:
        return key.upper()
    return key.lower() if section is not None else key


def deep_merge(base: Dict[str, Any], over: Dict[str, Any], _section: Optional[str] = None,
               _depth: int = 0) -> Dict[str, Any]:
    """
    Merge `over` into a copy of `base`, key by key. A single GH_ENDPOINTS__X used to replace the whole endpoints
    section (a shallow merge), which is why deployments restated every URL. Keys of a section's direct children
    are case-normalised (endpoints/credentials upper, other sections lower) so "OPENCLAW_GATEWAY_URL" from a file
    and "openclaw_gateway_url" from the environment are the same key.
    """
    out: Dict[str, Any] = {}
    normalise = _depth == 1  # only a section's own keys; deeper maps (llm profiles, headers) keep their keys
    for k, v in (base or {}).items():
        out[_norm(_section, k) if normalise else k] = v
    for k, v in (over or {}).items():
        key = _norm(_section, k) if normalise else k
        if isinstance(v, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], v, _section if _depth else key, _depth + 1)
        else:
            out[key] = v
    return out


# --------------------------------------------------------------------------------------------------- manifest
def manifest_entries(path: Path = MANIFEST_PATH) -> List[Dict[str, Any]]:
    try:
        data = json.loads(path.read_text())
    except Exception as e:
        logger.warning(f"⚠️ [VAULT] manifest unreadable ({path}): {e}")
        return []
    entries = []
    for block in data:
        for _category, services in (block or {}).items():
            entries.extend(s for s in services or [] if isinstance(s, dict) and s.get("vault_path"))
    return entries


def _clean_key(key: str) -> str:
    # The manifest has "RETRY_DELAY: FLOAT": a type note in the key
    return key.split(":", 1)[0].strip()


def _coerce(key: str, value: Any) -> Any:
    """Stringified lists ('["a","b"]' or 'a,b' for *collection* keys) become lists."""
    if isinstance(value, str) and (value.startswith("[") or "collection" in key.lower()):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return parsed
        except ValueError:
            if "," in value:
                return [p.strip() for p in value.split(",")]
    return value


# Values old provisioning wrote into every tenant path; never let one shadow a real value
PLACEHOLDER_VALUES = {"default_value", "placeholder", "changeme", ""}
PROVISIONING_STAMPS = {"status", "provisioned_at"}


def real_values(secret: Dict[str, Any]) -> Dict[str, Any]:
    """The secret without placeholder values and provisioning stamps."""
    return {k: v for k, v in secret.items()
            if k not in PROVISIONING_STAMPS and v is not None and str(v).strip().lower() not in PLACEHOLDER_VALUES}


def layer_from_secret(entry: Dict[str, Any], secret: Dict[str, Any]) -> Dict[str, Any]:
    """Settings layer (nested dict) contributed by one manifest entry's Vault secret."""
    layer: Dict[str, Any] = {}
    for key in entry.get("required_urls") or []:
        k = _clean_key(key)
        if k in secret:
            layer.setdefault("endpoints", {})[k.upper()] = secret[k]
    for key in entry.get("required_cred_keys") or []:
        k = _clean_key(key)
        if k in secret:
            layer.setdefault("credentials", {})[k.upper()] = secret[k]
    section = (entry.get("settings_path") or "").strip()
    if section and "." not in section:
        for key in entry.get("required_keys") or []:
            k = _clean_key(key)
            if k in secret:
                layer.setdefault(section, {})[k.lower()] = _coerce(k, secret[k])
    return layer


# --------------------------------------------------------------------------------------------------- client
def vault_client(url: Optional[str] = None, timeout: Optional[float] = None):
    """An authenticated hvac client, or None (no hvac, no credentials, or Vault unreachable)."""
    try:
        import hvac
    except ImportError:
        logger.info("[VAULT] hvac not installed; Vault source disabled")
        return None
    url = url or _env("VAULT_ADDR", "GH_VAULT__URL") or DEFAULT_VAULT_URL
    timeout = timeout or float(_env("GH_VAULT__TIMEOUT") or 3)
    role = _env("GH_VAULT__ROLE", "VAULT_ROLE")
    client = hvac.Client(url=url, timeout=timeout)
    try:
        if role and os.path.exists(SA_TOKEN_PATH):
            mount = _env("GH_VAULT__AUTH_MOUNT", "VAULT_K8S_AUTH_MOUNT") or "kubernetes"
            with open(SA_TOKEN_PATH) as f:
                client.auth.kubernetes.login(role=role, jwt=f.read().strip(), mount_point=mount)
            logger.info(f"🔐 [VAULT] authenticated with Kubernetes auth (role={role}, mount={mount})")
            return client
        token = _env("VAULT_TOKEN", "GH_VAULT__TOKEN")
        if token:
            client.token = token
            if client.is_authenticated():
                logger.info("🔐 [VAULT] authenticated with a static token")
                return client
            logger.warning("⚠️ [VAULT] static token rejected")
            return None
        logger.info("[VAULT] no Kubernetes role (GH_VAULT__ROLE) and no token (VAULT_TOKEN); Vault source disabled")
    except Exception as e:
        logger.warning(f"⚠️ [VAULT] cannot authenticate at {url}: {type(e).__name__}: {e}")
    return None


def _read(client, mount: str, path: str, denied: Optional[List[str]] = None) -> Tuple[Optional[Dict[str, Any]], bool]:
    """(secret data, reachable). A missing path is reachable; a network error is not. A path the policy refuses is
    added to `denied`."""
    try:
        res = client.secrets.kv.v2.read_secret_version(path=path, mount_point=mount, raise_on_deleted_version=False)
        return (res or {}).get("data", {}).get("data") or {}, True
    except Exception as e:
        name = type(e).__name__
        if name in ("InvalidPath", "Forbidden"):
            if name == "Forbidden":
                logger.debug(f"[VAULT] permission denied reading {mount}/{path}")
                if denied is not None:
                    denied.append(path)
            return None, True
        logger.warning(f"⚠️ [VAULT] read failed for {mount}/{path}: {name}: {e}")
        return None, False


def read_layer(client, tenant_id: Optional[str] = None, entries: Optional[Iterable[Dict[str, Any]]] = None,
               mount: Optional[str] = None) -> Dict[str, Any]:
    """
    Settings layer from Vault for every manifest entry: the system path, with the tenant's own keys merged over it
    key by key when tenant_id is given. Placeholder values ("default_value", ...) are ignored. Stops at the first network error (Vault down: don't wait N timeouts).
    """
    mount = mount or _env("GH_VAULT__MOUNT_POINT") or "secret"
    layer: Dict[str, Any] = {}
    found = 0
    denied: List[str] = []
    for entry in entries if entries is not None else manifest_entries():
        sub = entry["vault_path"].strip("/")
        secret: Dict[str, Any] = {}
        # system first, then the tenant's own keys over it (key by key): a tenant path holds only what differs
        for who in [SYSTEM_TENANT] + ([tenant_id] if tenant_id and tenant_id != SYSTEM_TENANT else []):
            data, reachable = _read(client, mount, f"{NAMESPACE}/{who}/{sub}", denied)
            if not reachable:
                logger.warning(f"⚠️ [VAULT] Vault unreachable; using {found} secret(s) read so far")
                return layer
            secret.update(real_values(data or {}))
        if secret:
            found += 1
            layer = deep_merge(layer, layer_from_secret(entry, secret))
    if denied:
        # normal with a role of its own: a service may read only what it uses. One line, not a warning per path.
        logger.info(f"🔐 [VAULT] not given to this service: "
                    f"{sorted({p.split('/', len(NAMESPACE.split('/')) + 1)[-1] for p in denied})}")
    logger.info(f"🔐 [VAULT] {found} secret(s) loaded for {tenant_id or SYSTEM_TENANT}: "
                f"{sorted((k, len(v)) for k, v in layer.items())}")
    return layer


def bootstrap_layer() -> Dict[str, Any]:
    """System-path layer read when settings are built, or {} when disabled or unavailable."""
    if not _truthy(_env("GH_VAULT__BOOTSTRAP"), True):
        return {}
    client = vault_client()
    if client is None:
        return {}
    try:
        return read_layer(client)
    except Exception as e:
        logger.warning(f"⚠️ [VAULT] bootstrap read failed: {type(e).__name__}: {e}")
        return {}
