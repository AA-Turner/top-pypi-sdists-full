from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any

import imageio.v3 as iio
import numpy as np
import torch
import yaml
from huggingface_hub import CommitOperationAdd, HfApi, metadata_eval_result
from huggingface_hub.errors import HfHubHTTPError, RepositoryNotFoundError
from huggingface_hub.repocard import metadata_save
from loguru import logger
from pydantic import RootModel

from litrl._version import __version__
from litrl.env.env import video_stem

if TYPE_CHECKING:
    from litrl.schema.env import EnvSchema
    from litrl.schema.model import ModelConfigSchema

DEFAULT_MODEL_REPO = "c-gohlke/LitRL"
MODEL_REPO_TYPE = "model"
# The model repository holds models/<env>/<model>/v<hub version>/<run id>/<file of the run>,
# with a results file (run id: score) in each version folder.
MODELS_DIR = "models"
RESULTS_FILE = "results.yaml"
RUN_CHECKPOINT = "model.pt"
RUN_MODEL_CONFIG = "model_config.yaml"
RUN_ENV_CONFIG = "env_config.yaml"
RUN_VIDEO = "video.mp4"
RUN_GIF = "video.gif"
RUN_LOGS = "mlruns"
# What loading a model for inference reads of a checkpoint; the rest is the state of the training run.
PUBLISHED_KEYS = ("state_dict", "pytorch-lightning_version")
# How many times a run commits its files when other runs keep committing theirs in between.
COMMIT_ATTEMPTS = 5


def version_dir(env: str, model: str, hub_version: int) -> str:
    """Name the folder of the runs that one version of a model published on an env."""
    return f"{MODELS_DIR}/{env}/{model}/v{hub_version}"


@dataclass
class TrainingRun:
    """What a training run leaves behind to upload."""

    cfg: ModelConfigSchema[Any]
    env_cfg: EnvSchema
    run_id: str
    model_identifier: str
    hub_version: int
    log_dir: Path
    mp4_dir: Path | None


