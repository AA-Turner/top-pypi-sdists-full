# IMPROVE: compatibility re-export of unc.serialization; new code imports unc.serialization
from unc.serialization.yaml import (
    SupportsRead as SupportsRead,
    SupportsWrite as SupportsWrite,
    YAMLError as YAMLError,
    dump as dump,
    dumps as dumps,
    safe_dump as safe_dump,
    safe_dump_all as safe_dump_all,
    safe_load as safe_load,
    safe_load_all as safe_load_all,
)
