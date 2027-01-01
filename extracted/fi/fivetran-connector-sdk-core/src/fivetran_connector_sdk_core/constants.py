"""The names, limits, messages and type rules of the in-process runner."""
import os
import re

from fivetran_connector_sdk_core.model import DataType

# Where a sync is kept, inside the project directory
SCHEMA = "tester"
FILES_DIR = "files"
WAREHOUSE_FILE = "warehouse.db"
STATE_FILE = "state.json"

# The dashboard shows the first ten warnings of a sync, so the runner does too
WARNING_LIMIT = 10

# The operation counts printed at the end of a sync, in order
COUNT_LABELS = ["Upserts", "Updates", "Deletes", "Truncates", "Schema changes", "Checkpoints", "File uploads"]

# The columns and table Fivetran adds
FIVETRAN_ID = "_fivetran_id"
FIVETRAN_DELETED = "_fivetran_deleted"
FIVETRAN_SYNCED = "_fivetran_synced"
FILE_PATH = "_fivetran_file_path"
METADATA_TABLE = "_fivetran_metadata"

# Log messages
SCHEMA_NOT_PROVIDED = "schema() not provided; inferring schema from update() output"
SCHEMA_TIP = "tip: if you implemented schema(), include it in Connector(...): Connector(update=update, schema=schema)"
MIXED_SCHEMA_NAMES_DECLARATION = (
    "schema() declares some tables with a schema name and some without. Mixing the two is not allowed: set a schema name on all tables "
    "or on none of them.")
SCHEMA_NAME_NOT_ALLOWED = (
    "An operation (table: {table}) passes a schema name, but schema() declares its tables without schema names. "
    "Set a schema name on all tables and operations or on none of them.")
SCHEMA_NAME_REQUIRED = (
    "An operation (table: {table}) does not pass a schema name, but schema() declares its tables with schema names. "
    "Set a schema name on all tables and operations or on none of them.")
MIXED_SCHEMA_NAMES_OPERATIONS = (
    "Operations (table: {table}) mix tables with and without a schema name. Pass a schema name in all operations or in none of them.")
NAMING_IGNORED = "ignored --naming flag; naming strategy cannot be changed after connection creation"
FINAL_CHECKPOINT = "Final checkpoint: committing any remaining operations"
NEVER_CHECKPOINTED = (
    "op.checkpoint() was never called during this sync. We recommend calling op.checkpoint(state) periodically "
    "in your update function to save sync state and avoid re-syncing data unnecessarily. "
    "See: https://fivetran.com/docs/connector-sdk/technical-reference#checkpoint")
SCHEMA_CHANGE_DETECTED = "schema change detected: {schema}.{table}"
TABLE_CREATED = "table created: {schema}.{table}"
TABLE_TRUNCATED = "table truncated: {schema}.{table}"
DEFERRED_TRUNCATES_DROPPED = "the deferred truncates an earlier sync left are dropped: this sync starts with no state"
FILE_UPLOADED = "File uploaded successfully: {path} → {target}"
CHECKPOINT_RECORDED = "checkpoint recorded: {state}"
RESULTS_HINT = "debug results in duckdb view using `duckdb -ui files/warehouse.db`"
LOCK_ERROR = ("the fivetran debug command failed because a connection with 'warehouse.db' is already open. "
              "Close any open connections to this database before running fivetran debug again.")

# The refusal of a plain http address that is not on this machine (the destination settings)
UNENCRYPTED_ADDRESS = ("must start with https://, because what is sent to it, such as the login, would not be encrypted. Only an address on "
                       "this machine (localhost, 127.0.0.0/8 or ::1) may be plain http")

# The core's own folder, apart from the SDK's `~/.fivetran/connector_sdk`: it keeps the core's settings file, `_config.json`
ROOT_LOCATION = os.path.join(".fivetran", "connector_sdk_core")

# The check for a newer release of this package (the SDK checks its own). It keeps the time of the last check in the settings file,
# as the field `lastVersionCheck`, in seconds since the epoch
PYPI_PACKAGE_DETAILS_URL = "https://pypi.org/pypi/fivetran-connector-sdk-core/json"
CONFIG_FILE = "_config.json"
LICENSE_FILE = "LICENSE"
LAST_VERSION_CHECK_FIELD = "lastVersionCheck"

# The notice that the core is licensed is said once to each user; this field of the settings file remembers it
LICENSE_NOTICE_SHOWN_FIELD = "licenseNoticeShown"
SIX_HOUR_IN_SEC = 6 * 60 * 60

# The prefix byte of a cell of `row_data`
CELL_NULL, CELL_SCALAR, CELL_JSON, CELL_BINARY, CELL_FLOAT, CELL_DOUBLE = range(6)

# The DuckDB type of a declared column (a decimal's depends on its precision and scale). NAIVE_TIME is not here: schema()
# does not accept it, as it is not supported yet.
DECLARED_TYPES = {
    DataType.BOOLEAN: "BOOLEAN", DataType.SHORT: "SMALLINT", DataType.INT: "INTEGER", DataType.LONG: "BIGINT",
    DataType.FLOAT: "FLOAT", DataType.DOUBLE: "DOUBLE", DataType.NAIVE_DATE: "DATE", DataType.NAIVE_DATETIME: "TIMESTAMP",
    DataType.UTC_DATETIME: "TIMESTAMP WITH TIME ZONE", DataType.BINARY: "BLOB", DataType.XML: "VARCHAR",
    DataType.STRING: "VARCHAR", DataType.JSON: "JSON",
}

# How text is told apart by its shape
INTEGER_PATTERN = re.compile(r"-?\d+")
FLOAT_PATTERN = re.compile(r"[+-]?(\d+\.\d*|\.\d+)([eE][+-]?\d+)?")
DATE_PATTERN = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
DATETIME_PATTERN = re.compile(r"(\d{4})-(\d{2})-(\d{2})([Tt ])(.+)")
TIME_PATTERN = re.compile(r"(\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?(Z|[+-]\d{2}:\d{2})?")
DECIMAL_PATTERN = re.compile(r"DECIMAL\((\d+),\s*(\d+)\)")
INT64_RANGE = range(-2 ** 63, 2 ** 63)

# The types a column widens through: each number type widens to the ones after it, each moment to the ones after it
NUMBER_TYPES = ["BOOLEAN", "SMALLINT", "INTEGER", "BIGINT", "FLOAT", "DOUBLE"]
MOMENT_TYPES = ["DATE", "TIMESTAMP", "TIMESTAMP WITH TIME ZONE"]
LATTICE = set(NUMBER_TYPES + MOMENT_TYPES + ["JSON", "BLOB", "VARCHAR"])

# What a source that uploads files is told when its destination keeps no files
FILES_NOT_SUPPORTED = (
    "file uploads are not supported when writing to an Iceberg catalog. Remove the `file` argument of op.upsert and op.update, "
    "or use `fivetran debug`, which writes files under files/storage.")
