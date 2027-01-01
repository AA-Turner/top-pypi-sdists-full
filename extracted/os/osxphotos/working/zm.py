import objc
from Foundation import NSTimeZone


def get_timezone_name_from_offset(offset_in_seconds):
    # Get the list of known time zones from NSTimeZone
    time_zones = NSTimeZone.knownTimeZoneNames()
    matching_timezone_name = None

    # Iterate through each known time zone
    for time_zone_name in time_zones:
        time_zone = NSTimeZone.timeZoneWithName_(time_zone_name)
        time_zone_offset = time_zone.secondsFromGMT()

        # Calculate the difference between the current time zone offset and the given offset
        difference = abs(time_zone_offset - offset_in_seconds)
        if difference == 0:
            matching_timezone_name = time_zone_name
            break
    # Return the name of the closest time zone, or None if no match is found
    if not matching_timezone_name:
        raise ValueError("No matching timezone found")
    return matching_timezone_name


# Example usage
offset_in_seconds = -14400  # GMT-0400
offset_in_seconds = -18000  # GMT-0500
timezone_name = get_timezone_name_from_offset(offset_in_seconds)
print("Closest Timezone:", timezone_name)
