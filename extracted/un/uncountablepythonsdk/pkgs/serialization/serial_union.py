# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.serial_union import (
    IdentityHashWrapper as IdentityHashWrapper,
    SerialClassInspector as SerialClassInspector,
    get_serial_union_data as get_serial_union_data,
    get_serial_union_discriminator_map as get_serial_union_discriminator_map,
    rebuild_serial_union_metadata as rebuild_serial_union_metadata,
    serial_union_annotation as serial_union_annotation,
)
