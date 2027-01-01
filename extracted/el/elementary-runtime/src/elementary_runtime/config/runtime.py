from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any, Literal, Self

import yaml
from pydantic import AfterValidator, Field, ValidationError

from elementary_runtime.common.validators import require_unique_attr
from elementary_runtime.config.base import ConfigModel
from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.config.env import expand_env
from elementary_runtime.config.errors import ConfigError
from elementary_runtime.config.sections import (
    CloudConfig,
    ConcurrencyConfig,
    InstanceConfig,
    LimitsConfig,
)


class RuntimeConfig(ConfigModel):
    version: Literal[1]
    cloud: CloudConfig
    instance: InstanceConfig = Field(default_factory=InstanceConfig)
    limits: LimitsConfig = Field(default_factory=LimitsConfig)
    concurrency: ConcurrencyConfig = Field(default_factory=ConcurrencyConfig)
    connections: Annotated[
        list[WarehouseConnection],
        Field(min_length=1),
        AfterValidator(require_unique_attr("warehouse_connection_id")),
    ]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        try:
            return cls.model_validate(data)
        except ValidationError as exc:
            raise ConfigError(str(exc)) from exc

    @classmethod
    def from_yaml(cls, path: str | Path) -> Self:
        config_path = Path(path)
        try:
            raw = config_path.read_text(encoding="utf-8")
        except OSError:
            raise ConfigError(
                f"unable to read configuration file {config_path}"
            ) from None
        try:
            loaded = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            raise ConfigError(
                f"invalid YAML in configuration file {config_path}: {exc}"
            ) from exc
        if loaded is None:
            loaded = {}
        if not isinstance(loaded, dict):
            raise ConfigError("configuration root must be a mapping")
        return cls.from_dict(expand_env(loaded))
