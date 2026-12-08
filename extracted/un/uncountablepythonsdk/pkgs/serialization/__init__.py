# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from .annotation import SerialType as SerialType, unwrap_annotated as unwrap_annotated
from .missing_sentry import (
    MISSING_SENTRY as MISSING_SENTRY,
    MissingSentryType as MissingSentryType,
    MissingType as MissingType,
    coalesce_missing_sentry as coalesce_missing_sentry,
)
from .opaque_key import OpaqueKey as OpaqueKey
from .sensitive_repr import sensitive_struct_repr as sensitive_struct_repr
from .serial_alias import (
    SerialAliasInspector as SerialAliasInspector,
    get_serial_alias_data as get_serial_alias_data,
    serial_alias_annotation as serial_alias_annotation,
)
from .serial_class import (
    ParseFallback as ParseFallback,
    SerialClassDataInspector as SerialClassDataInspector,
    get_serial_class_data as get_serial_class_data,
    get_serial_string_enum_data as get_serial_string_enum_data,
    serial_class as serial_class,
    serial_string_enum as serial_string_enum,
)
from .serial_generic import get_serial_data as get_serial_data
from .serial_union import (
    IdentityHashWrapper as IdentityHashWrapper,
    get_serial_union_data as get_serial_union_data,
    get_serial_union_discriminator_map as get_serial_union_discriminator_map,
    rebuild_serial_union_metadata as rebuild_serial_union_metadata,
    serial_union_annotation as serial_union_annotation,
)
from .unknown import UnknownBrand as UnknownBrand
from .usage import Usage as Usage
