from enum import Enum


class ModelId(Enum):
    """A model, by the name of its folder in the model repository."""

    EXPERT_ITERATION = "ExpertIteration"
    SAC = "Sac"
    MASAC = "MaSac"


class ConfigModelId(str, Enum):
    """A model, by its `model.id` in a config."""

    SAC = "sac"
    MASAC = "masac"
    EXPERT_ITERATION = "expert_iteration"
