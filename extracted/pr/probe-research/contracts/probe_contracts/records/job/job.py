"""Job: work a queue was asked for, and what a machine saw of it."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from ...compute import JobEndSource, JobScope, SchedulerKind
from ..field_facts import Column, FieldFacts, Unit, ValueType, Worked
from ..records import Record
from .vocabulary import JobPhase


class Job(Record):
    """One job: the queue's half (`run_queue_jobs`) and the machine's half (`node_jobs`)."""

    table: ClassVar[str] = "run_queue_jobs"

    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    run_id: Annotated[UUID | None, FieldFacts("Run", ValueType.LINK)] = None
    scheduler: Annotated[SchedulerKind | None, FieldFacts("Queue", ValueType.CHOICE)] = None
    job_id: Annotated[str | None, FieldFacts("ID in the queue", ValueType.TEXT)] = None
    state: Annotated[str | None, FieldFacts("Status in the queue", ValueType.TEXT)] = None
    phase: Annotated[JobPhase | None, FieldFacts("Status", ValueType.STATUS)] = None
    reason: Annotated[str | None, FieldFacts("Why", ValueType.TEXT)] = None
    reason_text: Annotated[str | None, FieldFacts("Why it's waiting", ValueType.TEXT, home=Worked("app.compute.wording.wait_reasons:describe_wait_reason"))] = None
    submitted_at: Annotated[datetime | None, FieldFacts("Submitted", ValueType.TIME)] = None
    # When it was submitted, or sent back to wait.
    waiting_since: Annotated[datetime | None, FieldFacts("Waiting since", ValueType.TIME, home=Worked("app.compute.reads.queue.queue:get_waiting_since"))] = None
    accelerators: Annotated[dict | None, FieldFacts("GPUs asked for", ValueType.BLOCK)] = None
    recovery_count: Annotated[int | None, FieldFacts("Recovered", ValueType.COUNT)] = None
    last_recovered_at: Annotated[datetime | None, FieldFacts("Last restarted", ValueType.TIME)] = None
    end_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME)] = None
    priority: Annotated[int | None, FieldFacts("Priority", ValueType.NUMBER)] = None
    assigned_to: Annotated[str | None, FieldFacts("Given to", ValueType.TEXT)] = None
    user_name: Annotated[str | None, FieldFacts("Asked by", ValueType.PERSON)] = None
    # The run's creator on this team; `user_name` is who the scheduler says sent the job.
    owner_name: Annotated[str | None, FieldFacts("Owner", ValueType.PERSON, home=Worked("app.compute.reads.reads:load_owner_names"))] = None
    task_name: Annotated[str | None, FieldFacts("Task", ValueType.NAME)] = None
    name: Annotated[str | None, FieldFacts("Name", ValueType.NAME, home=Worked("app.compute.reads.machine.jobs:build_job_outs"))] = None
    infra: Annotated[str | None, FieldFacts("Runs on", ValueType.TEXT)] = None
    first_seen_at: Annotated[datetime, FieldFacts("First seen", ValueType.TIME)]
    last_seen_at: Annotated[datetime, FieldFacts("Last seen in the queue", ValueType.TIME)]
    # The machine's half.
    node_id: Annotated[UUID | None, FieldFacts("Machine", ValueType.LINK, home=Column("node_id", table="node_jobs"))] = None
    key: Annotated[str | None, FieldFacts("ID on the machine", ValueType.TEXT, home=Column("key", table="node_jobs"))] = None
    scope: Annotated[JobScope | None, FieldFacts("Kind", ValueType.CHOICE, home=Column("scope", table="node_jobs"))] = None
    started_at: Annotated[datetime | None, FieldFacts("Started", ValueType.TIME, home=Column("started_at", table="node_jobs"))] = None
    ended_at: Annotated[datetime | None, FieldFacts("Ended", ValueType.TIME, home=Column("ended_at", table="node_jobs"))] = None
    duration_seconds: Annotated[int | None, FieldFacts("Duration", ValueType.NUMBER, unit=Unit.SECOND, home=Worked("app.compute.reads.machine.jobs:_get_duration"))] = None
    exit_code: Annotated[int | None, FieldFacts("Exit code", ValueType.NUMBER, home=Column("exit_code", table="node_jobs"))] = None
    exit_signal: Annotated[str | None, FieldFacts("Stopped by signal", ValueType.TEXT, home=Column("exit_signal", table="node_jobs"))] = None
    end_reason: Annotated[str | None, FieldFacts("How it ended", ValueType.TEXT, home=Column("end_reason", table="node_jobs"))] = None
    end_source: Annotated[JobEndSource | None, FieldFacts("Who saw it end", ValueType.CHOICE, home=Column("end_source", table="node_jobs"))] = None
    memory_peak_bytes: Annotated[int | None, FieldFacts("Peak RAM", ValueType.NUMBER, unit=Unit.BYTE, home=Column("memory_peak_bytes", table="node_jobs"))] = None
    memory_limit_bytes: Annotated[int | None, FieldFacts("RAM limit", ValueType.NUMBER, unit=Unit.BYTE, home=Column("memory_limit_bytes", table="node_jobs"))] = None
    cpu_limit_cores: Annotated[float | None, FieldFacts("CPU limit", ValueType.NUMBER, home=Column("cpu_limit_cores", table="node_jobs"))] = None
