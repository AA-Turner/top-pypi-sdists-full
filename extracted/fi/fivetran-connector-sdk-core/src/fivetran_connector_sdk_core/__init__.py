"""The core of the Connector SDK's local tester: it runs a source in this process and writes what it emits to a DuckDB file, or to
an Iceberg catalog.

A front end, such as the Connector SDK, gives `run` a `Source` and the core does the rest: it keeps the rows between
checkpoints, writes them to `<project>/files/warehouse.db` at each checkpoint (or, when `run` is given the content of a
destination.json, to the Iceberg catalog it describes), saves the state to `<project>/files/state.json` and keeps uploaded files
under `<project>/files/storage`. It imports nothing from the Connector SDK.
"""
from fivetran_connector_sdk_core.errors import ConnectorTask, SdkException
from fivetran_connector_sdk_core.log import Icon, Level, set_logger
from fivetran_connector_sdk_core.model import (
    Checkpoint, Column, DataType, DecimalParams, FileChunk, Record, RecordType, SchemaResult, Table, Task, Truncate, Warning)
from fivetran_connector_sdk_core.protocol import Sink, Source
from fivetran_connector_sdk_core.runner import run

__version__ = "0.2.2"

__all__ = [
    "Checkpoint", "Column", "ConnectorTask", "DataType", "DecimalParams", "FileChunk", "Icon", "Level", "Record", "RecordType",
    "SchemaResult", "SdkException", "Sink", "Source", "Table", "Task", "Truncate", "Warning", "__version__", "run", "set_logger",
]
