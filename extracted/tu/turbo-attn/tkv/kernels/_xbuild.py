# SPDX-License-Identifier: Apache-2.0
"""Cross-build torch extensions for aarch64 on x86_64.

Importing patches the build when TKV_XBUILD_TARGET=aarch64; ``install`` adds the toolchain.
"""

from __future__ import annotations

import os
import sys
import types


def _target() -> str:
    return os.environ.get("TKV_XBUILD_TARGET") or os.environ.get("ARBI_XBUILD_TARGET") or ""


_ce = None
if _target() == "aarch64":
    os.environ.setdefault("TKV_TARGET_MACHINE", "aarch64")
    try:
        import torch.utils.cpp_extension as _ce
    except ImportError:
        # No torch on this interpreter's path: it cannot build an extension.
        _ce = None

if _ce is not None:
    _TORCH = os.environ.get("TKV_XBUILD_TORCH") or os.environ["ARBI_XBUILD_TORCH"]
    _CUDA_LIB = (
        os.environ.get("TKV_XBUILD_CUDA_LIB")
        or os.environ.get("ARBI_XBUILD_CUDA_LIB")
        or "/usr/local/cuda/targets/sbsa-linux/lib"
    )
    _ce._TORCH_PATH = _TORCH
    _ce.TORCH_LIB_PATH = os.path.join(_TORCH, "lib")
    _join_cuda_home = _ce._join_cuda_home

    def _xjoin_cuda_home(*paths: str) -> str:
        if paths and paths[0] in ("lib64", "lib"):
            return os.path.join(_CUDA_LIB, *paths[1:])
        return _join_cuda_home(*paths)

    _ce._join_cuda_home = _xjoin_cuda_home

    # A cross gcc ignores LIBRARY_PATH, so a module linking the driver (-lcuda)
    # finds the SBSA stub through an explicit -L on every link line.
    _prepare_ldflags = _ce._prepare_ldflags

    def _xprepare_ldflags(*args, **kwargs):
        return [*_prepare_ldflags(*args, **kwargs), f"-L{os.path.join(_CUDA_LIB, 'stubs')}"]

    _ce._prepare_ldflags = _xprepare_ldflags

    class _Unloadable(types.ModuleType):
        """What a cross build hands its caller instead of the module."""

        def __getattr__(self, name: str):
            if name.startswith("__"):
                raise AttributeError(name)
            return lambda *_args, **_kwargs: None

    def _import_module_from_library(module_name, path, _is_python_module):
        mod = _Unloadable(module_name)
        mod.__file__ = os.path.join(path, f"{module_name}.so")
        sys.modules.setdefault(module_name, mod)
        return mod

    _ce._import_module_from_library = _import_module_from_library

    def cross_import(name: str, so: str, is_python_module: bool, library_loaded: object):
        """Import of a shared or reused build: usable when it is an aarch64 ELF, else a miss."""
        try:
            with open(so, "rb") as fh:
                head = fh.read(20)
        except OSError:
            return None
        if head[:4] != b"\x7fELF" or head[18:20] != b"\xb7\x00":
            return None
        if not is_python_module:
            return library_loaded
        return _import_module_from_library(name, os.path.dirname(so), True)


_INSTALL = r"""
set -eu
PY="$1"; DEST="$2"
. /etc/os-release
signed="$(sed -n 's|^deb \(\[[^]]*\]\) *https://developer\.download\.nvidia\.com/.*|\1 |p' /etc/apt/sources.list.d/cuda*.list 2>/dev/null | head -n1)"
echo "deb ${signed}https://developer.download.nvidia.com/compute/cuda/repos/ubuntu${VERSION_ID%%.*}${VERSION_ID#*.}/cross-linux-sbsa /" \
    > /etc/apt/sources.list.d/cuda-cross-sbsa.list
sed -i '/^Types:/a Architectures: amd64' /etc/apt/sources.list.d/ubuntu.sources
printf 'Types: deb\nURIs: http://ports.ubuntu.com/ubuntu-ports\nSuites: %s %s-updates %s-security\nComponents: main universe\nArchitectures: arm64\nSigned-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' \
    "$VERSION_CODENAME" "$VERSION_CODENAME" "$VERSION_CODENAME" > /etc/apt/sources.list.d/ubuntu-ports.sources
dpkg --add-architecture arm64
apt-get update
rel="$(nvcc --version | sed -n 's/.*release \([0-9]*\)\.\([0-9]*\).*/\1-\2/p')"
pkgs="g++-aarch64-linux-gnu"
for pair in "cuda-nvcc-${rel}:cuda-nvcc-cross-sbsa-${rel}" "cuda-cudart-dev-${rel}:cuda-cudart-cross-sbsa-${rel}" \
            "cuda-cccl-${rel}:cuda-cccl-cross-sbsa-${rel}" "cuda-crt-${rel}:cuda-crt-cross-sbsa-${rel}" \
            "cuda-driver-dev-${rel}:cuda-driver-cross-sbsa-${rel}" "libcublas-dev-${rel}:libcublas-cross-sbsa-${rel}"; do
    v="$(dpkg-query -W -f '${Version}' "${pair%%:*}" 2>/dev/null || true)"
    pkgs="${pkgs} ${pair#*:}${v:+=${v}}"
done
py_dev="$(dpkg-query -W -f '${Version}' "libpython${PY}-dev")"
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ${pkgs}
cd /tmp && apt-get download "libpython${PY}-dev:arm64=${py_dev}"
dpkg -x libpython*-dev_*_arm64.deb /tmp/pydev
cp -a /tmp/pydev/usr/include/aarch64-linux-gnu /usr/include/
rm -rf /tmp/pydev /tmp/*.deb /var/lib/apt/lists/*
test -f "/usr/include/aarch64-linux-gnu/python${PY}/pyconfig.h"
test -d /usr/local/cuda/targets/sbsa-linux/lib
tv="$(python -c 'import torch; print(torch.__version__)')"
cu="${tv#*+}"; cp="cp$(echo "${PY}" | tr -d .)"
whl="torch-${tv%%+*}%2B${cu}-${cp}-${cp}-manylinux_2_28_aarch64.whl"
sha="$(curl -fsSL --retry 5 --retry-all-errors "https://download.pytorch.org/whl/${cu}/torch/" | grep -o "${whl}#sha256=[0-9a-f]*" | head -1 | cut -d= -f2)"
test -n "$sha"
curl -fsSL --retry 5 --retry-all-errors -o /tmp/torch.whl "https://download.pytorch.org/whl/${cu}/${whl}"
echo "${sha}  /tmp/torch.whl" | sha256sum -c -
mkdir -p "$DEST"
python -c "import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); [z.extract(n, sys.argv[2]) for n in z.namelist() if n.startswith(('torch/include/', 'torch/lib/'))]" \
    /tmp/torch.whl "$DEST"
rm /tmp/torch.whl
test -f "$DEST/torch/lib/libtorch.so"
"""


def install(python_version: str, dest: str) -> int:
    """Install the aarch64 cross toolchain for this image's CUDA, Python and torch."""
    import subprocess

    return subprocess.run(
        ["bash", "-c", _INSTALL, "xbuild-install", python_version, dest]
    ).returncode


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("install", help="install the aarch64 cross toolchain")
    i.add_argument("--python", required=True, help="the image's Python version, e.g. 3.12")
    i.add_argument(
        "--dest", default="/opt/xbuild-arm64", help="where the aarch64 torch include/lib go"
    )
    a = p.parse_args()
    sys.exit(install(a.python, a.dest))
