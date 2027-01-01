import torch
from tensordict import TensorClass


class Experience(TensorClass):
    obs: torch.Tensor
    visits: torch.Tensor
    root_value: torch.Tensor
