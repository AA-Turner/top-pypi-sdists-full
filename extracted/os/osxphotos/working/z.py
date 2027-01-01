import datetime
import re
import zoneinfo
from functools import cache
from zoneinfo import ZoneInfo


@cache
def available_timezones() -> list[str]:
    """Return sorted list of available timezones"""
    return sorted(zoneinfo.available_timezones())


def tzoffset_from_gmt_str(offset: str) -> datetime.timedelta:
    """Return timedelta from UTC from a string in form 'GMT-0400'

    Args:
        offset: offset string in form 'GMT-0400', 'GMT+0100', etc

    Returns:
        offset from UTC as a timedelta

    Raises:
        ValueError if offset string cannot be parsed
    """
    offset = offset.upper()
    if not re.match(r"GMT[+-]\d{4}", offset):
        raise ValueError(f"Could not parse offset: {offset}")

    sign = -1 if offset[3] == "-" else 1
    try:
        hours = int(offset[4:6])
        minutes = int(offset[6:8])
    except Exception as e:
        raise ValueError(f"Could not parse offset: {offset}")

    return datetime.timedelta(hours=sign * hours, minutes=sign * minutes)


def find_matching_timezone(
    gmt_offset_str: str, target_datetime: datetime.datetime
) -> str:
    """Given a offset from UTC in form 'GMT-0400', find the named timezone with the same UTC offset

    Args:
        gmt_offset_str: offset from UTC in form 'GMT-0400', 'GMT+0100', etc.
        target_datetime: the datetime for which the offset applies

    Returns: name of first timezone found with the same offset

    Raises: ValueError if timezone cannot be found
    """
    offset_delta = tzoffset_from_gmt_str(gmt_offset_str)
    for tz_name in sorted(available_timezones()):
        tz = ZoneInfo(tz_name)
        if target_datetime.astimezone(tz).utcoffset() == offset_delta:
            return tz_name
    raise ValueError("No matching named timezone found.")


# Example usage:
gmt_offset_str = "GMT-0700"  # The GMT offset string
target_datetime = datetime.datetime(
    2024, 10, 12, 15, 0
)  # Replace with your datetime object

try:
    matching_tz_name = find_matching_timezone(gmt_offset_str, target_datetime)
    matching_tz = ZoneInfo(matching_tz_name)
    print(matching_tz)
except ValueError as e:
    print(e)
