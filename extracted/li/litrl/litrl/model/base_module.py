from abc import ABC
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Generic

import torch
from lightning import LightningModule
from lightning.pytorch.loggers import MLFlowLogger

from litrl.env.env import video_stem
from litrl.model.phase_timer import Phase, PhaseTimer
from litrl.schema.model import ModelConfigSchemaType

if TYPE_CHECKING:
    import numpy as np
    from lightning.pytorch.utilities.types import STEP_OUTPUT
    from torchrl.data.replay_buffers.replay_buffers import TensorDictReplayBuffer

    from litrl.env.env import Env
    from litrl.schema.env import EnvSchema

GENERATORS = "generators"  # checkpoint key of the states of the run's random streams
EPISODE = "episode"  # checkpoint key of the training env and its episode in progress
BUFFER_DIR = "buffer"  # directory of the replay buffer's entries, in the directory of the checkpoint


class LitRLModule(LightningModule, ABC, Generic[ModelConfigSchemaType]):
    # Runs are published to the folder of this version, and only runs of that folder are loaded.
    # Increment it when making a backwards-incompatible change.
    hub_version: ClassVar[int]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.buffer: "TensorDictReplayBuffer"
        self.obs: "torch.Tensor"
        self.cfg: "ModelConfigSchemaType"
        self.env_cfg: "EnvSchema"
        self.opponent_generators: "list[np.random.Generator]"  # streams of the opponents built from the config
        self.phase_timer = PhaseTimer()

    def _generators(self) -> "list[np.random.Generator]":
        """Return the numpy random streams of the run, in the order a checkpoint keeps their states."""
        envs: "tuple[Env[Any, Any], Env[Any, Any]]" = (self.env, self.val_env)  # type: ignore[assignment]  # each model builds its own
        return [generator for env in envs for generator in env.generators()] + self.opponent_generators

    def on_save_checkpoint(self, checkpoint: dict[str, Any]) -> None:
        """Save where the run's random streams are and the replay buffer's entries, so that a resumed run continues.

        The entries go to files next to the checkpoint: the checkpoint itself only holds how many there are.
        """
        super().on_save_checkpoint(checkpoint)
        checkpoint_dir = self.trainer.checkpoint_callback.dirpath  # type: ignore[union-attr]  # a ModelCheckpoint
        self.buffer.storage.save_filled(Path(checkpoint_dir, BUFFER_DIR))
        checkpoint[GENERATORS] = {
            "torch": torch.get_rng_state(),
            "numpy": [generator.bit_generator.state for generator in self._generators()],
        }

    def on_load_checkpoint(self, checkpoint: dict[str, Any]) -> None:
        """Take the replay buffer and the random streams back from a training checkpoint and the files next to it.

        A published checkpoint has no training loop's state: it only gives the weights.
        """
        super().on_load_checkpoint(checkpoint)
        if "loops" in checkpoint:
            # Lightning saves the buffer as the train dataloader, and only restores it into a run stopped mid-epoch.
            (buffer_state,) = checkpoint["loops"]["fit_loop"]["state_dict"]["combined_loader"]
            self.buffer.load_state_dict(buffer_state)
            checkpoint_dir = Path(self.trainer.ckpt_path).parent  # type: ignore[arg-type]  # set when resuming
            self.buffer.storage.load_filled(checkpoint_dir.joinpath(BUFFER_DIR))
            torch.set_rng_state(checkpoint[GENERATORS]["torch"])
            for generator, state in zip(self._generators(), checkpoint[GENERATORS]["numpy"], strict=True):
                generator.bit_generator.state = state

    def on_train_start(self) -> None:
        super().on_train_start()
        self.phase_timer.start_first_epoch()

    def on_train_batch_start(self, batch: Any, batch_idx: int) -> None:
        super().on_train_batch_start(batch, batch_idx)
        self.phase_timer.start(Phase.TRAINING, self.device)

    def on_train_batch_end(self, outputs: "STEP_OUTPUT", batch: Any, batch_idx: int) -> None:
        super().on_train_batch_end(outputs, batch, batch_idx)
        self.phase_timer.stop(self.device)

    def on_train_epoch_end(self) -> None:
        """Log the seconds of the epoch and of each of its phases; the rest is sampling, logging and checkpoints."""
        super().on_train_epoch_end()
        for name, seconds in self.phase_timer.end_epoch().items():
            self.log(name, seconds, batch_size=1)

    def on_validation_epoch_start(self) -> None:
        super().on_validation_epoch_start()
        if not self.trainer.sanity_checking:
            self.phase_timer.start(Phase.VALIDATION, self.device)

    def on_validation_epoch_end(self) -> None:
        """Log the epoch's validation videos to the MLflow run."""
        super().on_validation_epoch_end()
        if self.trainer.sanity_checking:
            return
        if isinstance(self.logger, MLFlowLogger):
            val_env: Env[Any, Any] = self.val_env  # type: ignore[assignment]  # each model builds its own
            if val_env.recording:
                # The last episode's video is otherwise only written at the next reset.
                val_env.stop_recording()
            for video in sorted(val_env.video_folder.glob(f"{video_stem('*', self.current_epoch)}.mp4")):
                self.logger.experiment.log_artifact(self.logger.run_id, str(video), artifact_path="videos")
        self.phase_timer.stop(self.device)
