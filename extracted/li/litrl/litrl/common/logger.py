from __future__ import annotations

from typing import TYPE_CHECKING, Any

from lightning.pytorch.loggers import MLFlowLogger

if TYPE_CHECKING:
    from pathlib import Path


class LitRLLogger(MLFlowLogger):
    def __init__(
        self,
        save_dir: str | Path,
        tags: dict[str, Any] | None = None,
    ) -> None:
        if "://" in str(save_dir) or str(save_dir).startswith("file:"):
            msg = f"save_dir is the path of the local directory of the MLflow store, not a URI: {save_dir}"
            raise ValueError(msg)
        if str(save_dir).startswith("~"):
            msg = f"save_dir starts with a ~ that is not expanded, which MLflow takes for a directory name: {save_dir}"
            raise ValueError(msg)
        super().__init__(
            experiment_name="Default",  # MLflow's own experiment, where runs and their artifacts share a folder
            tracking_uri=str(save_dir),
            save_dir=str(save_dir),
            tags=tags,
        )
        self._save_dir = str(save_dir)

    @property
    def save_dir(self) -> str:
        return self._save_dir
