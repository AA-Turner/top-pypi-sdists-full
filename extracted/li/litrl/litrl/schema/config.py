from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Generic, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.dataclasses import dataclass as pydantic_dataclass

from litrl.env.typing import EnvType
from litrl.model.typing import ConfigModelId
from litrl.schema.env import EnvSchema
from litrl.schema.model import ExpertIterationConfigSchema, MultiagentConfigSchema, SacConfigSchema
from litrl.schema.trainer import TrainerSchema

if TYPE_CHECKING:
    from typing_extensions import Self


@pydantic_dataclass(frozen=True, config=ConfigDict(extra="forbid"))
class SacModelSchema(Generic[EnvType]):
    id: Literal[ConfigModelId.SAC]  # noqa: A003
    cfg: SacConfigSchema[EnvType]


@pydantic_dataclass(frozen=True, config=ConfigDict(extra="forbid"))
class MaSacModelSchema(Generic[EnvType]):
    id: Literal[ConfigModelId.MASAC]  # noqa: A003
    cfg: MultiagentConfigSchema[EnvType]


@pydantic_dataclass(frozen=True, config=ConfigDict(extra="forbid"))
class ExpertIterationModelSchema(Generic[EnvType]):
    id: Literal[ConfigModelId.EXPERT_ITERATION]  # noqa: A003
    cfg: ExpertIterationConfigSchema[EnvType]


# The `id` names the model and with it the schema that `cfg` is read with.
ModelSchema = Annotated[
    Union[SacModelSchema[EnvType], MaSacModelSchema[EnvType], ExpertIterationModelSchema[EnvType]],
    Field(discriminator="id"),
]


class ConfigSchema(BaseModel, Generic[EnvType]):
    model_config = ConfigDict(extra="forbid")

    env: EnvSchema
    model: ModelSchema[EnvType]
    trainer: TrainerSchema
    # MLflow tags of the run, next to its model and env. MLflow stores text: a number becomes its text.
    tags: dict[str, Annotated[str, Field(coerce_numbers_to_str=True)]]
    load_path: str | None

    @field_validator("tags")
    @classmethod
    def keep_run_tags(cls: type[Self], tags: dict[str, str]) -> dict[str, str]:
        """Refuse the tags that name the run's model and env: `load_path: latest` finds earlier runs by them."""
        for tag in ("model", "env"):
            if tag in tags:
                msg = f"Tag '{tag}' is set from {tag}.id and cannot be given in 'tags'"
                raise ValueError(msg)
        return tags

    @field_validator("load_path")
    @classmethod
    def ensure_exists(cls: type[Self], load_path: str | None = None) -> str | None:
        if not (load_path is None or load_path == "latest" or Path(load_path).exists()):
            msg: str = f"Path {load_path} does not exist"
            raise ValueError(msg)
        return load_path
