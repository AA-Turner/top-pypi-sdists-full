# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"vLLM plugin registration for TKV KV-cache compression."

import importlib.metadata
import logging
import os
import sys

from tkv.engine import prepare_calibration
from tkv.errors import TkvUnsupportedError
from tkv.integrations.calibration_bootstrap import (
    maybe_bootstrap_calibration,
    served_model_from_argv,
)
from tkv.integrations.vllm._adapter import boot_plan
from tkv.integrations.vllm._impl_refusals import warn_ignored_flags
from tkv.integrations.vllm.constants import BYPASS_CACHE_DTYPES, CODEC_CACHE_DTYPE

try:
    from vllm.logger import init_logger as _init_logger

    logger = _init_logger(__name__)
except Exception:
    logger = logging.getLogger(__name__)


# The upstream vLLM release arbicity/vllm-turbo `main` is rebased onto.
_VLLM_BASE = "v0.35.0"


class StaleVllmForkError(TkvUnsupportedError):
    """The installed vLLM lacks a fork hook this integration needs."""


def _stale_vllm(hook: str) -> StaleVllmForkError:
    "The refusal of a vLLM without ``hook``, naming the installed and the supported release."
    try:
        found = importlib.metadata.version("vllm")
    except importlib.metadata.PackageNotFoundError:
        found = "of unknown version"
    return StaleVllmForkError(
        f"The installed vLLM ({found}) does not take this TKV hook: {hook}. TKV supports "
        f"vLLM {_VLLM_BASE} with the arbicity/vllm-turbo fork; use an image built from "
        "docker/Dockerfile."
    )


def _adopt_bypass_cache_dtype(slot) -> None:
    "Bind the bypass cache dtypes to the declared native slot's cache dtype."
    adapter = boot_plan().adapter
    for dtype_name in BYPASS_CACHE_DTYPES:
        adapter.bind_cache_dtype(dtype_name, slot.cache_dtype)


def _register_cache_dtype() -> None:
    """Register ``"tkv"`` (packed codec bytes) and ``"tkv-bf16"`` /
    ``"tkv-bypass"`` (the model's own KV) as valid ``--kv-cache-dtype`` values.
    """
    import torch

    from tkv.runtime.bypass_slot import adopt_bypass_slot

    boot_plan().adapter.bind_cache_dtype(CODEC_CACHE_DTYPE, torch.uint8)
    adopt_bypass_slot(_adopt_bypass_cache_dtype)
    logger.info("TKV: registered cache dtypes")


def _patch_hf_validate_local_paths() -> None:
    """Allow existing local paths through the Hugging Face repo-id validator.

    Optional: it patches huggingface_hub, not vLLM, and without it a local path is
    refused by the validator itself, by name, before anything is served.
    """
    try:
        import huggingface_hub.utils._validators as _hv

        orig = _hv.validate_repo_id
        if getattr(orig, "_tkv_local_path_guard", False):
            return

        def _validate_repo_id_local_ok(repo_id, *args, **kwargs):
            if isinstance(repo_id, (str, os.PathLike)):
                s = os.fspath(repo_id)
                # Only treat it as a local path when it actually contains a
                # separator AND exists — never shadow a bare "repo_name" or a
                # well-formed "namespace/repo_name" that happens to be a
                # relative dir name we should still validate as a hub id.
                if (os.sep in s or "/" in s) and os.path.exists(s):
                    return None
            return orig(repo_id, *args, **kwargs)

        _validate_repo_id_local_ok._tkv_local_path_guard = True
        # Expose the wrapped original so callers (and tests) can recover the
        # pristine validator without closure spelunking.
        _validate_repo_id_local_ok.__wrapped__ = orig
        _hv.validate_repo_id = _validate_repo_id_local_ok
        logger.info("TKV: patched huggingface_hub repo-id validator for local model paths")
    except Exception as e:  # pragma: no cover - defensive
        logger.warning(
            "TKV: could not patch hf repo-id validator (%s); local model paths may fail", e
        )


