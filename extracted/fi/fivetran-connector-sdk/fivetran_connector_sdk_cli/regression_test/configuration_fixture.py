"""
The configuration kept with a recording: the non-password fields of the connector's configuration form, written to
record_data/configuration.json, so replay can run without configuration.json.

Only a connector that defines configuration_form() gets this file. Password and hidden fields are never stored, so
a connector that reads one outside its @action calls fails on replay.
"""

import json
from pathlib import Path
from typing import Callable, List, Optional

from fivetran_connector_sdk_common.helpers import print_library_log
from fivetran_connector_sdk_common.logger import Logging

from fivetran_connector_sdk_cli.form_field import HIDDEN, PASSWORD
from fivetran_connector_sdk_cli.regression_test.fixture_helper import RECORD_DATA_DIR, RecordError
from fivetran_connector_sdk_cli.regression_test.replayer import ReplayError

RECORD_CONFIGURATION_JSON = "configuration.json"


def _is_stored(field) -> bool:
    """Password and hidden fields are never stored. Every other field (text, dropdown, toggle) is."""
    return field.text_field not in (PASSWORD, HIDDEN)


def _stored_fields(fields: List) -> List:
    """The fields that are stored. A name declared as password or hidden anywhere in the form is never stored, even if
    another field of the same name is a plain one: the configuration is keyed by name, so storing it would store the secret.
    """
    secret_names = {field.name for field in fields if not _is_stored(field)}
    return [field for field in fields if _is_stored(field) and field.name not in secret_names]


def stored_configuration_path(scenario_path: Path) -> Path:
    return scenario_path / RECORD_DATA_DIR / RECORD_CONFIGURATION_JSON


def select_configuration(fields: List, configuration: dict) -> dict:
    """The values to store: every form field that is not a password or hidden field, and is present in the configuration.

    Raises RecordError if a required non-password field is missing, because replay could not run without it.
    Logs a warning naming each optional field that is missing, since the recording does not keep it.
    """
    stored = {}
    skipped = []
    for field in _stored_fields(fields):
        if field.name in configuration:
            stored[field.name] = configuration[field.name]
        elif field.required:
            raise RecordError(f"Required configuration field '{field.name}' is not in the configuration, so the "
                              "recording cannot keep it. Add it to configuration.json and record again.")
        else:
            skipped.append(field.name)
    if skipped:
        print_library_log(f"optional configuration field(s) {', '.join(repr(name) for name in skipped)} are not "
                          "in the configuration, so the recording does not keep them", Logging.Level.WARNING)
    return stored


def write_configuration(path: Path, stored: dict) -> None:
    try:
        path.write_text(json.dumps(stored, indent=2), encoding="utf-8")
    except OSError as e:
        raise RecordError(f"Cannot write the configuration of the recording to {path}: {e}") from e


def read_configuration(path: Path) -> dict:
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ReplayError(f"Cannot read the configuration of the recording at {path}: {e}. Re-record the scenario.") from e
    if not isinstance(stored, dict):
        raise ReplayError(f"The configuration of the recording at {path} is not a JSON object. Re-record the scenario.")
    not_text = [key for key, value in stored.items() if not isinstance(value, str)]
    if not_text:
        raise ReplayError(f"The configuration of the recording at {path} has a value that is not text for "
                          f"{', '.join(repr(key) for key in not_text)}. Re-record the scenario.")
    return stored
