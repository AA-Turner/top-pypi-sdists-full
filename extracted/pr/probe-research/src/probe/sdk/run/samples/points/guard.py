"""`TrainingGuard`, kept for one release (D30): the SDK's one guard (`probe.sdk.guard.Guard`), saying what a per-sample
metrics hook's failure costs. Sample capture is untouched by it."""

from __future__ import annotations

from ....guard import Guard

#: What a per-sample metrics hook that raised costs (the capture reads partial or not recorded).
PER_SAMPLE_COST = "the per-sample training metrics of the updates it hit read as partial or not recorded"


class TrainingGuard(Guard):
    """The old name of `Guard` for a training loop's per-sample metrics hooks."""

    def __init__(self, framework: str) -> None:
        super().__init__(framework, cost=PER_SAMPLE_COST)
        self.framework = framework
