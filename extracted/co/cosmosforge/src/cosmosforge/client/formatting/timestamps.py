"""Display service timestamps in UTC+8, independently of the local timezone."""

from datetime import datetime, timedelta, timezone


DISPLAY_TIMEZONE = timezone(timedelta(hours=8))
TIMEZONE_LABEL = "UTC+8"


def format_timestamp(stamp: str | None, *, timespec: str = "seconds") -> str:
    """Accept ISO timestamps; legacy timestamps without an offset mean UTC."""
    if not isinstance(stamp, str) or not stamp.strip():
        return "-"
    try:
        moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        local = moment.astimezone(DISPLAY_TIMEZONE)
    except (ValueError, OverflowError):
        return "-"
    return local.replace(tzinfo=None).isoformat(sep=" ", timespec=timespec)
