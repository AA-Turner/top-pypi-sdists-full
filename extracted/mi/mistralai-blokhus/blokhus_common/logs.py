from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ProcessId = Annotated[
    str, Field(min_length=3, max_length=512, pattern=r"^[^\x00]+:[0-9]+$")
]
ObservedMs = Annotated[int, Field(ge=0, le=9_007_199_254_740_991)]
UsageCount = Annotated[int, Field(ge=0, le=2**64 - 1)]
LogKind = Literal[
    "start",
    "stdout",
    "stderr",
    "terminal",
    "stdout_eof",
    "stderr_eof",
    "terminal_eof",
    "exit",
]


class CommandUsage(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        frozen=True,
        json_schema_extra={
            "description": (
                "What a process and its descendants used, read from its own cgroup "
                "at exit.\n\n`cpu_throttled_us` needs the cpu controller on the "
                "command's cgroup, which every\ncommand that runs in its own cgroup "
                "has; `memory_peak_bytes` needs the memory\ncontroller (Docker or "
                "cgroup delegation). Otherwise they are null.\n`max_rss_bytes`, "
                "`read_bytes` and `write_bytes` cover the process and the\n"
                "descendants it waited for. A keyed command's background\n"
                "descendants still running at its exit are counted up to that "
                "moment.\n`max_rss_bytes` can include memory the launcher held "
                "before the command\nstarted; prefer `memory_peak_bytes` when it "
                "is set."
            )
        },
    )

    wall_us: UsageCount
    cpu_usage_us: UsageCount
    cpu_user_us: UsageCount
    cpu_system_us: UsageCount
    cpu_throttled_us: UsageCount | None = None
    memory_peak_bytes: UsageCount | None = None
    max_rss_bytes: UsageCount
    read_bytes: UsageCount
    write_bytes: UsageCount
    oom_killed: bool


class LogProcess(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    process_id: ProcessId
    pid: int = Field(ge=0, le=4_294_967_295)
    command: str = Field(max_length=4096, pattern=r"^[^\x00]*$")
    first_observed_ms: ObservedMs
    last_observed_ms: ObservedMs
    exit_code: int | None = Field(default=None, ge=-2_147_483_648, le=2_147_483_647)
    service: bool = False
    usage: CommandUsage | None = None


class LogRecord(BaseModel):
    id: str
    cursor: str
    before_cursor: str
    process_id: str
    pid: int
    kind: LogKind
    offset: str
    observed_at_ms: int
    data_b64: str
    exit_code: int | None


class LogPage(BaseModel):
    model_config = ConfigDict(use_attribute_docstrings=True)
    records: list[LogRecord]
    cursor: str
    has_more: bool
    earlier_cursor: str | None = None
    """Pass as before for older candidates, even after an empty page."""
    retention_seconds: int


class LogProcessPage(BaseModel):
    processes: list[LogProcess]
    next_cursor: str | None
