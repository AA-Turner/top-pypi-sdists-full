from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from ._names import (
    GPU_TYPE_MODELS,
    ROUTER,
    SLUG_FORMS,
    GpuCount,
    GpuModel,
    ProviderPath,
    Sort,
)

_GPUS = {**GPU_TYPE_MODELS, **{model.value: model for model in GpuModel}}
_SLUG = re.compile(
    r"(?P<provider>[^/:]+)"
    r"(?:/(?:"
    rf"(?:(?P<count>[1-8])x)?(?P<gpu>{'|'.join(_GPUS)})"
    r"|(?P<vcpu>n|[1-9][0-9]*)x(?P<memory_gib>n|(?:0|[1-9][0-9]*)(?:\.[0-9]*[1-9])?)"
    r"))?"
    rf"(?::(?P<sort>{'|'.join(Sort)}))?"
)


class Machine(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: ProviderPath = ROUTER
    sort: Sort | None = None

    def _size(self) -> str:
        return ""

    def __str__(self) -> str:
        sort = "" if self.sort is None else f":{self.sort}"
        return f"{self.provider}{self._size()}{sort}"


class DefaultMachine(Machine):
    pass


class CpuMachine(Machine):
    vcpu: Annotated[StrictInt, Field(gt=0)] | Literal["any"]
    memory_gib: Annotated[float, Field(gt=0, multiple_of=1 / 1024)] | Literal["any"]

    def _size(self) -> str:
        vcpu, memory = (
            "n" if amount == "any" else str(amount).removesuffix(".0")
            for amount in (self.vcpu, self.memory_gib)
        )
        return f"/{vcpu}x{memory}"


class GpuMachine(Machine):
    gpu: GpuModel
    count: GpuCount = 1

    def _size(self) -> str:
        return f"/{self.gpu}" if self.count == 1 else f"/{self.count}x{self.gpu}"


def parse_machine(slug: str) -> Machine:
    found = _SLUG.fullmatch(slug)
    if found is None:
        raise ValueError(f"{slug} is not {SLUG_FORMS}")
    where: dict[str, Any] = {"provider": found["provider"], "sort": found["sort"]}
    if found["gpu"]:
        count: Any = int(found["count"] or 1)
        return GpuMachine(gpu=_GPUS[found["gpu"]], count=count, **where)
    if found["vcpu"]:
        return CpuMachine(
            vcpu="any" if found["vcpu"] == "n" else int(found["vcpu"]),
            memory_gib="any"
            if found["memory_gib"] == "n"
            else float(found["memory_gib"]),
            **where,
        )
    return DefaultMachine(**where)