class RunUploader:
    """Gathers the files of a training run and commits them to the Hugging Face model repository."""

    def __init__(self, run: TrainingRun, *, upload_model: bool) -> None:
        self.run = run
        self.upload_model = upload_model
        self.model_operations: list[CommitOperationAdd] = []
        self.hf_api = HfApi(token=os.environ.get("HUGGINGFACE_TOKEN"))
        self.staging_dir: Path  # where the files to commit are written, for the time of an upload
        self.hf_version_dir = version_dir(run.env_cfg.id.value, run.model_identifier, run.hub_version)
        self.hf_model_run_dir = f"{self.hf_version_dir}/{run.run_id}"

    def ensure_repo(self, repo_id: str) -> None:
        """Create the model repository if it does not exist yet."""
        try:
            self.hf_api.repo_info(repo_id, repo_type=MODEL_REPO_TYPE)
        except RepositoryNotFoundError:
            self.hf_api.create_repo(repo_id, repo_type=MODEL_REPO_TYPE)

    def upload(self, best_model_path: str, best_model_score: float) -> None:
        with tempfile.TemporaryDirectory() as staging_dir:
            self.staging_dir = Path(staging_dir)
            self._upload(best_model_path, best_model_score)

    def _upload(self, best_model_path: str, best_model_score: float) -> None:
        if self.upload_model:
            repo_id = os.environ["HF_MODEL_REPO"]
            # The results file below is read from the repository, so it has to exist first.
            self.ensure_repo(repo_id)
            self.add_checkpoint(best_model_path)
            self.add_readme(best_model_score)
            self.add_config()
            self.add_env_config()
            self.add_video(best_model_path)
            self.commit_with_results(repo_id, best_model_score)
            # The logs are a commit of their own, made once the model they belong to is on the Hub.
            self.add_logs()

    def commit_with_results(self, repo_id: str, best_model_score: float) -> None:
        """Commit the files of the run with the results file as it is on the Hub at the time of the commit."""
        # Kept as the same objects over the attempts: the client uploads a large file once per operation.
        run_operations = list(self.model_operations)
        for attempt in range(1, COMMIT_ATTEMPTS + 1):
            self.model_operations = list(run_operations)
            parent_commit = self.hf_api.repo_info(repo_id, repo_type=MODEL_REPO_TYPE).sha
            self.add_model_results(best_model_score)
            try:
                self.hf_api.create_commit(
                    repo_id=repo_id,
                    repo_type=MODEL_REPO_TYPE,
                    operations=self.model_operations,
                    commit_message="Upload new model run",
                    parent_commit=parent_commit,
                )
            except HfHubHTTPError as error:
                # The Hub refuses a commit whose parent is not the head: another run committed its results meanwhile.
                if error.response.status_code != HTTPStatus.PRECONDITION_FAILED or attempt == COMMIT_ATTEMPTS:
                    raise
                logger.info(f"The model repository changed during the upload, reading its results again ({attempt})")
            else:
                return

    def add_logs(self) -> None:
        hf_log_path = f"{self.hf_model_run_dir}/{RUN_LOGS}"
        self.hf_api.upload_folder(
            repo_id=os.environ["HF_MODEL_REPO"],
            repo_type=MODEL_REPO_TYPE,
            path_in_repo=hf_log_path,
            folder_path=self.run.log_dir,
            # The checkpoints hold the state of the training run; the model is published by `add_checkpoint`.
            ignore_patterns="checkpoints/*",
            commit_message="Upload mlruns",
        )

    def _published_results(self, hf_results_path: str) -> dict[str, float] | None:
        """Read a results file of the model repository; None for a file that is empty or not there yet."""
        repo_id = os.environ["HF_MODEL_REPO"]
        if hf_results_path not in self.hf_api.list_repo_files(repo_id, repo_type=MODEL_REPO_TYPE):
            return None
        local_path = self.hf_api.hf_hub_download(repo_id=repo_id, repo_type=MODEL_REPO_TYPE, filename=hf_results_path)
        with Path(local_path).open() as file:
            return yaml.safe_load(file)  # type: ignore[no-any-return]

    def _add_results(self, results: dict[str, float], hf_results_path: str, local_name: str) -> None:
        local_path = self.staging_dir.joinpath(local_name)
        with local_path.open("w") as file:
            # Runs stay in upload order: on equal scores the one listed last is the best.
            yaml.dump(results, file, sort_keys=False)
        self.model_operations.append(
            CommitOperationAdd(path_in_repo=hf_results_path, path_or_fileobj=str(local_path)),
        )

    def add_model_results(self, best_model_score: float) -> None:
        """Add the score of this run to the scores of the runs that this version of the model published."""
        hf_model_results_path = f"{self.hf_version_dir}/{RESULTS_FILE}"
        results = self._published_results(hf_model_results_path)
        if results is None:
            results = {}
        results[self.run.run_id] = best_model_score
        self._add_results(results, hf_model_results_path, "model_results.yaml")

    def add_video(self, best_model_path: str) -> None:
        """Publish the best epoch's video under a fixed name, as the video that shows the run."""
        if self.run.mp4_dir is None:
            logger.error("mp4_dir is None")
            return
        best_metrics = Path(best_model_path).stem.split("__")  # ['val_reward=-51.24', 'epoch=1', 'step=3000']
        best_epoch = int(best_metrics[1].strip("epoch="))
        videos = sorted(self.run.mp4_dir.glob(f"{video_stem('*', best_epoch)}.mp4"))
        if len(videos) == 0:
            msg = f"No video of epoch {best_epoch} in {self.run.mp4_dir}"
            raise FileNotFoundError(msg)
        # A validation records several videos, one a pairing or one a game next to the epoch's own;
        # the first by name stands for the run.
        video = videos[0]
        gif = self.staging_dir.joinpath(RUN_GIF)
        fps = iio.immeta(video, plugin="FFMPEG")["fps"]
        frames = iio.imread(video, plugin="FFMPEG")
        # A gif times a frame in hundredths of a second: each frame ends at the nearest one to its end in the video.
        frame_ends = np.round(np.arange(len(frames) + 1) * 100 / fps)
        durations = (np.diff(frame_ends) * 10).tolist()
        iio.imwrite(gif, frames, plugin="pillow", duration=durations, loop=0)
        self.model_operations += [
            CommitOperationAdd(path_in_repo=f"{self.hf_model_run_dir}/{RUN_VIDEO}", path_or_fileobj=str(video)),
            CommitOperationAdd(path_in_repo=f"{self.hf_model_run_dir}/{RUN_GIF}", path_or_fileobj=str(gif)),
        ]

    def add_checkpoint(self, best_model_path: str) -> None:
        hf_checkpoint_path = f"{self.hf_model_run_dir}/{RUN_CHECKPOINT}"
        logger.info(f"best model path is {best_model_path}")
        # The checkpoint is this run's own; it holds the pickled config next to the weights.
        # Memory-mapped: only the published keys are read into memory, the replay buffer stays on disk.
        checkpoint = torch.load(best_model_path, map_location="cpu", weights_only=False, mmap=True)  # nosec B614
        published_path = self.staging_dir.joinpath(RUN_CHECKPOINT)
        torch.save({key: checkpoint[key] for key in PUBLISHED_KEYS}, published_path)
        self.model_operations.append(
            CommitOperationAdd(
                path_in_repo=hf_checkpoint_path,
                path_or_fileobj=str(published_path),
            ),
        )

    def add_config(self) -> None:
        hf_config_path = f"{self.hf_model_run_dir}/{RUN_MODEL_CONFIG}"
        temp_config_path = self.staging_dir.joinpath(RUN_MODEL_CONFIG)

        with temp_config_path.open(mode="w", encoding="utf-8") as file:
            # Plain data, so that reading it back needs no Python objects from the yaml loader.
            yaml.safe_dump(RootModel(self.run.cfg).model_dump(mode="json"), file)

        self.model_operations.append(
            CommitOperationAdd(
                path_in_repo=hf_config_path,
                path_or_fileobj=temp_config_path,
            ),
        )

    def add_env_config(self) -> None:
        temp_config_path = self.staging_dir.joinpath(RUN_ENV_CONFIG)
        with temp_config_path.open(mode="w", encoding="utf-8") as file:
            yaml.safe_dump(RootModel(self.run.env_cfg).model_dump(mode="json"), file)
        self.model_operations.append(
            CommitOperationAdd(
                path_in_repo=f"{self.hf_model_run_dir}/{RUN_ENV_CONFIG}",
                path_or_fileobj=temp_config_path,
            ),
        )

    def add_readme(self, best_model_score: float) -> None:
        hf_readme_path = f"{self.hf_model_run_dir}/README.md"
        temp_readme_path = self.staging_dir.joinpath("README.md")

        self.write_readme_metadata(readme_path=temp_readme_path, best_model_score=best_model_score)
        self.model_operations.append(
            CommitOperationAdd(
                path_in_repo=hf_readme_path,
                path_or_fileobj=temp_readme_path,
            ),
        )

    def write_readme_metadata(self, readme_path: Path, best_model_score: float) -> None:
        env_identifier = self.run.env_cfg.id.value
        metadata: dict[str, str | list[str] | dict[str, Any]] = metadata_eval_result(
            model_pretty_name=self.run.model_identifier,
            task_pretty_name="reinforcement-learning",
            task_id="reinforcement-learning",
            metrics_pretty_name="mean_reward",
            metrics_id="mean_reward",
            metrics_value=best_model_score,
            # A reinforcement learning card names the env where another task names its dataset.
            dataset_pretty_name=env_identifier,
            dataset_id=env_identifier,
        )
        metadata["tags"] = [
            "reinforcement-learning",
            env_identifier,
            "pytorch",
            "custom-implementation",
            "generic",
        ]
        metadata["run_info"] = {"litrl": {"version": __version__}}
        metadata_save(local_path=readme_path, data=metadata)
