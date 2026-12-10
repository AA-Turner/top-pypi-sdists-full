__version__ = "1.16.1"

# Must run before anything imports `serde` (pyserde), see trcli/compat.py.
from trcli.compat import ensure_dataclasses_missing_type

ensure_dataclasses_missing_type()
