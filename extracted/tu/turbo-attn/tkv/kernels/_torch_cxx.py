# SPDX-License-Identifier: Apache-2.0
"""PyTorch header policy without optional packaging or test dependencies."""

from __future__ import annotations

import re


def _torch_cuda_cxx_flag(torch_version: str) -> str:
    "Return the required C++ standard flag for a PyTorch version."
    release = re.match(r"^v?(?:\d+!)?(\d+)(?:\.(\d+))?", torch_version.strip(), re.IGNORECASE)
    if release is None:
        raise ValueError(f"invalid PyTorch version: {torch_version!r}")
    major, minor = int(release[1]), int(release[2] or 0)
    return "-std=c++20" if (major, minor) >= (2, 14) else "-std=c++17"
