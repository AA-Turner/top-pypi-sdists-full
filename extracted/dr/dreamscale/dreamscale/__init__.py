"""Dreamscale - fast serverless inference for your robots."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("dreamscale")
except PackageNotFoundError:  # Direct source import outside an installed environment.
    __version__ = "0+unknown"

from dreamscale import (
    agents,
    arx5,
    datasets,
    deployments,
    franka,
    libero,
    robot,
    so101,
    trainings,
    yam,
)
from dreamscale.errors import (
    AuthError,
    CreditsError,
    NoCapacityError,
    ObservationError,
)
from dreamscale.errors import (
    DreamscaleError as Error,
)
from dreamscale.live_monitor import LiveMonitor, list_live_robots
from dreamscale.policy import (
    ActionSmoothingMode,
    ActResult,
    AsyncPolicy,
    ChunkEvent,
    ClutchArbiter,
    DispatchEvent,
    LatencyStats,
    MergeEvent,
    Policy,
    PolicyStepResult,
    ProviderPreference,
    QueueMergeEvent,
    RecordResult,
    RegionPreference,
    RequestEvent,
    RunHooks,
    RunResult,
    RunStrategy,
    RunTimingSummary,
    SpeedPreference,
    StepContext,
    aconnect,
    arecord,
    connect,
    extract_step_data,
    record,
)
from dreamscale.recorder import (
    Episode,
    EpisodeSummary,
    Recorder,
    RecorderStats,
    RecorderSummary,
)
from dreamscale.robot import EncodedFrame
from dreamscale.teleop_helpers import AnchorClutch, OneEuroFilter

__all__ = [
    "Error",
    "EncodedFrame",
    "AuthError",
    "CreditsError",
    "NoCapacityError",
    "ObservationError",
    "Policy",
    "AsyncPolicy",
    "ActResult",
    "ActionSmoothingMode",
    "ChunkEvent",
    "DispatchEvent",
    "MergeEvent",
    "PolicyStepResult",
    "RunHooks",
    "RunResult",
    "RunStrategy",
    "RunTimingSummary",
    "LatencyStats",
    "RegionPreference",
    "ProviderPreference",
    "SpeedPreference",
    "QueueMergeEvent",
    "RequestEvent",
    "AnchorClutch",
    "ClutchArbiter",
    "Episode",
    "EpisodeSummary",
    "LiveMonitor",
    "OneEuroFilter",
    "RecordResult",
    "Recorder",
    "RecorderStats",
    "RecorderSummary",
    "StepContext",
    "aconnect",
    "agents",
    "arecord",
    "arx5",
    "connect",
    "datasets",
    "deployments",
    "extract_step_data",
    "franka",
    "libero",
    "list_live_robots",
    "record",
    "robot",
    "so101",
    "trainings",
    "yam",
    "__version__",
]
