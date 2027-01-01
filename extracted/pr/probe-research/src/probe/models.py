"""Stable public alias for the generated wire models.

Import request/response types from here, never from ``probe.generated.models``
directly. The generated module is a build artifact (see ``tools/codegen/gen_models.py``);
this seam means a change to how it is generated is a one-line update, not a
sweep across the SDK.

A model comes from ``generated.sdk_models`` and an enum from ``generated.enums``:
``generated.models`` holds the whole API, and building it costs every script and
command over a second. A new one: import it below, then run ``make gen-models``.

When the backend contract moves: refresh ``schema/openapi.json``
(``tools/codegen/dump_openapi.py``) and run ``make gen-models``. If a field the SDK
references was renamed or removed, the import or attribute use below fails fast,
that is the drift signal working as intended.

The expression-view models (``MetricViewCreate``/``Spec``/``Patch``/``Out``/``Data``,
``MetricViewPreviewRequest``) and ``DerivedProvenance`` back the read-time view
surface and the derived-metric write; ``probe.expr`` builds specs against them.

The ``/ingest/v1/runs`` body (``IngestRunRequest`` and its nested ``IngestRun`` /
``IngestArtifact``) is now declared in the backend schema, so the passive push is
generated and validated like every other write path.

"""

from __future__ import annotations

from .generated.enums import AnchorLevel, LineageEntityType, LineageRelation, ParentRelation, RunStatus
from .generated.sdk_models import (
    ArtifactCreate,
    ArtifactPinImpact,
    ArtifactVersionCreate,
    ArtifactVersionOut,
    CitationGraphOut,
    CitationLinkOut,
    DerivedProvenance,
    DownloadResponse,
    RelationCreate,
    EventOut,
    ExecutionRecordCreate,
    ExecutionRecordOut,
    ExperimentTrashedOut,
    ExperimentTrashPreviewOut,
    ExperimentVersionMint,
    ExperimentVersionOut,
    IngestArtifact,
    IngestRun,
    IngestRunRequest,
    LatestScalarsRequest,
    LineageRelationOut,
    MetricBatch,
    MetricPointIn,
    MetricViewCreate,
    MetricViewData,
    MetricViewOut,
    MetricViewPatch,
    MetricViewPreviewRequest,
    MetricViewSpec,
    PaperCitationsOut,
    ProjectCreate,
    ProjectExperimentCreate,
    ProjectExperimentDetailOut,
    ProjectExperimentListOut,
    ProjectExperimentMutationOut,
    ProjectExperimentOut,
    ProjectExperimentPatch,
    ProjectWorkspaceOut,
    RunCreate,
    RunDetailOut,
    RunGroupCreate,
    RunGroupOut,
    RunGroupPatch,
    RunOut,
    RunPatch,
    TimelineEventBatch,
    TimelineEventCreate,
    StepCreate,
    TokenCreate,
    TokenCreated,
    TokenOut,
    UploadGcRequest,
    UploadGcResult,
    ScopedUploadRequest,
    UploadRequest,
    UploadResponse,
)

# The citation graph's two enums carry generic generated names (the schema now
# has two `Direction`s, so FastAPI names this one by its module; `GraphState`);
# they are re-exported under names that say what they are.
from .generated.enums import AppPapersCitationStoreDirection as CitationDirection
from .generated.enums import GraphState as CitationGraphState

# The research literature (`Client.find_papers`, `probe paper find`).
from .generated.enums import PaperExpansion, PaperMode

#: What a scope id or slug names (`GET /v1/scopes/...`): project, experiment or
#: run. The generator names it after its server module.
from .generated.enums import AppProjectsTwinScopeKind as ScopeKind
#: A token's auth scope (read, write, admin, ...). A later enum took the bare name `Scope`.
from .generated.enums import ScopeModel as Scope
from .generated.enums import ProjectKind

#: The experiment create body. `/v1/experiments` was retired by 0231 and its
#: `ExperimentCreate` with it; the light experiments' experiment API creates
#: through `POST /v1/projects/{project_id}/experiments`, whose body is
#: `ProjectExperimentCreate` (slug, question, name, authored_by -- the project
#: is the path). Kept under the old public name so `from probe.models import
#: ExperimentCreate` still imports.
ExperimentCreate = ProjectExperimentCreate

__all__ = [
    # The vertically-movable artifact anchors, backing `probe artifact move --to`.
    # Taken from the contract rather than spelled out in the CLI so a level the
    # backend adds arrives with `make regen` instead of by hand.
    "AnchorLevel",
    "ArtifactCreate",
    "ArtifactPinImpact",
    "ArtifactVersionCreate",
    "ArtifactVersionOut",
    # The citation graph (`Client.citation_graph`, `Client.paper_citations`).
    "CitationDirection",
    "CitationGraphOut",
    "CitationGraphState",
    "CitationLinkOut",
    "DerivedProvenance",
    "DownloadResponse",
    "RelationCreate",
    "EventOut",
    "ExecutionRecordCreate",
    "ExecutionRecordOut",
    "ExperimentCreate",
    "ExperimentTrashedOut",
    "ExperimentTrashPreviewOut",
    "ExperimentVersionMint",
    "ExperimentVersionOut",
    "IngestArtifact",
    "IngestRun",
    "IngestRunRequest",
    "LatestScalarsRequest",
    "LineageRelationOut",
    "LineageEntityType",
    "LineageRelation",
    "MetricBatch",
    "MetricPointIn",
    "MetricViewCreate",
    "MetricViewData",
    "MetricViewOut",
    "MetricViewPatch",
    "MetricViewPreviewRequest",
    "MetricViewSpec",
    "PaperCitationsOut",
    "PaperExpansion",
    "PaperMode",
    "ParentRelation",
    "ProjectCreate",
    "ProjectKind",
    "ScopeKind",
    # The experiment API (light experiments; `Client.*_experiment`).
    "ProjectExperimentCreate",
    "ProjectExperimentDetailOut",
    "ProjectExperimentListOut",
    "ProjectExperimentMutationOut",
    "ProjectExperimentOut",
    "ProjectExperimentPatch",
    "ProjectWorkspaceOut",
    "RunCreate",
    "RunDetailOut",
    "RunGroupCreate",
    "RunGroupOut",
    "RunGroupPatch",
    "RunOut",
    "RunPatch",
    "RunStatus",
    "Scope",
    "TimelineEventBatch",
    "TimelineEventCreate",
    "StepCreate",
    "TokenCreate",
    "TokenCreated",
    "TokenOut",
    "UploadGcRequest",
    "UploadGcResult",
    "ScopedUploadRequest",
    "UploadRequest",
    "UploadResponse",
]
