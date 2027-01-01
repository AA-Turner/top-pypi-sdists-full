from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from huggingface_hub import HfApi

from litrl.common.hub_upload import (
    DEFAULT_MODEL_REPO,
    RESULTS_FILE,
    RUN_CHECKPOINT,
    RUN_ENV_CONFIG,
    RUN_MODEL_CONFIG,
    version_dir,
)
from litrl.model.expert_iteration.model import ExpertIteration
from litrl.model.sac.masac import MaSac
from litrl.model.sac.model import Sac
from litrl.model.typing import ModelId
from litrl.schema.env import EnvSchema
from litrl.schema.model import ExpertIterationConfigSchema, ModelConfigSchema, MultiagentConfigSchema, SacConfigSchema

if TYPE_CHECKING:
    from litrl.env.typing import GymId, PettingZooId
    from litrl.model.base_module import LitRLModule

MODELS: dict[ModelId, type[LitRLModule[Any]]] = {
    ModelId.EXPERT_ITERATION: ExpertIteration,
    ModelId.SAC: Sac,
    ModelId.MASAC: MaSac,
}
SCHEMAS: dict[ModelId, type[ModelConfigSchema[Any]]] = {
    ModelId.EXPERT_ITERATION: ExpertIterationConfigSchema,
    ModelId.SAC: SacConfigSchema,
    ModelId.MASAC: MultiagentConfigSchema,
}


def load_model_config(path: Path, model: ModelId) -> ModelConfigSchema[Any]:
    """Read a `model_config.yaml` that the Hugging Face callback wrote for a run of `model`."""
    with path.open("r") as file:
        return SCHEMAS[model](**yaml.safe_load(file))


def load_env_config(path: Path) -> EnvSchema:
    """Read an `env_config.yaml` written by the Hugging Face callback."""
    with path.open("r") as file:
        return EnvSchema(**yaml.safe_load(file))


def _download(filename: str) -> Path:
    api = HfApi(token=os.environ.get("HUGGINGFACE_TOKEN"))  # the default model repo is public; a token is optional
    return Path(api.hf_hub_download(os.environ.get("HF_MODEL_REPO", DEFAULT_MODEL_REPO), filename=filename))


def published_dir(env: PettingZooId | GymId, model: ModelId) -> str:
    """Name the folder of the published runs of `model` on `env` that this code can load."""
    return version_dir(env.value, model.value, MODELS[model].hub_version)


class NoPublishedRunError(Exception):
    """A results file of the model repo lists no run."""


def published_scores(env: PettingZooId | GymId, model: ModelId) -> dict[str, float]:
    """Map the published runs of `model` on `env` that this code can load to their scores, in upload order."""
    results_path = f"{published_dir(env, model)}/{RESULTS_FILE}"
    with _download(results_path).open() as file:
        results: dict[str, float] | None = yaml.safe_load(file)
    if not results:
        raise NoPublishedRunError(results_path)
    return results


def best_run_id(env: PettingZooId | GymId, model: ModelId) -> str:
    """Name the run with the best score among those this code can load; of equal scores, the newest run."""
    results = published_scores(env, model)
    # The results list runs in upload order, and `max` keeps the first of equal scores.
    return max(reversed(results), key=lambda run_id: results[run_id])


def load(
    env: PettingZooId | GymId,
    model: ModelId,
    run_id: str,
) -> Any:
    """Build a published model from its configs and load its checkpoint."""
    run_dir = f"{published_dir(env, model)}/{run_id}"
    model_path = _download(f"{run_dir}/{RUN_CHECKPOINT}")
    cfg = load_model_config(_download(f"{run_dir}/{RUN_MODEL_CONFIG}"), model)
    env_cfg = load_env_config(_download(f"{run_dir}/{RUN_ENV_CONFIG}"))
    # The checkpoint comes from our own model repo and holds the pickled config next to the weights.
    return MODELS[model].load_from_checkpoint(model_path, cfg=cfg, env_cfg=env_cfg, weights_only=False)  # nosec B614
