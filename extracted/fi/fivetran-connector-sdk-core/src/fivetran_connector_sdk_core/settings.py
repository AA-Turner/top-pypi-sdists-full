"""The core's own settings file, `~/.fivetran/connector_sdk_core/_config.json`: one JSON object with a field per setting."""
import json
import os
import tempfile

from fivetran_connector_sdk_core.constants import CONFIG_FILE, ROOT_LOCATION


def _root_dir() -> str:
    return os.path.join(os.path.expanduser("~"), ROOT_LOCATION)


def ensure_root_dir() -> str:
    """Creates the core's own folder, owner-only, if it is not there yet, and returns it."""
    directory = _root_dir()
    os.makedirs(directory, mode=0o700, exist_ok=True)
    return directory


def load() -> dict:
    """The settings; an absent, unreadable or invalid file is an empty one."""
    try:
        with open(os.path.join(_root_dir(), CONFIG_FILE), "r", encoding="utf-8") as f_in:
            settings = json.load(f_in)
    except (OSError, ValueError):
        return {}
    return settings if isinstance(settings, dict) else {}


def update(**fields) -> None:
    """Sets these fields and keeps every other one. The file is written through a temporary file, so that it is never left half
    written. Raises `OSError` if it cannot be written."""
    settings = load()
    settings.update(fields)
    path = os.path.join(ensure_root_dir(), CONFIG_FILE)
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f_out:
            json.dump(settings, f_out, sort_keys=True)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise
