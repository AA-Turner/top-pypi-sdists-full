from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

from lightning.pytorch.callbacks import ModelCheckpoint
from lightning.pytorch.loggers import MLFlowLogger
from loguru import logger

from litrl.common.hub_upload import RunUploader, TrainingRun

if TYPE_CHECKING:
    from lightning import Trainer

    from litrl.model.base_module import LitRLModule
    from litrl.schema.callback import CheckpointMode, Metric


class HuggingfaceCallback(ModelCheckpoint):
    def __init__(
        self,
        mode: CheckpointMode,
        monitor: Metric,
        local_path: Path | None = None,
        *,
        upload_model: bool = True,
    ) -> None:
        super().__init__(
            mode=mode.value,
            monitor=monitor.value,
            dirpath=local_path,
            # Lightning fills the {name} fields from the logged metrics.
            filename="{" + monitor.value + ":.2f}__{epoch}__{step}",
        )
        self.upload_model = upload_model and self._repo_is_configured("HF_MODEL_REPO")
        self.uploader: RunUploader
        self.fit_ended = False

    @staticmethod
    def _repo_is_configured(env_var: str) -> bool:
        """Tell whether the repository to upload to is known, so training can go on without uploads if not."""
        if os.environ.get(env_var):
            return True
        logger.warning(f"{env_var} is not set, skipping the upload to that huggingface repository")
        return False

    def get_run_id(self, trainer: Trainer) -> str:
        if isinstance(trainer.logger, MLFlowLogger):
            if trainer.logger.run_id is None:
                msg = "MLFlowLogger has no run_id"
                raise ValueError(msg)
            return trainer.logger.run_id
        return str(uuid.uuid4())

    def on_fit_start(self, trainer: Trainer, pl_module: LitRLModule[Any]) -> None:  # type: ignore[override]
        if trainer.logger is None or trainer.logger.save_dir is None:
            msg = "trainer.logger.save_dir is None"
            raise ValueError(msg)
        super().on_fit_start(trainer=trainer, pl_module=pl_module)
        run_id = self.get_run_id(trainer)
        mp4_dir: Path | None
        try:
            mp4_dir = Path(pl_module.val_env.video_folder)  # type: ignore[union-attr,arg-type]
        except AttributeError:
            mp4_dir = None

        self.uploader = RunUploader(
            TrainingRun(
                cfg=pl_module.cfg,
                env_cfg=pl_module.env_cfg,
                run_id=run_id,
                model_identifier=pl_module.__class__.__name__,
                hub_version=pl_module.hub_version,
                # An MLflow logger's name is the experiment id and its version the run id.
                log_dir=Path(trainer.logger.save_dir, str(trainer.logger.name), str(trainer.logger.version)),
                mp4_dir=mp4_dir,
            ),
            upload_model=self.upload_model,
        )

    def on_train_epoch_end(self, trainer: Trainer, pl_module: LitRLModule[Any]) -> None:  # type: ignore[override]
        """Save the epoch if it is the best; one whose validation did not log the monitored metric is no candidate."""
        if self.monitor in trainer.callback_metrics:
            super().on_train_epoch_end(trainer, pl_module)

    def load_state_dict(self, state_dict: dict[str, Any]) -> None:
        """Restore the best score of the run a checkpoint comes from, so that a resumed run has to beat it."""
        super().load_state_dict(state_dict)
        self.best_model_score = state_dict["best_model_score"]
        self.kth_best_model_path = state_dict["kth_best_model_path"]
        self.kth_value = state_dict["kth_value"]
        self.best_k_models = state_dict["best_k_models"]

    def _upload_own_best(self) -> None:
        """Upload the best checkpoint if this run saved it; a resumed run starts with the one it continues."""
        if self.best_model_score is None:
            logger.debug(f"No model to upload: {self.best_model_score}")
            return
        if Path(self.best_model_path).parent != Path(str(self.dirpath)):
            logger.info(f"Nothing to upload: no epoch beat the score {self.best_model_score} of the resumed checkpoint")
            return
        self.uploader.upload(self.best_model_path, float(self.best_model_score))

    def on_exception(  # type: ignore[override]
        self,
        trainer: Trainer,
        pl_module: LitRLModule[Any],
        exception: BaseException,
    ) -> None:
        super().on_exception(trainer, pl_module, exception)
        # A fit that has ended did its upload; an exception from then on is not a reason for another one.
        if self.fit_ended:
            return
        # Lightning marks the runs as failed after this hook; the logs are uploaded with the status the run has by then.
        for run_logger in trainer.loggers:
            run_logger.finalize("failed")
        self._upload_own_best()

    def on_fit_end(self, trainer: Trainer, pl_module: LitRLModule[Any]) -> None:  # type: ignore[override]
        super().on_fit_end(trainer, pl_module)
        self.fit_ended = True
        # Lightning ends the runs after this hook; the logs are uploaded with the status the run has by then.
        for run_logger in trainer.loggers:
            run_logger.finalize("success")
        self._upload_own_best()
