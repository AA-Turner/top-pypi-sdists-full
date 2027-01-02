"""Contracts: the registry of every shared record, the vocabularies their fields use, the
product-analytics event and surface catalogs, the client-message vocabulary, the pin kinds and the trainer keys."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel

from .analytics import EventCatalog, SurfaceCatalog
from .client_messages import (
    Action,
    AnswerReasonState,
    Audience,
    ClientMessageList,
    ClientMessageOut,
    ClientRefusalBody,
    MessageCode,
    NoticeDelivery,
    NoticeState,
    Severity,
)
from .compute import (
    EnrollIn,
    EnrollmentTokenRenewed,
    EnrollmentTokenStatus,
    EnrollOut,
    IdleScanAck,
    IdleScanIn,
    MachineList,
    MachineReportAck,
    MachineReportIn,
    MachineUninstalledAck,
    MachineUninstalledIn,
    QueueReportAck,
    QueueReportIn,
)
from .pane_api import PaneApi
from .pins import Pins
from .records import (
    Agent,
    Alert,
    AnchorLevel,
    ArtifactStatus,
    Checkpoint,
    Cluster,
    Command,
    CommandAnswer,
    CommandAsk,
    CommandClaim,
    CommandData,
    CommandKind,
    CommandState,
    Computer,
    Data,
    Decision,
    DisplayText,
    EditActorKind,
    EditCounts,
    EditOp,
    EditPhase,
    EditState,
    EditTarget,
    Experiment,
    File,
    FileDisk,
    FileStorage,
    Gpu,
    Integration,
    Job,
    LineageEntityType,
    LineageRelation,
    Machine,
    Member,
    Message,
    Metric,
    MetricPoint,
    MoveSeriesArgs,
    Note,
    Pane,
    Paper,
    ParentRelation,
    Plan,
    Project,
    ProjectKind,
    Record,
    Relation,
    RenameArgs,
    RevertArgs,
    Run,
    RunCounts,
    RunEdit,
    RunStatus,
    RunType,
    ScaleArgs,
    Session,
    SetConfigArgs,
    SetDisplayArgs,
    SetPassMarkArgs,
    ShiftStepArgs,
    ShiftTimeArgs,
    Summary,
    Team,
    Thread,
    TimelineEvent,
    View,
    WatchArgs,
)
from .records.experiment import ExperimentStatus, ParentVia
from .records.file.wire import Artifact
from .records.metric import ValueSource
from .records.samples import Sample
from .settings import RetiredSettingKey, SetBy, SettingKey
from .trainer_metrics import TrainerMetrics
from .transcript_switch import SwitchedBy, TranscriptState


@dataclass(frozen=True)
class Contracts:
    """What codegen turns into every client's types, in the order it writes them."""

    #: The domain concepts, one class each: what a field is called, how it is drawn, who may see it, where it is kept.
    records: tuple[type[Record], ...]
    #: The models the SDK and `packages/core` get as classes. A record grows with the server, so it is not one of
    #: these unless a client builds or reads it whole.
    client_models: tuple[type[BaseModel], ...]
    #: Plain models a record's field holds (`Run.counts`); written before the models.
    nested: tuple[type[BaseModel], ...]
    #: The closed vocabularies, written first.
    enums: tuple[type[Enum], ...]
    #: Every product-analytics event; each runtime's `Event` enum is drawn from it.
    events: EventCatalog
    #: Every `surface` an event may carry; each runtime's `ProductSurface` enum is drawn from it.
    surfaces: SurfaceCatalog
    #: What the server tells a client (client_messages/), enums first: its own generated files,
    #: so the stdlib-only tap and hooks get a copy.
    messages: tuple[type, ...] = ()
    #: Whether sessions upload as transcripts, and who turned them off (transcript_switch/).
    transcript_switch: tuple[type[Enum], ...] = ()
    #: The settings file's keys and writers (settings/).
    settings: tuple[type[Enum], ...] = ()
    #: What a pane's code may call and its caps (pane_api/).
    pane_api: PaneApi | None = None
    #: What a project's Pinned area can hold (pins/).
    pins: Pins | None = None
    #: Which curve is each RL trainer's reward, and its look-alikes (trainer_metrics/).
    trainer_metrics: TrainerMetrics | None = None
    #: What probe-node sends and reads (compute/): its Go structs are compared with records.schema.json.
    machine_models: tuple[type[BaseModel], ...] = ()


CONTRACTS = Contracts(
    records=(
        # Work.
        Project, Experiment, Run, Relation,
        # Results.
        Metric, MetricPoint, Sample, TimelineEvent,
        # Files.
        File, Checkpoint, Data,
        # Agents.
        Session, Message, Computer, Agent,
        # Knowledge.
        Note, Plan, Decision, Thread, Paper, Summary, Pane,
        # Compute.
        Machine, Gpu, Cluster, Job,
        # What happened to any of them.
        Alert,
        # Team.
        Team, Member, Integration, View,
        # What a run is asked and what was changed on it.
        RunEdit, Command,
    ),
    client_models=(Artifact, RunEdit, Command),
    # An edit's target, counts and each op's arguments (records/edit/edit.py; HideArgs has no fields); a command's
    # arguments, ask, claim and answer bodies and its live notice (records/command/command.py; CancelArgs and RetryArgs
    # have no fields).
    nested=(
        RunCounts,
        EditTarget,
        EditCounts,
        ShiftStepArgs,
        ShiftTimeArgs,
        ScaleArgs,
        RenameArgs,
        MoveSeriesArgs,
        SetConfigArgs,
        SetPassMarkArgs,
        DisplayText,
        SetDisplayArgs,
        RevertArgs,
        WatchArgs,
        CommandAsk,
        CommandClaim,
        CommandAnswer,
        CommandData,
    ),
    enums=(
        RunStatus,
        RunType,
        ParentRelation,
        ProjectKind,
        ArtifactStatus,
        FileDisk,
        FileStorage,
        AnchorLevel,
        LineageEntityType,
        LineageRelation,
        EditOp,
        EditState,
        EditPhase,
        EditActorKind,
        CommandKind,
        CommandState,
        ExperimentStatus,
        ParentVia,
        ValueSource,
    ),
    events=EventCatalog.load(),
    surfaces=SurfaceCatalog.load(),
    messages=(
        Severity, Action, Audience, MessageCode, NoticeDelivery, NoticeState, AnswerReasonState, ClientMessageOut, ClientRefusalBody,
        ClientMessageList,
    ),
    transcript_switch=(TranscriptState, SwitchedBy),
    settings=(SettingKey, RetiredSettingKey, SetBy),
    pane_api=PaneApi.load(),
    pins=Pins.load(),
    trainer_metrics=TrainerMetrics.load(),
    machine_models=(
        EnrollIn,
        EnrollOut,
        EnrollmentTokenStatus,
        EnrollmentTokenRenewed,
        MachineReportIn,
        MachineReportAck,
        IdleScanIn,
        IdleScanAck,
        MachineUninstalledIn,
        MachineUninstalledAck,
        QueueReportIn,
        QueueReportAck,
        MachineList,
    ),
)
