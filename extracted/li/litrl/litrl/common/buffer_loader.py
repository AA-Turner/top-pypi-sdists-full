from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator

if TYPE_CHECKING:
    from tensordict import TensorDictBase
    from torchrl.data.replay_buffers.replay_buffers import TensorDictReplayBuffer


class BufferLoader:
    """Train dataloader that samples batches from a replay buffer without end.

    It has no length, so an epoch is the trainer's `limit_train_batches` steps however many entries the buffer holds.
    """

    def __init__(self, buffer: TensorDictReplayBuffer) -> None:
        self.buffer = buffer

    def __iter__(self) -> Iterator[TensorDictBase]:
        return iter(self.buffer)  # type: ignore[no-any-return]  # torchrl is untyped

    def state_dict(self) -> dict[str, Any]:
        """Lightning saves the state of the train dataloader in the checkpoint."""
        return self.buffer.state_dict()  # type: ignore[no-any-return]

    def load_state_dict(self, state_dict: dict[str, Any]) -> None:
        self.buffer.load_state_dict(state_dict)
