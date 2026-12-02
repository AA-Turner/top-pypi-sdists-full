# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Public API for engine integration, boot planning, and diagnostics."

from tkv.engine.api import API_VERSION, EngineApi, engine_api, require
from tkv.engine.boot import (
    BootPhaseError,
    BootPlan,
    BootPreflightError,
    BudgetExceeded,
    FoldReport,
    MemoryReport,
    Requested,
    bound_autotune,
    build_core,
    fold_o_proj,
    plan_memory,
    prepare_calibration,
    prewarm,
    refuse,
    refuse_layer,
    ring_layer_shapes,
)
from tkv.engine.diagnostics import BuildInfo, build_info
from tkv.engine.protocol import (
    BudgetModel,
    DeploymentShape,
    EngineAdapter,
    EngineCaps,
    LayerFacts,
    OProjTarget,
    Phase,
)
from tkv.errors import TkvApiMismatch, UnsupportedFeatureError

__all__ = [
    "API_VERSION",
    "BootPhaseError",
    "BootPlan",
    "BootPreflightError",
    "BudgetExceeded",
    "BudgetModel",
    "BuildInfo",
    "DeploymentShape",
    "EngineAdapter",
    "EngineApi",
    "EngineCaps",
    "FoldReport",
    "LayerFacts",
    "MemoryReport",
    "OProjTarget",
    "Phase",
    "Requested",
    "TkvApiMismatch",
    "UnsupportedFeatureError",
    "bound_autotune",
    "build_core",
    "build_info",
    "engine_api",
    "fold_o_proj",
    "plan_memory",
    "prepare_calibration",
    "prewarm",
    "refuse",
    "refuse_layer",
    "require",
    "ring_layer_shapes",
]
