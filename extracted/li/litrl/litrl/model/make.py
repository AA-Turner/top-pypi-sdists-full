from __future__ import annotations

from typing import TYPE_CHECKING, Any

from litrl.model.expert_iteration.model import ExpertIteration
from litrl.model.sac.masac import MaSac
from litrl.model.sac.model import Sac
from litrl.schema.config import ExpertIterationModelSchema, MaSacModelSchema, SacModelSchema

if TYPE_CHECKING:
    from litrl.model.base_module import LitRLModule
    from litrl.schema.config import ConfigSchema


def make_model(cfg: ConfigSchema[Any]) -> LitRLModule[Any]:
    match cfg.model:
        case SacModelSchema(cfg=sac_cfg):
            return Sac(sac_cfg, cfg.env)
        case MaSacModelSchema(cfg=masac_cfg):
            return MaSac(masac_cfg, cfg.env)
        case ExpertIterationModelSchema(cfg=expert_iteration_cfg):
            return ExpertIteration(expert_iteration_cfg, cfg.env)
