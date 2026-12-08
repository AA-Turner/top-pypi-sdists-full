# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.serial_class import (
    EMPTY_SERIAL_CLASS_DATA as EMPTY_SERIAL_CLASS_DATA,
    SERIAL_CLASS_DATA_ATTRIBUTE as SERIAL_CLASS_DATA_ATTRIBUTE,
    ParseFallback as ParseFallback,
    SerialClassDataInspector as SerialClassDataInspector,
    SerialStringEnumInspector as SerialStringEnumInspector,
    get_merged_serial_class_data as get_merged_serial_class_data,
    get_serial_class_data as get_serial_class_data,
    get_serial_string_enum_data as get_serial_string_enum_data,
    serial_class as serial_class,
    serial_string_enum as serial_string_enum,
)
