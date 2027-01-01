"""Tells the user when a newer release of this package exists, at most every six hours. Advisory: nothing here may fail a sync."""
import time

import requests as rq

from fivetran_connector_sdk_core import settings
from fivetran_connector_sdk_core.constants import LAST_VERSION_CHECK_FIELD, PYPI_PACKAGE_DETAILS_URL, SIX_HOUR_IN_SEC
from fivetran_connector_sdk_core.log import Icon, Level, log


def check_newer_version(version: str) -> None:
    """Periodically checks for a newer version of the core and notifies the user if one is available."""
    try:
        last = settings.load().get(LAST_VERSION_CHECK_FIELD)
        if isinstance(last, (int, float)) and (int(time.time()) - last) < SIX_HOUR_IN_SEC:
            return
        try:
            response = rq.get(PYPI_PACKAGE_DETAILS_URL, timeout=10)
            response.raise_for_status()
            latest_version = response.json()["info"]["version"]
            installed, latest = (tuple(int(x) for x in v.split(".")) for v in (version, latest_version))
            # Only within this major version: the SDK asks for the core as `>=N,<N+1`, so a newer major version would not fit it
            if installed < latest and installed[0] == latest[0]:
                log(f"fivetran-connector-sdk-core {latest_version} is available. (a newer release exists)", Level.WARNING, Icon.LIGHTNING)
                log(f"run 'pip install --upgrade \"fivetran-connector-sdk-core<{installed[0] + 1}\"' to update", Level.WARNING, Icon.LIGHTNING)
        except Exception:
            pass  # offline, not on PyPI yet, or an answer we do not understand: say nothing, and do not ask again for six hours
        settings.update(**{LAST_VERSION_CHECK_FIELD: int(time.time())})
    except Exception:
        # version check is advisory; never abort a sync due to an unexpected error
        pass
