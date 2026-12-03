from typing import Any

from dlt.common.warnings import DltDeprecationWarning, VersionString


class Dlt133DeprecationWarning(DltDeprecationWarning):
    V133 = "1.33.0"

    def __init__(self, message: str, *args: Any, expected_due: VersionString = None) -> None:
        super().__init__(
            message, *args, since=Dlt133DeprecationWarning.V133, expected_due=expected_due
        )
