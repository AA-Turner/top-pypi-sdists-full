"""A live learning-rate change on Megatron (D47) and the resume after it (D48). Megatron's scheduler sets every group's
`lr` from `max_lr` at each update (`optimizer_param_scheduler.py:236,294-309`), so a change sets the scheduler's peak,
the groups that follow it and the current `lr`. A change leaves `probe_lr.json` in the save folder; a load from a
folder holding it takes the checkpoint's scheduler values, not Megatron's launch-vs-checkpoint assert (`:342-346`).
Line refs are `radixark/Megatron-LM@miles-main`. Why: ../DESIGN.md "Run commands"."""

from __future__ import annotations

import functools
import json
import logging
import math
import os
import socket
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: Left in `--save` once a live change applied; a `--load` folder holding it resumes at the checkpoint's rate.
LR_FILE = "probe_lr.json"
#: Miles' scheduler builder in `megatron_utils/model.py:85` (miles `bb18e6ab7811`), called by name in that module.
SCHEDULER_BUILDER = "get_optimizer_param_scheduler"
_MARK = "__probe_saved_rate__"
#: A tensor `lr` (Megatron's CUDA-graph groups) holds float32: read back within this.
_LR_REL_TOLERANCE = 1e-6


class MegatronLrSetter:
    """One rank's Megatron `OptimizerParamScheduler` as an `LrSetter` (`integrations/_commands.py`). A group with its
    own `max_lr` equal to the peak follows it; a group with a different one (`--decoupled-lr`) keeps its rate."""

    def __init__(self, scheduler: Any) -> None:
        self.scheduler = scheduler
        groups = list(getattr(getattr(scheduler, "optimizer", None), "param_groups", None) or [])
        peak = getattr(scheduler, "max_lr", None)
        self._groups = groups
        self._followers = [group for group in groups if "max_lr" in group and group["max_lr"] == peak]
        self._saved: tuple[float, list[float], list[float]] | None = None

    def get_rate(self) -> float | None:
        return float(self.scheduler.max_lr) if self.scheduler is not None else None

    def check_rate(self, lr: float) -> str | None:
        if self.scheduler is None:
            return "this rank has no learning-rate schedule (it runs no optimizer step)"
        floors = [float(self.scheduler.min_lr), *(float(group["min_lr"]) for group in self._followers
                                                   if "min_lr" in group)]  # fmt: skip
        floor = max(floors)
        if lr < floor:
            return f"lr {lr!r} is under the schedule's min_lr {floor!r}"
        if self._groups and not self._followers and all("max_lr" in group for group in self._groups):
            return "no parameter group follows the schedule's peak lr (each has its own max_lr)"
        return None

    def set_rate(self, lr: float) -> None:
        self._saved = (float(self.scheduler.max_lr), [float(group["max_lr"]) for group in self._followers],
                       [float(group["lr"]) for group in self._groups])  # fmt: skip
        self.scheduler.max_lr = float(lr)
        for group in self._followers:
            group["max_lr"] = float(lr)
        for group in self._groups:
            _set_current_lr(group, self.scheduler.get_lr(group))

    def restore_rate(self) -> None:
        if self._saved is None:
            return
        peak, follower_peaks, rates = self._saved
        self.scheduler.max_lr = peak
        for group, follower_peak in zip(self._followers, follower_peaks):
            group["max_lr"] = follower_peak
        for group, rate in zip(self._groups, rates):
            _set_current_lr(group, rate)

    def read_rate(self) -> float | None:
        """The peak, when every follower holds it and every group's `lr` is what the schedule gives it now."""
        rate = float(self.scheduler.max_lr)
        if any(float(group["max_lr"]) != rate for group in self._followers):
            return None
        for group in self._groups:
            if not math.isclose(float(group["lr"]), self.scheduler.get_lr(group), rel_tol=_LR_REL_TOLERANCE):
                return None
        return rate


def _set_current_lr(group: dict, lr: float) -> None:
    """In place when a tensor (Megatron's own `step` does `fill_`), else assigned."""
    current = group.get("lr")
    if hasattr(current, "fill_"):
        current.fill_(lr)
    else:
        group["lr"] = lr


def save_rate_change(args: Any, *, command_id: str, lr: float, step: Any) -> Path | None:
    """Every rank, once a change applied: `probe_lr.json` in `--save` (each rank writes it, so a node-local save
    folder has it too). None when the run saves nothing."""
    folder = _get_folder(args, "save")
    if not folder:
        return None
    return _write_rate_file(Path(folder), json.dumps({"command_id": command_id, "lr": lr, "step": step}))


def _write_rate_file(folder: Path, text: str) -> Path:
    """In one move (`os.replace` of a file named for this host and process), so no rank reads half of it."""
    path = folder / LR_FILE
    folder.mkdir(parents=True, exist_ok=True)
    staged = path.with_name(f".{LR_FILE}.{socket.gethostname()}.{os.getpid()}")
    staged.write_text(text)
    os.replace(staged, path)
    return path


def keep_saved_rate(args: Any, scheduler: Any) -> bool:
    """Once Miles built the scheduler (`use_checkpoint_opt_param_scheduler` off by default, `model.py:130`): a load
    from a folder holding `probe_lr.json` takes the checkpoint's values, unless the launch overrides them
    (`--override-opt-param-scheduler`, a fork at a new rate). The file goes on to a different `--save` folder, whose
    checkpoints carry the changed rate too. Whether it did."""
    if scheduler is None or getattr(scheduler, "override_opt_param_scheduler", False):
        return False
    folder = _get_folder(args, "load")
    if not folder or not (Path(folder) / LR_FILE).is_file():
        return False
    scheduler.use_checkpoint_opt_param_scheduler = True
    save = _get_folder(args, "save")
    if save and Path(save).resolve() != Path(folder).resolve():
        _write_rate_file(Path(save), (Path(folder) / LR_FILE).read_text())
    logger.info("Probe: %s holds %s (a live learning-rate change): the scheduler resumes at the checkpoint's rate",
                folder, LR_FILE)  # fmt: skip
    return True


def install_saved_rate(module: Any) -> None:
    """Wrap Miles' scheduler builder so `keep_saved_rate` runs on what it built; Miles' result is returned as it is,
    and a Probe failure only logs. Installed even when Probe is off here (`samples/wraps.py`): a resume after a change
    would crash without it."""
    original = getattr(module, SCHEDULER_BUILDER, None)
    if not callable(original) or getattr(original, _MARK, False):
        return

    @functools.wraps(original)
    def build_scheduler(args: Any, *rest: Any, **kwargs: Any) -> Any:
        scheduler = original(args, *rest, **kwargs)
        try:
            keep_saved_rate(args, scheduler)
        except Exception:  # noqa: BLE001 -- fail open: Miles builds its own scheduler as before
            logger.warning("Probe could not check %s for a live learning-rate change", LR_FILE, exc_info=True)
        return scheduler

    setattr(build_scheduler, _MARK, True)
    setattr(module, SCHEDULER_BUILDER, build_scheduler)


def _get_folder(args: Any, name: str) -> str | None:
    """`--save` / `--load`: on Miles' args, else its Megatron backend's."""
    found = getattr(args, name, None) or getattr(getattr(args, "backend", None), name, None)
    return str(found) if isinstance(found, (str, os.PathLike)) and str(found) else None


__all__ = ["LR_FILE", "SCHEDULER_BUILDER", "MegatronLrSetter", "install_saved_rate", "keep_saved_rate",
           "save_rate_change"]
