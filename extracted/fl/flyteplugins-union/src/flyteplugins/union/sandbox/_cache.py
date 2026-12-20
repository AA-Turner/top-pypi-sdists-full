"""Unpersisted cache disk path (:data:`CACHE_PATH`) used by ``SandboxEnvironment(mount_cache=True)``.

When ``mount_cache=True`` is set on a :class:`SandboxEnvironment`, the sandbox
mounts an unpersisted cache disk at ``/cache`` and automatically configures
cache environment variables for common package managers and build tools (pip,
uv, Poetry, Hugging Face, PyTorch, npm, Yarn, Bun, Go, ccache, sccache, and
``XDG_CACHE_HOME``). Any variables in ``SandboxEnvironment.env_vars`` override
these defaults.
"""

from __future__ import annotations

from typing import Dict

#: Mount path for the unpersisted cache disk when ``SandboxEnvironment(mount_cache=True)`` is set.
CACHE_PATH = "/cache"

# Each tool's cache, under the cache disk. Only variables that move a
# cache: none moves what a tool installs (CARGO_HOME, GOPATH, npm's prefix),
# which would then be lost with the cache.
_CACHES: Dict[str, str] = {
    # Anything that follows the XDG base directories and has no variable of
    # its own here.
    "XDG_CACHE_HOME": "xdg",
    # Python
    "PIP_CACHE_DIR": "pip",
    "UV_CACHE_DIR": "uv",
    "POETRY_CACHE_DIR": "poetry",
    # The hub's and datasets' caches, not HF_HOME, which also holds the
    # Hugging Face token.
    "HF_HUB_CACHE": "huggingface/hub",
    "HF_DATASETS_CACHE": "huggingface/datasets",
    "TORCH_HOME": "torch",
    # JavaScript
    "npm_config_cache": "npm",
    "YARN_CACHE_FOLDER": "yarn",
    "BUN_INSTALL_CACHE_DIR": "bun",
    # Go
    "GOCACHE": "go/build",
    "GOMODCACHE": "go/mod",
    # C, C++ and Rust compiler caches
    "CCACHE_DIR": "ccache",
    "SCCACHE_DIR": "sccache",
}


def cache_env() -> Dict[str, str]:
    """Internal helper returning default cache environment variables applied when
    ``SandboxEnvironment(mount_cache=True)`` is set.

    Points caches for pip, uv, Poetry, Hugging Face (hub and datasets),
    PyTorch, npm, Yarn, Bun, Go, ccache, sccache, and ``XDG_CACHE_HOME`` under
    :data:`CACHE_PATH`, and sets ``UV_LINK_MODE=copy`` so ``uv`` copies instead
    of hardlinking across disks. Only caches are moved (not installed packages
    or toolchains).
    """
    env = {name: f"{CACHE_PATH}/{sub}" for name, sub in _CACHES.items()}
    # uv hardlinks from its cache into a virtualenv, which fails across
    # filesystems (/cache and the session's disk) with a warning on every
    # install: copy instead.
    env["UV_LINK_MODE"] = "copy"
    return env


__all__ = ["CACHE_PATH", "cache_env"]
