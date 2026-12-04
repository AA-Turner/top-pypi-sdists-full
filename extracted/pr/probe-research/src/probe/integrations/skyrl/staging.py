"""SkyRL's Harbor trials staged and uploaded from this process (H8, as Miles' D29): a trial a retry replaced keeps no
SkyRL content, so its folder is its only record. Its link part holds every value the trial's own `harbor` part sent,
so it extends that part (D16). What is not sent at the run's close is counted and named with `probe trial drain`."""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

#: The most the run's close waits for the uploads left; the rest stay staged for `probe trial drain`.
CLOSE_WAIT_SECONDS = 60.0
#: How the staged request names its source (`stage_trial_export`'s `source_mode`).
SOURCE_MODE = "skyrl-harbor"
NOT_STAGED = "SkyRL's Harbor trials whose folder could not be staged: their files were not sent"
NOT_SENT = "SkyRL's Harbor trials' files not sent before the run closed: send them with `probe trial drain {root}`"


class TrialStaging:
    """The trial hook's sink (`log`, shaped as `run.samples.log`) in front of the recorder, and each trial's staging
    once Harbor's `Trial.run` returned (its scrub done). A part's log goes as its tail only: a full log waits in a
    bundle until the step's seal, so the part would land after its link part and conflict with it."""

    def __init__(self, run: Any, recorder: Any) -> None:
        self._run = run
        self._recorder = recorder
        self._lock = threading.Lock()
        #: key -> (the step its part was stamped with, the part as sent), until its trial is staged.
        self._sent: dict[str, tuple[int, dict]] = {}
        self._publishers: dict[Path, Any] = {}

    def log(self, parts: Iterable[Mapping[str, Any]], step: int | None = None) -> int:
        from probe.sdk.run.samples import split_log

        found = [dict(part) for part in parts]
        for part in found:
            split_log(part)  # the tail stays; the full log is the staged trial's exception and log files
        stamped = self._recorder.record_parts(found)
        with self._lock:
            self._sent.update((part["key"], (stamped, part)) for part in found if part.get("key"))
        return len(found)

    def stage(self, attempt: Any) -> None:
        """Stage the trial beside its trials folder and queue its upload. Runs off the event loop."""
        if attempt is None:
            return
        with self._lock:  # popped even for a regrade, so a part never waits here past its trial
            sent = [found for key in attempt.sample_keys if (found := self._sent.pop(key, None)) is not None]
        if attempt.is_regrade or not sent:  # a regrade re-scores a staged trial; an unsent part has nothing to extend
            return
        from probe.connectors.harbor.export import CAPTURE_ROOT_SUFFIX, ExportSamples, stage_trial_export

        folder = attempt.folder
        try:
            if folder is None or not folder.is_dir():
                raise FileNotFoundError(f"{attempt.key}: no trial folder after Harbor's scrub")
            root = folder.parent.with_name(folder.parent.name + CAPTURE_ROOT_SUFFIX)
            samples = ExportSamples(keys=tuple(attempt.sample_keys), producer=self._recorder.samples.producer,
                                    write_epoch=self._run.write_epoch, step_names=tuple(attempt.step_names),
                                    sent_parts=tuple(part for _, part in sent))
            staged = stage_trial_export(folder, root / attempt.key, run_id=str(self._run.id), step_index=sent[0][0],
                                        external_key=attempt.key, source_mode=SOURCE_MODE, expand=True,
                                        create_archive=False, samples=samples, task_dir=attempt.task_dir)
        except Exception as exc:  # noqa: BLE001 -- a full disk, a removed folder: counted, never raised into SkyRL
            logger.warning("Probe could not stage the Harbor trial %s (%s: %s)", attempt.key, type(exc).__name__, exc)
            self._run.losses.add(_get_trials_kind(), 1, NOT_STAGED)
            return
        self._get_publisher(root).submit(staged.request_path)

    def close(self, timeout: float = CLOSE_WAIT_SECONDS) -> None:
        """At the run's close: wait up to ``timeout`` s for the uploads, then count and name what is left."""
        for root, publisher in list(self._publishers.items()):
            publisher.wait(timeout)
            left = publisher.count_unsent()
            if left:
                self._run.losses.add(_get_trials_kind(), left, NOT_SENT.format(root=root))
            publisher.warn_left()

    def _get_publisher(self, root: Path) -> Any:
        from probe.connectors.harbor.export import TrialPublisher

        with self._lock:
            found = self._publishers.get(root)
            if found is None:
                found = self._publishers[root] = TrialPublisher(root, lambda: self._run)
            return found


def _get_trials_kind() -> Any:
    from probe.sdk.run.losses import LossKind

    return LossKind.TRIALS
