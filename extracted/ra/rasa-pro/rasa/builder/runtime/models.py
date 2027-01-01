"""What the runtime client returns."""

from datetime import datetime
from typing import Optional, Tuple

from pydantic import BaseModel, ConfigDict


class LeaseSummary(BaseModel):
    """A lease on a deployment, as the model service lists it."""

    model_config = ConfigDict(frozen=True)

    holder: str
    expires_at: datetime


class DeploymentSummary(BaseModel):
    """One deployment as the model service lists it."""

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    status: str
    returncode: Optional[int] = None
    url: Optional[str] = None
    agent: Optional[str] = None
    commit: Optional[str] = None
    kind: Optional[str] = None
    project: Optional[str] = None
    leases: Tuple[LeaseSummary, ...] = ()


class RuntimeStatus(BaseModel):
    """What a running agent reports about itself."""

    model_config = ConfigDict(frozen=True)

    engine_version: Optional[str] = None
    model_id: Optional[str] = None
    commit: Optional[str] = None


class CopilotTrainingRequest(BaseModel):
    """A Copilot training the model service deploys when it finishes."""

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    assistant_id: str
    agent: str
    commit: str
    lease_holder: Optional[str] = None
    project_zip: bytes


class TrainingStarted(BaseModel):
    """What the model service answers when it accepts a training."""

    model_config = ConfigDict(frozen=True)

    training_id: str
    model_name: Optional[str] = None


class DeploymentLease(BaseModel):
    """A holder's lease on a Copilot deployment, as the model service grants it."""

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    holder: str
    acquired_at: datetime
    expires_at: datetime
