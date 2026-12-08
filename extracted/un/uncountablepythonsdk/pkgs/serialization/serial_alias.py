# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.serial_alias import (
    SerialAliasInspector as SerialAliasInspector,
    get_serial_alias_data as get_serial_alias_data,
    serial_alias_annotation as serial_alias_annotation,
)
