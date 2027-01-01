from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import TYPE_CHECKING

import mlflow
import yaml

if TYPE_CHECKING:
    import pandas as pd
from loguru import logger

# The experiment of the store that `copy_run_to_store` writes; MLflow gives this id to its `Default` experiment.
DEFAULT_EXPERIMENT_ID = "0"


def get_load_path(tags: dict[str, str], load: str | None) -> Path | None:
    if load is None:
        return None
    if load != "latest":
        return Path(load)
    return get_latest_path(tags)


def get_latest_path(tags: dict[str, str]) -> Path:
    """Find the checkpoint to resume among earlier runs with the same tags and a checkpoint.

    The run that ended last comes first. Runs with no end time, killed or still training, come after all ended ones,
    the one started last first.
    """
    filter_string = " AND ".join(f"tags.{key} = '{value}'" for key, value in tags.items())
    runs: pd.DataFrame = mlflow.search_runs(
        search_all_experiments=True,
        filter_string=filter_string,
        order_by=["attributes.end_time DESC"],
    )
    tracking_dir = Path(mlflow.get_tracking_uri())
    for _, run in runs.iterrows():
        # A resumed run that did not beat the score it started from has saved no checkpoint.
        load_path = get_load_path_from_dir(tracking_dir.joinpath(run["experiment_id"], run["run_id"], "checkpoints"))
        if load_path is not None:
            logger.info(f"Resuming from run {run['run_id']}, checkpoint {load_path}")
            return load_path
    msg = (
        f"load_path=latest found no run to resume in {tracking_dir}: "
        f"{len(runs)} runs match `{filter_string}` and none of them has a checkpoint"
    )
    raise FileNotFoundError(msg)


def get_load_path_from_dir(checkpoint_dir: Path) -> Path | None:
    if not checkpoint_dir.exists():
        return None
    checkpoint_files = list(checkpoint_dir.glob("*.ckpt"))
    if len(checkpoint_files) == 0:
        return None
    if len(checkpoint_files) > 1:
        logger.warning("More than one checkpoint found")
    load_path = checkpoint_files[0]
    if not load_path.exists():
        logger.warning(f"Checkpoint file {load_path} does not exist")
        return None
    logger.debug(f"checkpoint to use at {load_path}")
    return load_path


def copy_run_to_store(run_path: Path, store_path: Path, run_id: str) -> None:
    """Copy the files of a run into the file store at `store_path`, where `mlflow ui` lists it with its artifacts."""
    experiment_path = store_path.joinpath(DEFAULT_EXPERIMENT_ID)
    local_run_path = experiment_path.joinpath(run_id)
    if local_run_path.exists():
        logger.warning(f"File {local_run_path} already there")
    else:
        shutil.copytree(src=run_path, dst=local_run_path)

    # A run's meta.yaml holds the experiment and the artifact location of the store it was trained in.
    run_meta_path = local_run_path.joinpath("meta.yaml")
    with run_meta_path.open() as f:
        run_metadata = yaml.safe_load(f)
    run_metadata["experiment_id"] = DEFAULT_EXPERIMENT_ID
    run_metadata["artifact_uri"] = local_run_path.joinpath("artifacts").absolute().as_uri()
    with run_meta_path.open("w") as f:
        yaml.dump(run_metadata, f, default_flow_style=False)

    experiment_meta_path = experiment_path.joinpath("meta.yaml")
    if not experiment_meta_path.exists():
        now_ms = int(time.time() * 1000)
        experiment_metadata = {
            "artifact_location": experiment_path.absolute().as_uri(),
            "creation_time": now_ms,
            "experiment_id": DEFAULT_EXPERIMENT_ID,
            "last_update_time": now_ms,
            "lifecycle_stage": "active",
            "name": "Default",
        }
        with experiment_meta_path.open("w") as f:
            yaml.dump(experiment_metadata, f, default_flow_style=False)
