from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import identity_pb2 as _identity_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ProviderPlanStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PROVIDER_PLAN_STATUS_UNSPECIFIED: _ClassVar[ProviderPlanStatus]
    PROVIDER_PLAN_STATUS_PENDING: _ClassVar[ProviderPlanStatus]
    PROVIDER_PLAN_STATUS_PUBLISHING: _ClassVar[ProviderPlanStatus]
    PROVIDER_PLAN_STATUS_READY: _ClassVar[ProviderPlanStatus]
    PROVIDER_PLAN_STATUS_FAILED: _ClassVar[ProviderPlanStatus]

class ValuesView(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    VALUES_VIEW_UNSPECIFIED: _ClassVar[ValuesView]
    VALUES_VIEW_FLEET_VALUES: _ClassVar[ValuesView]
    VALUES_VIEW_FULL_VALUES: _ClassVar[ValuesView]

class ValuesEditOp(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    VALUES_EDIT_OP_UNSPECIFIED: _ClassVar[ValuesEditOp]
    VALUES_EDIT_OP_SET: _ClassVar[ValuesEditOp]
    VALUES_EDIT_OP_REMOVE: _ClassVar[ValuesEditOp]
    VALUES_EDIT_OP_RESET: _ClassVar[ValuesEditOp]

class DeploymentRevisionCause(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    DEPLOYMENT_REVISION_CAUSE_UNSPECIFIED: _ClassVar[DeploymentRevisionCause]
    DEPLOYMENT_REVISION_CAUSE_INITIAL_DEPLOYMENT: _ClassVar[DeploymentRevisionCause]
    DEPLOYMENT_REVISION_CAUSE_USER_UPDATE: _ClassVar[DeploymentRevisionCause]
    DEPLOYMENT_REVISION_CAUSE_ROLLBACK: _ClassVar[DeploymentRevisionCause]
    DEPLOYMENT_REVISION_CAUSE_SOURCE_REFRESH: _ClassVar[DeploymentRevisionCause]

class DeploymentRevisionState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    DEPLOYMENT_REVISION_STATE_UNSPECIFIED: _ClassVar[DeploymentRevisionState]
    DEPLOYMENT_REVISION_STATE_PENDING: _ClassVar[DeploymentRevisionState]
    DEPLOYMENT_REVISION_STATE_APPLYING: _ClassVar[DeploymentRevisionState]
    DEPLOYMENT_REVISION_STATE_APPLIED: _ClassVar[DeploymentRevisionState]
    DEPLOYMENT_REVISION_STATE_FAILED: _ClassVar[DeploymentRevisionState]
    DEPLOYMENT_REVISION_STATE_SUPERSEDED: _ClassVar[DeploymentRevisionState]

class LifecyclePhase(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    LIFECYCLE_PHASE_UNSPECIFIED: _ClassVar[LifecyclePhase]
    LIFECYCLE_PHASE_AGENT_INSTALLATION: _ClassVar[LifecyclePhase]
    LIFECYCLE_PHASE_UNION_INSTALLATION: _ClassVar[LifecyclePhase]

class LifecycleState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    LIFECYCLE_STATE_UNSPECIFIED: _ClassVar[LifecycleState]
    LIFECYCLE_STATE_INSTALLING: _ClassVar[LifecycleState]
    LIFECYCLE_STATE_COMPLETED: _ClassVar[LifecycleState]

class LifecycleResult(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    LIFECYCLE_RESULT_UNSPECIFIED: _ClassVar[LifecycleResult]
    LIFECYCLE_RESULT_SUCCESS: _ClassVar[LifecycleResult]
    LIFECYCLE_RESULT_FAILURE: _ClassVar[LifecycleResult]

class ClusterConnectivity(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLUSTER_CONNECTIVITY_UNSPECIFIED: _ClassVar[ClusterConnectivity]
    CLUSTER_CONNECTIVITY_CONNECTED: _ClassVar[ClusterConnectivity]
    CLUSTER_CONNECTIVITY_DISCONNECTED: _ClassVar[ClusterConnectivity]

class ClusterHealth(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLUSTER_HEALTH_UNSPECIFIED: _ClassVar[ClusterHealth]
    CLUSTER_HEALTH_HEALTHY: _ClassVar[ClusterHealth]
    CLUSTER_HEALTH_UNHEALTHY: _ClassVar[ClusterHealth]

class ValuesRenderState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    VALUES_RENDER_STATE_UNSPECIFIED: _ClassVar[ValuesRenderState]
    VALUES_RENDER_STATE_SUCCESS: _ClassVar[ValuesRenderState]
    VALUES_RENDER_STATE_FAILURE: _ClassVar[ValuesRenderState]

class RenderDiagnosticsAvailability(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    RENDER_DIAGNOSTICS_AVAILABILITY_UNSPECIFIED: _ClassVar[RenderDiagnosticsAvailability]
    RENDER_DIAGNOSTICS_AVAILABILITY_CAPTURED: _ClassVar[RenderDiagnosticsAvailability]
    RENDER_DIAGNOSTICS_AVAILABILITY_NOT_CAPTURED: _ClassVar[RenderDiagnosticsAvailability]
    RENDER_DIAGNOSTICS_AVAILABILITY_NOT_APPLICABLE: _ClassVar[RenderDiagnosticsAvailability]
PROVIDER_PLAN_STATUS_UNSPECIFIED: ProviderPlanStatus
PROVIDER_PLAN_STATUS_PENDING: ProviderPlanStatus
PROVIDER_PLAN_STATUS_PUBLISHING: ProviderPlanStatus
PROVIDER_PLAN_STATUS_READY: ProviderPlanStatus
PROVIDER_PLAN_STATUS_FAILED: ProviderPlanStatus
VALUES_VIEW_UNSPECIFIED: ValuesView
VALUES_VIEW_FLEET_VALUES: ValuesView
VALUES_VIEW_FULL_VALUES: ValuesView
VALUES_EDIT_OP_UNSPECIFIED: ValuesEditOp
VALUES_EDIT_OP_SET: ValuesEditOp
VALUES_EDIT_OP_REMOVE: ValuesEditOp
VALUES_EDIT_OP_RESET: ValuesEditOp
DEPLOYMENT_REVISION_CAUSE_UNSPECIFIED: DeploymentRevisionCause
DEPLOYMENT_REVISION_CAUSE_INITIAL_DEPLOYMENT: DeploymentRevisionCause
DEPLOYMENT_REVISION_CAUSE_USER_UPDATE: DeploymentRevisionCause
DEPLOYMENT_REVISION_CAUSE_ROLLBACK: DeploymentRevisionCause
DEPLOYMENT_REVISION_CAUSE_SOURCE_REFRESH: DeploymentRevisionCause
DEPLOYMENT_REVISION_STATE_UNSPECIFIED: DeploymentRevisionState
DEPLOYMENT_REVISION_STATE_PENDING: DeploymentRevisionState
DEPLOYMENT_REVISION_STATE_APPLYING: DeploymentRevisionState
DEPLOYMENT_REVISION_STATE_APPLIED: DeploymentRevisionState
DEPLOYMENT_REVISION_STATE_FAILED: DeploymentRevisionState
DEPLOYMENT_REVISION_STATE_SUPERSEDED: DeploymentRevisionState
LIFECYCLE_PHASE_UNSPECIFIED: LifecyclePhase
LIFECYCLE_PHASE_AGENT_INSTALLATION: LifecyclePhase
LIFECYCLE_PHASE_UNION_INSTALLATION: LifecyclePhase
LIFECYCLE_STATE_UNSPECIFIED: LifecycleState
LIFECYCLE_STATE_INSTALLING: LifecycleState
LIFECYCLE_STATE_COMPLETED: LifecycleState
LIFECYCLE_RESULT_UNSPECIFIED: LifecycleResult
LIFECYCLE_RESULT_SUCCESS: LifecycleResult
LIFECYCLE_RESULT_FAILURE: LifecycleResult
CLUSTER_CONNECTIVITY_UNSPECIFIED: ClusterConnectivity
CLUSTER_CONNECTIVITY_CONNECTED: ClusterConnectivity
CLUSTER_CONNECTIVITY_DISCONNECTED: ClusterConnectivity
CLUSTER_HEALTH_UNSPECIFIED: ClusterHealth
CLUSTER_HEALTH_HEALTHY: ClusterHealth
CLUSTER_HEALTH_UNHEALTHY: ClusterHealth
VALUES_RENDER_STATE_UNSPECIFIED: ValuesRenderState
VALUES_RENDER_STATE_SUCCESS: ValuesRenderState
VALUES_RENDER_STATE_FAILURE: ValuesRenderState
RENDER_DIAGNOSTICS_AVAILABILITY_UNSPECIFIED: RenderDiagnosticsAvailability
RENDER_DIAGNOSTICS_AVAILABILITY_CAPTURED: RenderDiagnosticsAvailability
RENDER_DIAGNOSTICS_AVAILABILITY_NOT_CAPTURED: RenderDiagnosticsAvailability
RENDER_DIAGNOSTICS_AVAILABILITY_NOT_APPLICABLE: RenderDiagnosticsAvailability

class DeploymentTarget(_message.Message):
    __slots__ = ["cluster_id", "chart_id", "chart", "created_at"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    CHART_ID_FIELD_NUMBER: _ClassVar[int]
    CHART_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    chart_id: str
    chart: Chart
    created_at: _timestamp_pb2.Timestamp
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., chart_id: _Optional[str] = ..., chart: _Optional[_Union[Chart, _Mapping]] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ChartReference(_message.Message):
    __slots__ = ["chart_id", "coordinates"]
    CHART_ID_FIELD_NUMBER: _ClassVar[int]
    COORDINATES_FIELD_NUMBER: _ClassVar[int]
    chart_id: str
    coordinates: ChartCoordinates
    def __init__(self, chart_id: _Optional[str] = ..., coordinates: _Optional[_Union[ChartCoordinates, _Mapping]] = ...) -> None: ...

class ChartCoordinates(_message.Message):
    __slots__ = ["chart_name", "version"]
    CHART_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    chart_name: str
    version: str
    def __init__(self, chart_name: _Optional[str] = ..., version: _Optional[str] = ...) -> None: ...

class ChartCoordinatesWithID(_message.Message):
    __slots__ = ["chart_id", "chart_name", "version"]
    CHART_ID_FIELD_NUMBER: _ClassVar[int]
    CHART_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    chart_id: str
    chart_name: str
    version: str
    def __init__(self, chart_id: _Optional[str] = ..., chart_name: _Optional[str] = ..., version: _Optional[str] = ...) -> None: ...

class ChartArtifact(_message.Message):
    __slots__ = ["location", "digest", "manifest_digest", "size_bytes"]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    DIGEST_FIELD_NUMBER: _ClassVar[int]
    MANIFEST_DIGEST_FIELD_NUMBER: _ClassVar[int]
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    location: str
    digest: str
    manifest_digest: str
    size_bytes: int
    def __init__(self, location: _Optional[str] = ..., digest: _Optional[str] = ..., manifest_digest: _Optional[str] = ..., size_bytes: _Optional[int] = ...) -> None: ...

class Chart(_message.Message):
    __slots__ = ["chart_id", "artifact", "chart_name", "version", "eligible", "registered_at", "required_upgrade_checkpoint", "templates", "values_snapshot", "provider_plan", "registered_by"]
    CHART_ID_FIELD_NUMBER: _ClassVar[int]
    ARTIFACT_FIELD_NUMBER: _ClassVar[int]
    CHART_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    ELIGIBLE_FIELD_NUMBER: _ClassVar[int]
    REGISTERED_AT_FIELD_NUMBER: _ClassVar[int]
    REQUIRED_UPGRADE_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    TEMPLATES_FIELD_NUMBER: _ClassVar[int]
    VALUES_SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    PROVIDER_PLAN_FIELD_NUMBER: _ClassVar[int]
    REGISTERED_BY_FIELD_NUMBER: _ClassVar[int]
    chart_id: str
    artifact: ChartArtifact
    chart_name: str
    version: str
    eligible: bool
    registered_at: _timestamp_pb2.Timestamp
    required_upgrade_checkpoint: bool
    templates: _containers.RepeatedCompositeFieldContainer[TemplateAssociation]
    values_snapshot: ChartValuesSnapshotInfo
    provider_plan: ProviderPlanRegistration
    registered_by: _identity_pb2.Identity
    def __init__(self, chart_id: _Optional[str] = ..., artifact: _Optional[_Union[ChartArtifact, _Mapping]] = ..., chart_name: _Optional[str] = ..., version: _Optional[str] = ..., eligible: bool = ..., registered_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., required_upgrade_checkpoint: bool = ..., templates: _Optional[_Iterable[_Union[TemplateAssociation, _Mapping]]] = ..., values_snapshot: _Optional[_Union[ChartValuesSnapshotInfo, _Mapping]] = ..., provider_plan: _Optional[_Union[ProviderPlanRegistration, _Mapping]] = ..., registered_by: _Optional[_Union[_identity_pb2.Identity, _Mapping]] = ...) -> None: ...

class TemplateName(_message.Message):
    __slots__ = ["common", "vendor"]
    COMMON_FIELD_NUMBER: _ClassVar[int]
    VENDOR_FIELD_NUMBER: _ClassVar[int]
    common: bool
    vendor: str
    def __init__(self, common: bool = ..., vendor: _Optional[str] = ...) -> None: ...

class TemplateAssociation(_message.Message):
    __slots__ = ["name", "version"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    name: TemplateName
    version: int
    def __init__(self, name: _Optional[_Union[TemplateName, _Mapping]] = ..., version: _Optional[int] = ...) -> None: ...

class ChartValuesSnapshotInfo(_message.Message):
    __slots__ = ["archive_digest", "content_digest", "published_by", "published_at"]
    ARCHIVE_DIGEST_FIELD_NUMBER: _ClassVar[int]
    CONTENT_DIGEST_FIELD_NUMBER: _ClassVar[int]
    PUBLISHED_BY_FIELD_NUMBER: _ClassVar[int]
    PUBLISHED_AT_FIELD_NUMBER: _ClassVar[int]
    archive_digest: str
    content_digest: str
    published_by: _identity_pb2.Identity
    published_at: _timestamp_pb2.Timestamp
    def __init__(self, archive_digest: _Optional[str] = ..., content_digest: _Optional[str] = ..., published_by: _Optional[_Union[_identity_pb2.Identity, _Mapping]] = ..., published_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ProviderPlanRegistration(_message.Message):
    __slots__ = ["destination", "status", "plan_reference", "diagnostic", "updated_at"]
    DESTINATION_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    PLAN_REFERENCE_FIELD_NUMBER: _ClassVar[int]
    DIAGNOSTIC_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    destination: str
    status: ProviderPlanStatus
    plan_reference: str
    diagnostic: str
    updated_at: _timestamp_pb2.Timestamp
    def __init__(self, destination: _Optional[str] = ..., status: _Optional[_Union[ProviderPlanStatus, str]] = ..., plan_reference: _Optional[str] = ..., diagnostic: _Optional[str] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class Template(_message.Message):
    __slots__ = ["name", "latest_version", "revision"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    LATEST_VERSION_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    name: TemplateName
    latest_version: int
    revision: int
    def __init__(self, name: _Optional[_Union[TemplateName, _Mapping]] = ..., latest_version: _Optional[int] = ..., revision: _Optional[int] = ...) -> None: ...

class TemplateVersion(_message.Message):
    __slots__ = ["name", "version", "latest", "revision", "content_digest", "uploaded_by", "uploaded_at", "charts", "source"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    LATEST_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    CONTENT_DIGEST_FIELD_NUMBER: _ClassVar[int]
    UPLOADED_BY_FIELD_NUMBER: _ClassVar[int]
    UPLOADED_AT_FIELD_NUMBER: _ClassVar[int]
    CHARTS_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    name: TemplateName
    version: int
    latest: bool
    revision: int
    content_digest: str
    uploaded_by: _identity_pb2.Identity
    uploaded_at: _timestamp_pb2.Timestamp
    charts: _containers.RepeatedCompositeFieldContainer[ChartCoordinatesWithID]
    source: str
    def __init__(self, name: _Optional[_Union[TemplateName, _Mapping]] = ..., version: _Optional[int] = ..., latest: bool = ..., revision: _Optional[int] = ..., content_digest: _Optional[str] = ..., uploaded_by: _Optional[_Union[_identity_pb2.Identity, _Mapping]] = ..., uploaded_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., charts: _Optional[_Iterable[_Union[ChartCoordinatesWithID, _Mapping]]] = ..., source: _Optional[str] = ...) -> None: ...

class TemplateUpload(_message.Message):
    __slots__ = ["name", "source"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    name: TemplateName
    source: str
    def __init__(self, name: _Optional[_Union[TemplateName, _Mapping]] = ..., source: _Optional[str] = ...) -> None: ...

class TemplateProvenance(_message.Message):
    __slots__ = ["name", "version", "revision"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    name: TemplateName
    version: int
    revision: int
    def __init__(self, name: _Optional[_Union[TemplateName, _Mapping]] = ..., version: _Optional[int] = ..., revision: _Optional[int] = ...) -> None: ...

class ValidationFailure(_message.Message):
    __slots__ = ["chart", "vendor", "template", "version", "cluster", "stage", "message"]
    CHART_FIELD_NUMBER: _ClassVar[int]
    VENDOR_FIELD_NUMBER: _ClassVar[int]
    TEMPLATE_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    STAGE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    chart: str
    vendor: str
    template: TemplateName
    version: int
    cluster: str
    stage: str
    message: str
    def __init__(self, chart: _Optional[str] = ..., vendor: _Optional[str] = ..., template: _Optional[_Union[TemplateName, _Mapping]] = ..., version: _Optional[int] = ..., cluster: _Optional[str] = ..., stage: _Optional[str] = ..., message: _Optional[str] = ...) -> None: ...

class ValuesEdit(_message.Message):
    __slots__ = ["path", "op", "value_yaml"]
    PATH_FIELD_NUMBER: _ClassVar[int]
    OP_FIELD_NUMBER: _ClassVar[int]
    VALUE_YAML_FIELD_NUMBER: _ClassVar[int]
    path: _containers.RepeatedScalarFieldContainer[str]
    op: ValuesEditOp
    value_yaml: str
    def __init__(self, path: _Optional[_Iterable[str]] = ..., op: _Optional[_Union[ValuesEditOp, str]] = ..., value_yaml: _Optional[str] = ...) -> None: ...

class DeploymentRevision(_message.Message):
    __slots__ = ["cluster_id", "revision", "previous_revision", "cause", "rollback_source_revision", "chart", "state", "lifecycle_message", "created_at", "updated_at", "values_yaml", "values_fingerprint", "created_by", "values_render", "submitted_values_yaml", "user_edits", "intent_fingerprint", "template_versions"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_REVISION_FIELD_NUMBER: _ClassVar[int]
    CAUSE_FIELD_NUMBER: _ClassVar[int]
    ROLLBACK_SOURCE_REVISION_FIELD_NUMBER: _ClassVar[int]
    CHART_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    LIFECYCLE_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    VALUES_YAML_FIELD_NUMBER: _ClassVar[int]
    VALUES_FINGERPRINT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    VALUES_RENDER_FIELD_NUMBER: _ClassVar[int]
    SUBMITTED_VALUES_YAML_FIELD_NUMBER: _ClassVar[int]
    USER_EDITS_FIELD_NUMBER: _ClassVar[int]
    INTENT_FINGERPRINT_FIELD_NUMBER: _ClassVar[int]
    TEMPLATE_VERSIONS_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    revision: int
    previous_revision: int
    cause: DeploymentRevisionCause
    rollback_source_revision: int
    chart: Chart
    state: DeploymentRevisionState
    lifecycle_message: str
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    values_yaml: str
    values_fingerprint: str
    created_by: _identity_pb2.Identity
    values_render: ValuesRenderStatus
    submitted_values_yaml: str
    user_edits: _containers.RepeatedCompositeFieldContainer[ValuesEdit]
    intent_fingerprint: str
    template_versions: _containers.RepeatedCompositeFieldContainer[TemplateProvenance]
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., revision: _Optional[int] = ..., previous_revision: _Optional[int] = ..., cause: _Optional[_Union[DeploymentRevisionCause, str]] = ..., rollback_source_revision: _Optional[int] = ..., chart: _Optional[_Union[Chart, _Mapping]] = ..., state: _Optional[_Union[DeploymentRevisionState, str]] = ..., lifecycle_message: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., values_yaml: _Optional[str] = ..., values_fingerprint: _Optional[str] = ..., created_by: _Optional[_Union[_identity_pb2.Identity, _Mapping]] = ..., values_render: _Optional[_Union[ValuesRenderStatus, _Mapping]] = ..., submitted_values_yaml: _Optional[str] = ..., user_edits: _Optional[_Iterable[_Union[ValuesEdit, _Mapping]]] = ..., intent_fingerprint: _Optional[str] = ..., template_versions: _Optional[_Iterable[_Union[TemplateProvenance, _Mapping]]] = ...) -> None: ...

class DeploymentRevisionSummary(_message.Message):
    __slots__ = ["cluster_id", "revision", "cause", "state", "chart", "created_at", "updated_at", "values_fingerprint", "created_by", "values_render"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    CAUSE_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    CHART_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    VALUES_FINGERPRINT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    VALUES_RENDER_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    revision: int
    cause: DeploymentRevisionCause
    state: DeploymentRevisionState
    chart: Chart
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    values_fingerprint: str
    created_by: _identity_pb2.Identity
    values_render: ValuesRenderStatus
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., revision: _Optional[int] = ..., cause: _Optional[_Union[DeploymentRevisionCause, str]] = ..., state: _Optional[_Union[DeploymentRevisionState, str]] = ..., chart: _Optional[_Union[Chart, _Mapping]] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., values_fingerprint: _Optional[str] = ..., created_by: _Optional[_Union[_identity_pb2.Identity, _Mapping]] = ..., values_render: _Optional[_Union[ValuesRenderStatus, _Mapping]] = ...) -> None: ...

class PhaseStatus(_message.Message):
    __slots__ = ["state", "result", "message", "started_at", "ended_at", "observed_at"]
    STATE_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    ENDED_AT_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    state: LifecycleState
    result: LifecycleResult
    message: str
    started_at: _timestamp_pb2.Timestamp
    ended_at: _timestamp_pb2.Timestamp
    observed_at: _timestamp_pb2.Timestamp
    def __init__(self, state: _Optional[_Union[LifecycleState, str]] = ..., result: _Optional[_Union[LifecycleResult, str]] = ..., message: _Optional[str] = ..., started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ended_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class LifecycleStatus(_message.Message):
    __slots__ = ["cluster_id", "agent_installation", "union_installation", "connectivity", "health", "values_render"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    AGENT_INSTALLATION_FIELD_NUMBER: _ClassVar[int]
    UNION_INSTALLATION_FIELD_NUMBER: _ClassVar[int]
    CONNECTIVITY_FIELD_NUMBER: _ClassVar[int]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    VALUES_RENDER_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    agent_installation: PhaseStatus
    union_installation: PhaseStatus
    connectivity: ClusterConnectivity
    health: ClusterHealth
    values_render: ValuesRenderStatus
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., agent_installation: _Optional[_Union[PhaseStatus, _Mapping]] = ..., union_installation: _Optional[_Union[PhaseStatus, _Mapping]] = ..., connectivity: _Optional[_Union[ClusterConnectivity, str]] = ..., health: _Optional[_Union[ClusterHealth, str]] = ..., values_render: _Optional[_Union[ValuesRenderStatus, _Mapping]] = ...) -> None: ...

class ValuesRenderStatus(_message.Message):
    __slots__ = ["state", "reason_code", "message", "chart_id", "started_at", "completed_at", "revision"]
    STATE_FIELD_NUMBER: _ClassVar[int]
    REASON_CODE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    CHART_ID_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    COMPLETED_AT_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    state: ValuesRenderState
    reason_code: str
    message: str
    chart_id: str
    started_at: _timestamp_pb2.Timestamp
    completed_at: _timestamp_pb2.Timestamp
    revision: int
    def __init__(self, state: _Optional[_Union[ValuesRenderState, str]] = ..., reason_code: _Optional[str] = ..., message: _Optional[str] = ..., chart_id: _Optional[str] = ..., started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., completed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., revision: _Optional[int] = ...) -> None: ...

class ValuesRenderDiagnosticReason(_message.Message):
    __slots__ = ["stage", "code", "resource_kind", "grpc_status_code", "error_class", "error_types", "dependency_error_code", "dependency_request_id"]
    STAGE_FIELD_NUMBER: _ClassVar[int]
    CODE_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_KIND_FIELD_NUMBER: _ClassVar[int]
    GRPC_STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    ERROR_CLASS_FIELD_NUMBER: _ClassVar[int]
    ERROR_TYPES_FIELD_NUMBER: _ClassVar[int]
    DEPENDENCY_ERROR_CODE_FIELD_NUMBER: _ClassVar[int]
    DEPENDENCY_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    stage: str
    code: str
    resource_kind: str
    grpc_status_code: str
    error_class: str
    error_types: _containers.RepeatedScalarFieldContainer[str]
    dependency_error_code: str
    dependency_request_id: str
    def __init__(self, stage: _Optional[str] = ..., code: _Optional[str] = ..., resource_kind: _Optional[str] = ..., grpc_status_code: _Optional[str] = ..., error_class: _Optional[str] = ..., error_types: _Optional[_Iterable[str]] = ..., dependency_error_code: _Optional[str] = ..., dependency_request_id: _Optional[str] = ...) -> None: ...

class ValuesRenderDiagnostics(_message.Message):
    __slots__ = ["attempt", "code", "reasons"]
    ATTEMPT_FIELD_NUMBER: _ClassVar[int]
    CODE_FIELD_NUMBER: _ClassVar[int]
    REASONS_FIELD_NUMBER: _ClassVar[int]
    attempt: int
    code: str
    reasons: _containers.RepeatedCompositeFieldContainer[ValuesRenderDiagnosticReason]
    def __init__(self, attempt: _Optional[int] = ..., code: _Optional[str] = ..., reasons: _Optional[_Iterable[_Union[ValuesRenderDiagnosticReason, _Mapping]]] = ...) -> None: ...
