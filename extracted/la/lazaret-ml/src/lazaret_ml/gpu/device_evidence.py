"""Host-side NVIDIA device evidence for a disposable GPU run."""

from __future__ import annotations

import csv
import re

from pydantic import BaseModel, ConfigDict, Field

STATE_FIELDS = ("power.limit", "ecc.mode.current", "mig.mode.current")
STATE_QUERY = (
    "nvidia-smi --query-gpu=uuid," + ",".join(STATE_FIELDS) + " --format=csv,noheader,nounits"
)
MAX_IOCTLS = 4096
GPU_UUID = re.compile(r"GPU-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)

# The fixed NVIDIA core character-device major. Log request metadata only.
IOCTL_PROBE = r"""
kprobe:security_file_ioctl {
    $inode = ((struct file *)arg0)->f_inode;
    $device = $inode->i_rdev;
    if (($inode->i_mode & 61440) == 8192 && ($device >> 20) == 195) {
        printf("I %llu %d %u %08x%s\n", cgroup, pid, $device & 1048575, (uint32)arg1, "SUFFIX");
    }
}
END { printf("Z SUFFIX\n"); }
"""


class Ioctl(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    pid: int = Field(gt=0)
    minor: int = Field(ge=0, le=1048575)
    request: str = Field(pattern=r"^0x[0-9a-f]{8}$")


class DeviceEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    before: dict[str, dict[str, str]] = Field(default_factory=dict)
    after: dict[str, dict[str, str]] = Field(default_factory=dict)
    state_error: str | None = None
    ioctl_error: str | None = None
    # Each distinct (pid, minor, request) once; ``ioctl_calls`` counts every call seen.
    ioctls: list[Ioctl] = Field(default_factory=list, max_length=MAX_IOCTLS)
    ioctl_calls: int = Field(default=0, ge=0)


def snapshot(text: str, devices: list[str]) -> dict[str, dict[str, str]]:
    states = {}
    for fields in csv.reader(text.splitlines(), strict=True):
        if len(fields) != len(STATE_FIELDS) + 1:
            raise ValueError("unexpected NVIDIA GPU state fields")
        uuid, *values = (value.strip() for value in fields)
        canonical = "GPU-" + uuid[4:].lower()
        if (
            not GPU_UUID.fullmatch(uuid)
            or canonical in states
            or any(not value or len(value) > 32 for value in values)
        ):
            raise ValueError("invalid NVIDIA GPU state row")
        states[canonical] = dict(zip(STATE_FIELDS, values, strict=True))
    if set(states) != set(devices):
        raise ValueError("state capture did not cover the assigned GPU inventory")
    return states


def ioctl_rows(text: str, cgroup: str, suffix: str) -> tuple[list[Ioctl], str | None]:
    rows: list[Ioctl] = []
    pattern = re.compile(rf"I {cgroup} ([0-9]+) ([0-9]+) ([0-9a-f]{{8}}){re.escape(suffix)}")
    lines = text.splitlines()
    error = (
        f"more than {MAX_IOCTLS} distinct NVIDIA ioctl requests"
        if len(lines) > MAX_IOCTLS
        else None
    )
    for line in lines[:MAX_IOCTLS]:
        if (match := pattern.fullmatch(line)) is None:
            return rows, "invalid NVIDIA ioctl trace record"
        try:
            rows.append(Ioctl(pid=int(match[1]), minor=int(match[2]), request=f"0x{match[3]}"))
        except ValueError:
            return rows, "invalid NVIDIA ioctl trace record"
    if not rows and error is None:
        error = "the trace did not see a workload ioctl"
    return rows, error
