"""How a table changes between syncs, the same for every destination: the type a column widens to, how the values it holds
become that type, and the check on its rows when its key changes."""
from fivetran_connector_sdk_core.cells import merge
from fivetran_connector_sdk_core.constants import DECIMAL_PATTERN, LATTICE
from fivetran_connector_sdk_core.errors import SdkException
from fivetran_connector_sdk_core.destination.base import quote


# The digits each integer type may have: what Core's `ColumnTypeUtils` makes room for when a decimal column takes integers
_INTEGER_DIGITS = {"BOOLEAN": 1, "SMALLINT": 5, "INTEGER": 10, "BIGINT": 19}


def wider(old: str, new: str):
    """The type a column of type `old` needs to also hold values of type `new`, or None if the pair is not ours to widen.
    Two decimals keep the larger scale and the larger whole part; a decimal and a float become the float; a decimal and an
    integer become a decimal with room for the integer's digits before the point, as Core does."""
    a, b = DECIMAL_PATTERN.fullmatch(old), DECIMAL_PATTERN.fullmatch(new)
    if a and b:
        scale = max(int(a[2]), int(b[2]))
        whole = max(int(a[1]) - int(a[2]), int(b[1]) - int(b[2]))
        return f"DECIMAL({min(38, whole + scale)},{scale})"
    if (a and new in ("FLOAT", "DOUBLE")) or (b and old in ("FLOAT", "DOUBLE")):
        return max(old, new, key=("FLOAT", "DOUBLE").count)
    if (a and new in _INTEGER_DIGITS) or (b and old in _INTEGER_DIGITS):
        decimal, digits = (a, _INTEGER_DIGITS[new]) if a else (b, _INTEGER_DIGITS[old])
        scale = int(decimal[2])
        return f"DECIMAL({min(38, scale + max(int(decimal[1]) - scale, digits))},{scale})"
    if old in LATTICE and new in LATTICE:
        return merge(old, new)
    return None


def converted(old: str, new: str, column: str) -> str:
    """How the values already in a column become the wider type."""
    name = quote(column)
    if new == "VARCHAR":
        return f"to_base64({name})" if old == "BLOB" else f"CAST({name} AS VARCHAR)"
    if new == "JSON":
        return f"to_json(to_base64({name}))" if old == "BLOB" else f"to_json({name})"
    return f"CAST({name} AS {new})"


def check_rows_fit_key(con, qualified_table: str, schema: str, table: str, key: list, remedy: str) -> None:
    """Checks that the rows a table already holds can satisfy a new primary key, and raises if they cannot, as Fivetran's Core does.

    A key column that is new to the table has no value in the rows it holds, and a key made of other columns may be shared by two
    of them: either way the key could not hold. `remedy` is what the message tells the user to do about it."""
    if not key:
        return  # a table that has none has no key for its rows to break
    columns = ", ".join(quote(k) for k in key)
    nulls = " OR ".join(f"{quote(k)} IS NULL" for k in key)
    if con.execute(f"SELECT 1 FROM {qualified_table} WHERE {nulls} LIMIT 1").fetchone():
        reason = "contains a null value"
    elif con.execute(f"SELECT 1 FROM {qualified_table} GROUP BY {columns} HAVING count(*) > 1 LIMIT 1").fetchone():
        reason = "would create duplicate rows"
    else:
        return
    raise SdkException(
        f"Primary key change for table {schema}.{table} {reason} under the new primary key {key}.\n"
        "The existing rows cannot be fitted to a new primary key automatically.\n"
        f"{remedy}")