def _patch_attention_spec_per_layer() -> None:
    "Adopt layer identity for per-layer TKV KV-cache spec construction."
    import dataclasses

    try:
        from vllm.model_executor.layers.attention.attention import Attention
    except ImportError as e:
        raise _stale_vllm("vllm.model_executor.layers.attention.attention.Attention") from e

    def _adopt(self, spec):
        from tkv.integrations.vllm.specs import adopt_layer_identity, to_tkv_spec

        # An engine without the backend-declared spec class hands back the
        # stock spec; the TKV backend's customize_spec is what packs it.
        if (
            getattr(self, "attn_backend", None) is not None
            and getattr(self.attn_backend, "get_name", lambda: None)() == "TURBO_ATTN"
        ):
            spec = to_tkv_spec(spec)
        return adopt_layer_identity(spec, getattr(self, "layer_name", None))

    if hasattr(Attention, "get_kv_cache_config"):
        orig = Attention.get_kv_cache_config
        if getattr(orig, "_tkv_per_layer_spec", False):
            return

        def get_kv_cache_config(self, vllm_config):
            cfg = orig(self, vllm_config)
            if cfg is None:
                return None
            spec = _adopt(self, cfg.spec)
            return cfg if spec is cfg.spec else dataclasses.replace(cfg, spec=spec)

        get_kv_cache_config._tkv_per_layer_spec = True
        get_kv_cache_config.__wrapped__ = orig
        Attention.get_kv_cache_config = get_kv_cache_config
        logger.info(
            "TKV: patched Attention.get_kv_cache_config for per-layer smart-mix slot sizing"
        )
        return

    if not hasattr(Attention, "get_kv_cache_spec"):
        raise _stale_vllm("Attention.get_kv_cache_config (or get_kv_cache_spec)")

    orig = Attention.get_kv_cache_spec
    if getattr(orig, "_tkv_per_layer_spec", False):
        return

    def get_kv_cache_spec(self, vllm_config):
        return _adopt(self, orig(self, vllm_config))

    get_kv_cache_spec._tkv_per_layer_spec = True
    get_kv_cache_spec.__wrapped__ = orig
    Attention.get_kv_cache_spec = get_kv_cache_spec
    logger.info("TKV: patched Attention.get_kv_cache_spec for per-layer smart-mix slot sizing")


def _argv_value(flag: str) -> str | None:
    """Return the value of ``--flag VAL`` or ``--flag=VAL`` from ``sys.argv``,
    or ``None`` if the flag is absent.
    """
    import sys

    for i, a in enumerate(sys.argv):
        if a == flag and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        if a.startswith(flag + "="):
            return a[len(flag) + 1 :]
    return None


def _serves_tkv() -> bool:
    """Whether this process is ``vllm serve`` with a tkv ``--kv-cache-dtype``."""
    import sys

    cache_dtype = _argv_value("--kv-cache-dtype")
    return "serve" in sys.argv and bool(cache_dtype) and cache_dtype.startswith("tkv")


def _preflight_validate() -> None:
    "Validate TKV deployment settings and cache-directory writability."
    if _serves_tkv():
        # Backend auto-derived from the dtype: fail only on an explicit
        # non-turbo-attn ``--attention-backend`` (skip-layers exempt).
        skip_layers = _argv_value("--kv-cache-dtype-skip-layers")
        backend = (_argv_value("--attention-backend") or "").upper().replace("-", "_")
        if not skip_layers and backend and backend not in ("TURBO_ATTN", "AUTO"):
            raise RuntimeError(
                "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: --kv-cache-dtype tkv is served "
                "only by the TURBO_ATTN attention backend.\n"
                f"  got --attention-backend={backend}\n"
                "\n"
                "The backend is auto-derived from --kv-cache-dtype tkv — do NOT pass\n"
                "--attention-backend, or set it to TURBO_ATTN. A different backend cannot\n"
                "serve the tkv dtype and would fail late with an opaque error.\n"
                "\n"
                "See docker/GOTCHAS.md for details.\n"
            )

    # The autotune cache dir must be writable (splits table persists
    # here). Per-PID probe so TP > 1 workers don't race on unlink.
    from tkv.runtime.autotune import _default_cache_dir

    cd = _default_cache_dir()
    try:
        cd.mkdir(parents=True, exist_ok=True)
        probe = cd / f".tkv_writable_probe.{os.getpid()}"
        probe.write_text("ok")
        probe.unlink(missing_ok=True)
    except (PermissionError, OSError) as e:
        raise RuntimeError(
            f"\n\nTURBO ATTENTION PRE-FLIGHT FAIL: cache dir {cd} is not writable ({e}).\n"
            "\n"
            "The autotune sweep persists its splits table here across runs.\n"
            "Either:\n"
            f"    - chown {cd} to the running user, or\n"
            "    - set TKV_CACHE_DIR=/some/writable/path before starting vllm.\n"
            "\n"
            "See docker/GOTCHAS.md for details.\n"
        ) from e


