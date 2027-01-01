"""Rehydrate a class from a dictionary that's been deserialized from JSON"""

from datetime import datetime


def rehydrate_class(data, cls):
    if isinstance(data, list):
        # If the data is a list, create a list of rehydrated class instances
        return [rehydrate_class(item, cls) for item in data]

    instance = cls()

    for key, value in data.items():
        if isinstance(value, dict):
            # If the value is a dictionary, create a new class instance recursively
            setattr(instance, key, rehydrate_class(value, type(key, (object,), {})))
        elif isinstance(value, list):
            # If the value is a list, check if it contains dictionaries
            if all(isinstance(item, dict) for item in value):
                # If all items in the list are dictionaries, create a list of rehydrated class instances
                setattr(instance, key, [rehydrate_class(item, type(key, (object,), {})) for item in value])
            else:
                setattr(instance, key, value)
        elif "date" in key.lower() and value is not None:
            # If the key contains "date" and the value is not None, try to parse it as a datetime
            try:
                setattr(instance, key, datetime.fromisoformat(value))
            except (ValueError, TypeError):
                setattr(instance, key, value)
        else:
            setattr(instance, key, value)

    return instance

# Example usage
class Photo:
    pass

photo_data = {
    # ... (the dictionary you provided)
}

photo = rehydrate_class(photo_data, Photo)
