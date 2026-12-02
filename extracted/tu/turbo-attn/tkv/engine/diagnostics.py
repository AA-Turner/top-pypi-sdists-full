# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Build and runtime metadata for tkv."

from __future__ import annotations

from dataclasses import dataclass

import torch

from tkv.engine.api import engine_api
from tkv.kernels.cuda.prefill.arch_support import SUPPORTED_PREFILL_MAJORS

__all__ = ["BuildInfo", "build_info"]


@dataclass(frozen=True)
class BuildInfo:
    "Metadata identifying a tkv build and its runtime compatibility."

    package_version: str
    api_version: tuple[int, int]
    commit: str | None
    store_schema: int
    #: Major compute capabilities the prefill kernels serve (8 is sm_8x).
    supported_arch_majors: tuple[int, ...]
    torch_version: str
    #: CUDA version torch was built against; None for a CPU-only torch.
    cuda_version: str | None

    def cache_key(self) -> tuple[tuple[int, int], str, str | None]:
        "Return the cache identity tuple: API version, package version, and commit."
        return (self.api_version, self.package_version, self.commit)


def build_info() -> BuildInfo:
    """The tkv build and the torch/CUDA it runs against. Touches no GPU."""
    api = engine_api()
    return BuildInfo(
        package_version=api.package_version,
        api_version=api.api_version,
        commit=api.commit,
        store_schema=api.store_schema,
        supported_arch_majors=tuple(SUPPORTED_PREFILL_MAJORS),
        torch_version=str(torch.__version__),
        cuda_version=torch.version.cuda,
    )
