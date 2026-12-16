"""job_state: has this scheduler job ended? Slurm now, behind one interface (audit 12-13 F3c)."""

from probe.foundation.job_state.job_state import (
    JobInstance,
    JobState,
    JobVerdict,
    get_current_job,
    read_job_states,
)

__all__ = ["JobInstance", "JobState", "JobVerdict", "get_current_job", "read_job_states"]
