import time
from contextlib import contextmanager
from enum import Enum
from typing import Iterator

import torch

SECONDS_PREFIX = "seconds_"  # start of the names of the metrics that hold wall-clock time
# From the end of the previous epoch, or the start of training, to the end of this one.
EPOCH_SECONDS = f"{SECONDS_PREFIX}epoch"


class Phase(Enum):
    """A part of an epoch whose wall-clock time is logged, as `seconds_<phase>`."""

    SELF_PLAY = "self_play"  # collecting experience
    TRAINING = "training"  # the gradient steps
    VALIDATION = "validation"


class PhaseTimer:
    """Wall-clock seconds of an epoch and of each of its phases."""

    def __init__(self) -> None:
        self.seconds = dict.fromkeys(Phase, 0.0)  # since the last epoch's end
        self.last_switch = 0.0
        self._running: list[Phase] = []  # the innermost one last
        self._epoch_start = 0.0

    def _switch(self, device: torch.device) -> None:
        """Give the time since the last switch to the innermost phase that is running."""
        # The GPU works behind the Python code: wait for it, so that its time goes to the phase that queued the work.
        if device.type == "cuda":
            torch.cuda.synchronize(device)
        elif device.type == "mps":
            torch.mps.synchronize()
        now = time.perf_counter()
        if len(self._running) > 0:
            self.seconds[self._running[-1]] += now - self.last_switch
        self.last_switch = now

    def start(self, phase: Phase, device: torch.device) -> None:
        """Count the time from here to the matching `stop` as `phase`, and not as the phase it starts inside."""
        self._switch(device)
        self._running.append(phase)

    def stop(self, device: torch.device) -> None:
        self._switch(device)
        self._running.pop()

    @contextmanager
    def phase(self, phase: Phase, device: torch.device) -> Iterator[None]:
        self.start(phase, device)
        try:
            yield
        finally:
            self.stop(device)

    def start_first_epoch(self) -> None:
        self._epoch_start = time.perf_counter()

    def end_epoch(self) -> dict[str, float]:
        """Return the seconds of the epoch and of each of its phases by metric name, and start the next epoch."""
        now = time.perf_counter()
        metrics = {f"{SECONDS_PREFIX}{phase.value}": self.seconds[phase] for phase in Phase}
        metrics[EPOCH_SECONDS] = now - self._epoch_start
        self.seconds = dict.fromkeys(Phase, 0.0)
        self._epoch_start = now
        return metrics
