import datetime

import objc
from Foundation import NSDate, NSTimeZone

# Ensure Foundation is properly loaded
# objc.loadBundle('Foundation', globals(), bundle_path='/System/Library/Frameworks/Foundation.framework')

# # Convert Python datetime to NSDate
# def python_datetime_to_nsdate(py_datetime):
#     # Convert python date to seconds since epoch and then to an NSDate
#     time_interval = py_datetime.timestamp()  # Seconds since epoch
#     return NSDate.dateWithTimeIntervalSince1970_(time_interval)


# Get timezones that match the given UTC offset on a specific date
def time_zone_matches(utc_offset, date):
    # Convert the UTC offset from hours to seconds
    offset_in_seconds = utc_offset * 3600

    # Get the list of known time zone identifiers
    time_zones = NSTimeZone.knownTimeZoneNames()

    # Create an NSDate object from the Python datetime
    # ns_date = python_datetime_to_nsdate(date)
    ns_date = date

    # Find time zones that match the provided offset for the given date
    matching_zones = []
    for time_zone in time_zones:
        tz = NSTimeZone.timeZoneWithName_(time_zone)
        if tz.secondsFromGMTForDate_(ns_date) == offset_in_seconds:
            matching_zones.append(time_zone)

    return matching_zones


# Example usage:
# Create a Python datetime object for the current date and time
current_date = datetime.datetime(2024, 12, 1)

# Use a UTC offset of +2 hours
utc_offset = -7

# Find matching time zones
matching_time_zones = time_zone_matches(utc_offset, current_date)

print("Matching time zones:", matching_time_zones)
