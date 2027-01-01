# -*- coding: utf-8 -*-
"""Environnement de calcul d'un résultat HEN (lot 5 de Zoheir, 13/12/2026, point 21c).

IPOPT, appelé par GEKKO en local (``GEKKO(remote=False)``), est un BINAIRE différent selon
la plateforme (``apm.exe`` sous Windows, ``apm`` sous Linux…). Sur un cas dégénéré (Ex1
de Yang et al. 2025 : plusieurs réseaux à quelques USD près), deux binaires peuvent
rendre deux topologies d'égal TAC. Chaque résultat garde donc la plateforme et
l'empreinte du binaire qui l'a produit, pour qu'un écart soit attribuable.
"""
from __future__ import annotations

import functools
import hashlib
import os
import platform
import sys


def _apm_binary() -> str | None:
    """Chemin du binaire APM que GEKKO lancera, même règle que gekko 1.3.2
    (``gekko.py``, ``GEKKO.solve``, choix de ``apm_exe`` l. 2109-2123), qui ne
    l'expose pas en fonction."""
    try:
        import gekko
    except ImportError:
        return None
    d = os.path.join(os.path.dirname(os.path.realpath(gekko.__file__)), "bin")
    if sys.platform in ("win32", "win64"):
        name = "apm.exe"
    elif sys.platform == "darwin":
        name = "apm_mac"
    elif sys.platform.startswith("linux"):
        u = os.uname()
        if u[4].startswith(("aarch64", "arm64")):
            name = "apm_aarch64"
        elif u[4].startswith(("arm", "aarch")):
            name = "apm_arm"
        elif "Microsoft" in u.release or "WSL" in u.release:
            name = "apm.exe"
        else:
            name = "apm"
    else:
        return None
    return os.path.join(d, name)


@functools.lru_cache(maxsize=1)
def _environment() -> tuple:
    try:
        import gekko
        gk = getattr(gekko, "__version__", None)
        if gk is None:
            from importlib.metadata import version
            gk = version("gekko")
    except Exception:  # noqa: BLE001 - absent ou illisible : dit, pas deviné
        gk = None
    exe = _apm_binary()
    sha = None
    if exe and os.path.isfile(exe):
        h = hashlib.sha256()
        with open(exe, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        sha = h.hexdigest()
    return (("platform", platform.platform()), ("machine", platform.machine()),
            ("python", platform.python_version()), ("gekko", gk),
            ("apm_binary", os.path.basename(exe) if exe else None), ("apm_sha256", sha))


def solver_environment() -> dict:
    """Plateforme, Python, version de GEKKO, nom et SHA-256 du binaire APM (IPOPT)."""
    return dict(_environment())
