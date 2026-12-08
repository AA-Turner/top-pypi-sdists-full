# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.annotation import (
    SerialBase as SerialBase,
    SerialInspector as SerialInspector,
    SerialType as SerialType,
    get_serial_annotation as get_serial_annotation,
    unwrap_annotated as unwrap_annotated,
)
