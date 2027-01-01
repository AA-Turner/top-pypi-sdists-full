"""Says once to each user that the core is licensed, and where the text is. Advisory: nothing here may fail a sync."""
import importlib.metadata
import os
import shutil
from typing import Optional

from fivetran_connector_sdk_core import settings
from fivetran_connector_sdk_core.constants import LICENSE_FILE, LICENSE_NOTICE_SHOWN_FIELD
from fivetran_connector_sdk_core.log import Icon, Level, log

DISTRIBUTION = "fivetran-connector-sdk-core"


def notify_license() -> None:
    """Keeps a copy of the license text in the core's own folder, and says that the core is licensed, the first time it runs for a
    user, and remembers that in the settings file. A notice that cannot be remembered (the file cannot be written) is said again
    at the next run."""
    try:
        installed = _license_location()
        copy = _publish_license(installed) if installed else None
        if settings.load().get(LICENSE_NOTICE_SHOWN_FIELD) is True:
            return
        message = ("fivetran-connector-sdk-core is licensed under the Fivetran Connector SDK Core License Agreement; "
                   "using it means you agree to it.")
        location = copy or installed
        log(message + (f" The text is in {location}" if location else ""), Level.INFO, Icon.INFO)
        settings.update(**{LICENSE_NOTICE_SHOWN_FIELD: True})
    except Exception:
        # the notice is advisory; never abort a sync because of it
        pass


def _publish_license(installed: str) -> Optional[str]:
    """Makes `~/.fivetran/connector_sdk_core/LICENSE` the text of the installed package's license, so that it is where the user
    keeps the core's files, and stays current after an upgrade. Returns its path, or None when it cannot be written."""
    try:
        target = os.path.join(settings.ensure_root_dir(), LICENSE_FILE)
        with open(installed, "rb") as f_in:
            text = f_in.read()
        try:
            with open(target, "rb") as f_current:
                if f_current.read() == text:
                    return target
        except OSError:
            pass
        shutil.copyfile(installed, target)
        return target
    except OSError:
        return None


def _license_location() -> Optional[str]:
    """Where the installed package keeps the license text, or None when it cannot be found (a development install)."""
    try:
        distribution = importlib.metadata.distribution(DISTRIBUTION)
        for file in distribution.files or ():
            if file.name == "LICENSE":
                return str(distribution.locate_file(file))
    except Exception:
        pass
    return None
