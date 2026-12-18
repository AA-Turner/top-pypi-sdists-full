from __future__ import annotations

import dataclasses
from datetime import date, datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo


@dataclasses.dataclass(frozen=True)
class PartitionWindow:
    """The span of time one partition covers: `[start, end)`."""

    key: str
    """The partition key, e.g. `"2026-10-01"` for a daily partition."""

    start: datetime
    """The inclusive start of the partition, timezone-aware."""

    end: datetime
    """The exclusive end of the partition, timezone-aware."""

    @property
    def observation_time(self) -> datetime:
        """The last instant inside the partition.

        Inputs observed at this time see every value written during the partition, and
        none written at `end`, which belongs to the next partition.
        """
        return self.end - timedelta(microseconds=1)


@dataclasses.dataclass(frozen=True)
class TimeWindowPartitions:
    """Fixed-length, contiguous time partitions starting at `start`.

    Partition boundaries step through wall-clock time in `timezone`, so a daily partition
    always runs from local midnight to local midnight, even across a daylight saving
    change. Use UTC for sub-daily periods, where a DST transition makes a local hour
    ambiguous or nonexistent.

    Parameters
    ----------
    start
        The start of the first partition. A `date` means midnight in `timezone`.
        A string is parsed as an ISO 8601 date or datetime.
    period
        The length of each partition, in wall-clock time.
    key_format
        A `strftime` format that names each partition by its start. It must be
        reversible with `strptime`, and must distinguish every partition.
    timezone
        The IANA timezone that partition boundaries are aligned to.
    end
        The exclusive end of the last partition. If unset, partitions continue
        indefinitely, and a partition exists once its window has fully elapsed.
    """

    start: datetime
    period: timedelta
    key_format: str
    timezone: str = "UTC"
    end: datetime | None = None

    def __init__(
        self,
        start: date | datetime | str,
        period: timedelta,
        key_format: str,
        timezone: str = "UTC",
        end: date | datetime | str | None = None,
    ):
        super().__init__()
        if period <= timedelta(0):
            raise ValueError(f"Partition period must be positive, got {period}.")
        tz = ZoneInfo(timezone)
        object.__setattr__(self, "start", _to_local_naive(start, tz))
        object.__setattr__(self, "period", period)
        object.__setattr__(self, "key_format", key_format)
        object.__setattr__(self, "timezone", timezone)
        object.__setattr__(self, "end", None if end is None else _to_local_naive(end, tz))
        if self.end is not None and self.end <= self.start:
            raise ValueError(f"Partition end {self.end} must be after start {self.start}.")
        try:
            round_trips = self._index_of_key(self._key_at(0)) == 0
        except ValueError:
            round_trips = False
        if not round_trips:
            raise ValueError(f"Partition key format '{key_format}' cannot be parsed back into the partition start.")

    @property
    def _tz(self) -> tzinfo:
        return ZoneInfo(self.timezone)

    def window(self, key: str) -> PartitionWindow:
        """The time window of the partition named `key`."""
        return self._window_at(self._index_of_key(key))

    def window_for(self, timestamp: datetime) -> PartitionWindow:
        """The partition that contains `timestamp`."""
        if timestamp.tzinfo is None:
            raise ValueError(f"Timestamp {timestamp} must be timezone-aware.")
        local = timestamp.astimezone(self._tz).replace(tzinfo=None)
        if local < self.start:
            raise ValueError(f"Timestamp {timestamp} is before the first partition, which starts at {self.start}.")
        window = self._window_at((local - self.start) // self.period)
        self._check_in_range(window)
        return window

    def keys(
        self,
        start: str | None = None,
        end: str | None = None,
        now: datetime | None = None,
    ) -> list[str]:
        """The keys of every complete partition, oldest first.

        Parameters
        ----------
        start
            The first partition key to include. Defaults to the first partition.
        end
            The last partition key to include (inclusive). Defaults to the last
            partition that has fully elapsed as of `now`.
        now
            The current time, used to exclude partitions that are still open.
            Defaults to the current UTC time.
        """
        now = datetime.now(timezone.utc) if now is None else now
        first = 0 if start is None else self._index_of_key(start)
        if end is not None:
            last = self._index_of_key(end)
        else:
            local_now = now.astimezone(self._tz).replace(tzinfo=None)
            last = (local_now - self.start) // self.period - 1
            if self.end is not None:
                last = min(last, self._num_partitions() - 1)
        return [self._key_at(i) for i in range(first, last + 1)]

    def first_window(self) -> PartitionWindow:
        """The time window of the first partition."""
        return self._window_at(0)

    def keys_between(self, start: datetime, end: datetime) -> list[str]:
        """The keys of every partition that overlaps `[start, end)`, oldest first.

        Unlike `keys`, this includes partitions that are still open.
        """
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError(f"The range {start} to {end} must be timezone-aware.")
        if end <= start:
            raise ValueError(f"The range end {end} must be after its start {start}.")
        local_start = start.astimezone(self._tz).replace(tzinfo=None)
        local_end = end.astimezone(self._tz).replace(tzinfo=None)
        first = max(0, (local_start - self.start) // self.period)
        last = -((self.start - local_end) // self.period) - 1
        if self.end is not None:
            last = min(last, self._num_partitions() - 1)
        return [self._key_at(i) for i in range(first, last + 1)]

    def _num_partitions(self) -> int:
        assert self.end is not None
        return -((self.start - self.end) // self.period)

    def _key_at(self, index: int) -> str:
        return (self.start + index * self.period).strftime(self.key_format)

    def _window_at(self, index: int) -> PartitionWindow:
        local_start = self.start + index * self.period
        return PartitionWindow(
            key=local_start.strftime(self.key_format),
            start=_localize(local_start, self._tz),
            end=_localize(local_start + self.period, self._tz),
        )

    def _index_of_key(self, key: str) -> int:
        try:
            local_start = datetime.strptime(key, self.key_format)
        except ValueError:
            raise ValueError(f"Partition key '{key}' does not match the format '{self.key_format}'.") from None
        index, remainder = divmod(local_start - self.start, self.period)
        if remainder != timedelta(0) or index < 0:
            raise ValueError(f"'{key}' is not a partition key: partitions start at {self.start} every {self.period}.")
        self._check_in_range(self._window_at(index))
        return index

    def _check_in_range(self, window: PartitionWindow) -> None:
        if self.end is not None and window.end > _localize(self.end, self._tz):
            raise ValueError(f"Partition '{window.key}' ends after the last partition, which ends at {self.end}.")


class DailyPartitions(TimeWindowPartitions):
    """One partition per calendar day, keyed `YYYY-MM-DD`.

    Examples
    --------
    >>> from chalk.queries import DailyPartitions
    >>> daily = DailyPartitions(start="2026-01-01")
    >>> daily.window("2026-10-01").start
    datetime.datetime(2026, 10, 1, 0, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
    """

    def __init__(
        self,
        start: date | datetime | str,
        timezone: str = "UTC",
        end: date | datetime | str | None = None,
    ):
        super().__init__(start=start, period=timedelta(days=1), key_format="%Y-%m-%d", timezone=timezone, end=end)


class HourlyPartitions(TimeWindowPartitions):
    """One partition per hour, keyed `YYYY-MM-DD-HH:00`."""

    def __init__(
        self,
        start: date | datetime | str,
        timezone: str = "UTC",
        end: date | datetime | str | None = None,
    ):
        super().__init__(
            start=start, period=timedelta(hours=1), key_format="%Y-%m-%d-%H:00", timezone=timezone, end=end
        )


def _to_local_naive(value: date | datetime | str, tz: tzinfo) -> datetime:
    """Normalize a boundary to naive wall-clock time in `tz`."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day)
    if value.tzinfo is None:
        return value
    return value.astimezone(tz).replace(tzinfo=None)


def _localize(local: datetime, tz: tzinfo) -> datetime:
    return local.replace(tzinfo=tz)
