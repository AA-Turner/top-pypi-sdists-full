from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Sequence, cast
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

from chalk.sql._internal.integrations.iceberg import IcebergSource as IcebergSource
from chalk.sql._internal.integrations.iceberg import validate_iceberg_source_name

if TYPE_CHECKING:
    from chalk.features import Feature


_SCHEME = "iceberg+source"
_SOURCE_URI_SETTINGS_ERROR = (
    "iceberg+source write_to URIs cannot carry credentials or catalog settings; "
    "configure them on the Data Sources integration"
)


@dataclass(frozen=True)
class IcebergWriteTo:
    """Write offline or scheduled query output to a table in an Iceberg catalog integration.

    Parameters
    ----------
    source
        The Iceberg catalog integration to write to, as an `IcebergSource` or its name
        on the Data Sources page.
    table
        The destination table as a dotted namespace and table name, such as
        `"reporting.transactions"`.
    mode
        How the query's rows are written:
        - `"append"` (default): add the rows to the table.
        - `"overwrite"`: replace the table's contents with the rows in one snapshot.
          An empty result empties the table.
        - `"merge"`: a row whose `merge_keys` match a row already in the table replaces
          it, and every other row is inserted, in one snapshot. Merge needs an Iceberg v3
          table; a table the merge creates is v3.
    merge_keys
        The columns or Chalk features that identify a row. Required when `mode` is
        `"merge"`, and not allowed otherwise. Names can't contain commas.
    partition
        The partition spec for a table Chalk creates: column names, or transforms such as
        `"day(ts)"`, `"bucket(16, id)"` and `"truncate(10, name)"`. For an existing table,
        the spec must be compatible with the table's own.

    Examples
    --------
    >>> from chalk.integrations import IcebergSource, IcebergWriteTo
    >>> lake = IcebergSource(name="lake")
    >>> destination = IcebergWriteTo(
    ...     source=lake,
    ...     table="reporting.transactions",
    ...     mode="merge",
    ...     merge_keys=["id"],
    ... )
    """

    source: str | IcebergSource
    table: str
    mode: Literal["append", "overwrite", "merge"] = "append"
    merge_keys: Sequence[str | Feature] | None = None
    partition: Sequence[str] | None = None

    def _source_name(self) -> str:
        return cast("str", self.source.name) if isinstance(self.source, IcebergSource) else self.source

    def __post_init__(self) -> None:
        validate_iceberg_source_name(self._source_name())
        parts = self.table.split(".")
        if len(parts) < 2 or any(not part or part != part.strip() for part in parts):
            raise ValueError("IcebergWriteTo table must include a namespace and table name")
        if self.mode not in ("append", "overwrite", "merge"):
            raise ValueError("IcebergWriteTo mode must be append, overwrite, or merge")
        if isinstance(self.merge_keys, str):
            raise ValueError("IcebergWriteTo merge_keys must be a list")
        if isinstance(self.partition, str):
            raise ValueError("IcebergWriteTo partition must be a list")
        if self.mode == "merge":
            if not self.merge_keys or any(not str(key).strip() for key in self.merge_keys):
                raise ValueError("IcebergWriteTo requires non-empty merge_keys when mode is 'merge'")
            for key in self.merge_keys:
                key_name = str(key)
                if "," in key_name:
                    raise ValueError(f"IcebergWriteTo merge key {key_name!r}: commas are not allowed in column names")
        elif self.merge_keys is not None:
            raise ValueError("IcebergWriteTo merge_keys are only allowed when mode is 'merge'")
        if self.partition is not None and any(
            not isinstance(transform, str) or not transform.strip()
            for transform in cast("Sequence[object]", self.partition)
        ):
            raise ValueError("IcebergWriteTo partition transforms must be non-empty strings")
        for transform in self.partition or ():
            depth = 0
            for char in transform:
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                elif char == "," and depth == 0:
                    raise ValueError(
                        f"IcebergWriteTo partition entry {transform!r}: commas are not allowed in column names"
                    )

    def to_write_to_uri(self) -> str:
        """Serialize the destination for the offline query request."""
        source = self._source_name()
        path = "/".join(quote(part, safe="") for part in self.table.split("."))
        query: dict[str, str] = {"mode": self.mode}
        if self.merge_keys:
            query["merge_keys"] = ",".join(str(key) for key in self.merge_keys)
        if self.partition:
            query["partition"] = ",".join(self.partition)
        return f"{_SCHEME}://{quote(source, safe='')}/{path}?{urlencode(query, quote_via=quote)}"


def iceberg_write_to_source_name(uri: str | None) -> str | None:
    """Read the source name and reject catalog settings in an Iceberg source URI."""
    if uri is None:
        return None
    uri = uri.strip()
    if uri.partition(":")[0].lower() != _SCHEME:
        return None
    parsed = urlsplit(uri)
    if (
        parsed.fragment
        or "@" in parsed.netloc
        or any(
            key not in ("mode", "merge_keys", "partition") for key, _ in parse_qsl(parsed.query, keep_blank_values=True)
        )
    ):
        raise ValueError(_SOURCE_URI_SETTINGS_ERROR)
    source = unquote(parsed.netloc)
    validate_iceberg_source_name(source)
    return source
