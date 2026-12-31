"""Time and size in plain numbers: the one list. A clock count or a byte size is written with these, never typed out.
Standard library only; the SDK and packages/core get the same names (codegen)."""

from __future__ import annotations

SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3_600
SECONDS_PER_DAY = 86_400
SECONDS_PER_WEEK = 604_800

MS_PER_SECOND = 1_000
MS_PER_MINUTE = 60_000
MS_PER_HOUR = 3_600_000
MS_PER_DAY = 86_400_000

BYTES_PER_KIB = 1_024
BYTES_PER_MIB = 1_048_576
BYTES_PER_GIB = 1_073_741_824
BYTES_PER_TIB = 1_099_511_627_776


def format_file_size(size_bytes: int | float) -> str:
    """`38.4 GiB`: counted in 1,024s, at most one decimal, halves round up. The dashboard's `formatFileSize` says the
    same: both are tested on `file_size_cases.json`."""
    size, unit, name = int(size_bytes), 1, "B"
    for larger in ("KiB", "MiB", "GiB", "TiB"):
        if (size * 20 + unit) // (unit * 2) < BYTES_PER_KIB * 10:
            break
        unit, name = unit * BYTES_PER_KIB, larger
    whole, tenths = divmod((size * 20 + unit) // (unit * 2), 10)
    return f"{whole}.{tenths} {name}" if tenths else f"{whole} {name}"


def format_byte_rate(bytes_per_second: float) -> str:
    """`410 MB/s`, `1.4 GB/s`: counted in 1,000s, as networks and disks are sold; three digits are enough."""
    rates = ((1_000_000_000, "GB/s"), (1_000_000, "MB/s"), (1_000, "kB/s"))
    size, name = next((pair for pair in rates if bytes_per_second >= pair[0]), rates[-1])
    value = bytes_per_second / size
    return f"{f'{value:.1f}'.removesuffix('.0') if value < 9.95 else f'{value:.0f}'} {name}"
