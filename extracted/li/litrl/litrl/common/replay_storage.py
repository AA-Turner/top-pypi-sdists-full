import shutil
from pathlib import Path
from typing import Any

import torch
from tensordict import TensorDict, TensorDictBase
from torchrl.data import LazyMemmapStorage

STACKS = ("obs", "next_obs")  # the keys of a transition that hold stacked frames
FRAME = "frame"
TRANSITIONS_DIR = "transitions"
FRAMES_DIR = "frames"
PREVIOUS_SUFFIX = ".old"  # of the directory that keeps the saved entries while a save swaps its own in


class FilledMemmapStorage(LazyMemmapStorage):  # type: ignore[misc]  # torchrl is untyped
    """A memmap storage that saves the entries written so far, and not its whole capacity.

    Its state dict only counts them: `save_filled` writes them to memory-mapped files of their own.
    """

    def state_dict(self) -> dict[str, Any]:
        return {"initialized": self.initialized, "_len": len(self)}

    def load_state_dict(self, state_dict: dict[str, Any]) -> None:
        self._len = state_dict["_len"]

    def save_filled(self, path: Path) -> None:
        """Write the filled entries to the directory, in place of the ones it may hold.

        The directory holds the previous entries until the new ones are all written: they are written next to it and
        swapped in with two renames. A save that stops between the two leaves the previous entries in the
        directory of that suffix, from which `load_filled` takes them back.
        """
        if len(self) == 0:
            return
        incoming = path.with_name(path.name + ".tmp")
        previous = path.with_name(path.name + PREVIOUS_SUFFIX)
        for leftover in (incoming, previous):
            shutil.rmtree(leftover, ignore_errors=True)
        self._write_entries(incoming)
        if path.exists():
            path.rename(previous)
        incoming.rename(path)
        shutil.rmtree(previous, ignore_errors=True)

    def load_filled(self, path: Path) -> None:
        """Read from the directory as many entries as the loaded state dict counts."""
        if len(self) == 0:
            return
        previous = path.with_name(path.name + PREVIOUS_SUFFIX)
        if not path.exists() and previous.exists():
            previous.rename(path)
        self._read_entries(path)

    def _write_entries(self, path: Path) -> None:
        """Write the filled entries to a directory that does not exist yet."""
        self._storage[: len(self)].memmap(path)

    def _read_entries(self, path: Path) -> None:
        """Read the entries that `_write_entries` wrote to the directory."""
        entries = TensorDict.load_memmap(path)
        if entries.batch_size[0] != len(self):
            msg = (
                f"{path} holds {entries.batch_size[0]} entries and the checkpoint counts {len(self)}: "
                "they are not from the same save."
            )
            raise ValueError(msg)
        # torchrl's own `set`: the entries are read as they were stored, whatever a subclass does to new ones.
        super().set(slice(0, len(self)), entries, set_cursor=False)


class StackedFramesStorage(FilledMemmapStorage):
    """A memmap storage of transitions that writes each frame of their stacked observations once.

    Stacks that follow each other share all their frames but one. The frames go to a storage of their own, and a
    transition keeps the positions of its frames there in place of its stacks. A position is free for another frame
    once the transitions that point to it are overwritten.
    """

    def __init__(self, max_size: int) -> None:
        super().__init__(max_size=max_size)
        # A transition brings at most two frames: its newest one and, when it starts an episode, the first one.
        # Six more: the oldest transition points to the four frames before its own, and a write takes the positions
        # of its two frames before it frees those of the transition it overwrites.
        self.frames = FilledMemmapStorage(max_size=2 * max_size + 6)
        self._references = torch.zeros(self.frames.max_size, dtype=torch.int64)  # transitions' uses of each position
        self._free: list[int] = []  # the written positions that no transition points to
        self._recent: dict[int, torch.Tensor] = {}  # the newest frames written, by position

    def _positions(self, stack: torch.Tensor) -> torch.Tensor:
        """Return where the frames of the stack are stored, writing those that are not among the newest frames."""
        positions = []
        for frame in stack:
            position = next((known for known, recent in self._recent.items() if torch.equal(frame, recent)), None)
            if position is None:
                position = self._free.pop() if self._free else len(self.frames)
                # Only a frame written past the others makes the storage of the frames longer.
                self.frames.set(position, TensorDict({FRAME: frame}), set_cursor=position == len(self.frames))
                self._recent[position] = frame.clone()
                if len(self._recent) > len(stack):
                    del self._recent[next(iter(self._recent))]
            self._references[position] += 1
            positions.append(position)
        return torch.tensor(positions)

    def set(  # noqa: A003  # the name of the method in torchrl
        self,
        cursor: torch.Tensor,
        data: TensorDictBase,
        *,
        set_cursor: bool = True,
    ) -> None:
        """Store the transitions with the positions of their frames in place of their stacks."""
        positions = torch.stack(
            [torch.stack([self._positions(transition[key]) for key in STACKS]) for transition in data],
        )
        overwritten = cursor[cursor < len(self)]
        if len(overwritten) > 0:
            freed = torch.cat([self._storage[key][overwritten] for key in STACKS]).flatten()
            self._references -= torch.bincount(freed, minlength=len(self._references))
            for position in freed.unique().tolist():
                if self._references[position] == 0:
                    self._free.append(position)
                    self._recent.pop(position, None)
        stored = data.copy()
        for key, key_positions in zip(STACKS, positions.unbind(1), strict=True):
            stored[key] = key_positions
        super().set(cursor, stored, set_cursor=set_cursor)

    def get(self, index: Any) -> TensorDictBase:
        """Return the transitions with their stacks, rebuilt from the frames."""
        transitions: TensorDictBase = super().get(index).copy()
        for key in STACKS:
            transitions[key] = self.frames.get(transitions[key])[FRAME]
        return transitions

    def state_dict(self) -> dict[str, Any]:
        return {**super().state_dict(), FRAMES_DIR: self.frames.state_dict()}

    def load_state_dict(self, state_dict: dict[str, Any]) -> None:
        super().load_state_dict(state_dict)
        self.frames.load_state_dict(state_dict[FRAMES_DIR])

    def _write_entries(self, path: Path) -> None:
        super()._write_entries(path.joinpath(TRANSITIONS_DIR))
        self.frames.save_filled(path.joinpath(FRAMES_DIR))

    def _read_entries(self, path: Path) -> None:
        super()._read_entries(path.joinpath(TRANSITIONS_DIR))
        self.frames.load_filled(path.joinpath(FRAMES_DIR))
        pointed = torch.cat([self._storage[key][: len(self)] for key in STACKS]).flatten()
        self._references = torch.bincount(pointed, minlength=len(self._references))
        self._free = (self._references[: len(self.frames)] == 0).nonzero().flatten().tolist()
        self._recent = {}
