"""Explicit, immutable output policy shared by embedded and standalone proxies."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ArtifactsConfig:
    root: Path
    model_calls_retain: str = "errors"
    trajectory_enabled: bool = True
    trajectory_builder: str = "sft_segment"
    summary_as_cot: bool = False
    native_history: bool = False

    def validate(self):
        if not self.root.is_absolute():
            raise ValueError("artifacts.root must be an absolute path")
        if self.model_calls_retain not in {"errors", "all"}:
            raise ValueError("model_calls.retain must be errors or all")
        if type(self.native_history) is not bool:
            raise ValueError("native_history must be a boolean")
        if type(self.trajectory_enabled) is not bool:
            raise ValueError("trajectory.enabled must be a boolean")
        if self.trajectory_builder != "sft_segment":
            raise ValueError("trajectory.builder must be sft_segment")
        if type(self.summary_as_cot) is not bool:
            raise ValueError("trajectory.summary_as_cot must be a boolean")