def _patch_backend_resolution() -> None:
    "Resolve lifecycle hooks to TURBO_ATTN when the TKV dtype selects it."
    from vllm.v1.attention.backend import AttentionBackend
    from vllm.v1.attention.backends.registry import AttentionBackendEnum

    from tkv.integrations.vllm._backend_resolution import wrap_backend_resolver

    if wrap_backend_resolver(AttentionBackend, AttentionBackendEnum.TURBO_ATTN.get_class):
        logger.info("TKV: lifecycle hooks resolve TURBO_ATTN from --kv-cache-dtype tkv")
    else:
        raise StaleVllmForkError(
            "The installed vLLM has no AttentionBackend.resolve_user_selected_backend hook "
            "(stock upstream vLLM cannot host --kv-cache-dtype tkv). "
            "Install the arbicity/vllm-turbo fork (https://github.com/arbicity/vllm-turbo) "
            "or use the docker/compose.vllm.yaml image."
        )


def register_tkv() -> None:
    "Register the TKV backend and cache dtype, and initialize plugin integrations."
    import vllm.v1.worker.gpu_worker as _gw_gate

    if getattr(_gw_gate.Worker, "_tkv_registered", False):
        logger.info("TKV plugin already registered; skipping")
        return

    _patch_hf_validate_local_paths()
    _patch_attention_spec_per_layer()
    _preflight_validate()
    warn_ignored_flags()
    # A deployment that serves tkv is always calibrated: from TKV_CALIBRATION_FILE, the
    # store that ships for the model, or one fitted here; a fit that leaves no file
    # refuses the boot. TKV_CALIBRATION=none serves uncalibrated expressly.
    prepare_calibration(
        boot_plan(),
        bootstrap=maybe_bootstrap_calibration,
        enforce=_serves_tkv(),
        strict=True,
        see="See docker/GOTCHAS.md for details.",
        model=served_model_from_argv(sys.argv),
    )

    from vllm.v1.attention.backends.registry import (
        AttentionBackendEnum,
        register_backend,
    )

    # Dynamically register the TURBO_ATTN backend enum member (upstream
    # vLLM >= v0.35.0 creates AttentionBackendEnum.TURBO_ATTN via string
    # registration), or override it if already present on the enum. This
    # reserves ``--attention-backend TURBO_ATTN`` for TKV while leaving
    # CUSTOM as the generic third-party plugin slot.
    backend_path = "tkv.integrations.vllm.backend_class.TkvAttentionBackend"
    existing = getattr(AttentionBackendEnum, "TURBO_ATTN", None)
    if existing is not None:
        register_backend(existing, backend_path)
    else:
        try:
            register_backend("TURBO_ATTN", backend_path)
        except (TypeError, ValueError, KeyError, AttributeError) as e:
            raise StaleVllmForkError(
                f"The installed vLLM rejected dynamic TURBO_ATTN backend registration ({e}). "
                "Stock upstream vLLM is not supported for --kv-cache-dtype tkv; "
                "install the arbicity/vllm-turbo fork (https://github.com/arbicity/vllm-turbo)."
            ) from e
        if getattr(AttentionBackendEnum, "TURBO_ATTN", None) is None:
            raise StaleVllmForkError(
                "The installed vLLM did not expose AttentionBackendEnum.TURBO_ATTN after "
                "register_backend(). Install the arbicity/vllm-turbo fork "
                "(https://github.com/arbicity/vllm-turbo)."
            )

    _patch_backend_resolution()
    _register_cache_dtype()

    if os.environ.get("VLLM_MEMORY_SNAPSHOT", "") == "1":
        from tkv.debug import oom_snapshot

        oom_snapshot.enable()

    _gw_gate.Worker._tkv_registered = True
    logger.info("TKV plugin registered successfully")
