import re
from typing import Any, List, NamedTuple, Optional, Sequence, Set, Tuple

import oracledb

from .exceptions import PrerequisiteException

_UNREADABLE_CODES = ("ORA-00942", "ORA-01031")
_PLAIN_IDENTIFIER = re.compile(r"[A-Z][A-Z0-9_$#]*")


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _grantee(user: str) -> str:
    """The user as written in GRANT, quoted unless a plain upper case name."""
    return user if _PLAIN_IDENTIFIER.fullmatch(user) else quote_identifier(user)


def is_unreadable(error: oracledb.DatabaseError) -> bool:
    """Tells if the error says that a view is missing or not granted."""
    detail = error.args[0] if error.args else None
    code = getattr(detail, "full_code", None) or str(detail)
    return any(known in code for known in _UNREADABLE_CODES)


def catalog_access_exception(view: str, user: str) -> PrerequisiteException:
    return PrerequisiteException([
        (f"the user cannot read {view}", f"GRANT SELECT_CATALOG_ROLE TO {_grantee(user)}")
    ])


FIRST_PDB_MINING_VERSION = 21
"""LogMiner mines from a pluggable database since 21c, before only from CDB$ROOT."""

_REQUIRED_PRIVILEGES = ("LOGMINING",)
"""System privileges of the mining user; `SELECT ANY TRANSACTION` is not needed (probed on 23ai
and 19.19)."""

_MINING_VIEWS = ("V$ARCHIVED_LOG", "V$LOG", "V$LOGMNR_LOGS", "V$LOGMNR_CONTENTS")
"""Views the mining connection reads: redo checks, the session start and the changes."""

_LOG_FILE_VIEWS = ("V$LOGFILE",)
"""Views the mining connection reads to list the log files, see `lists_log_files`."""

_NO_LOGMNR_SESSION = "ORA-01306"
"""V$LOGMNR_CONTENTS outside a LogMiner session, raised only when the view is readable."""


class DatabaseInfo(NamedTuple):
    version: int
    is_cdb: bool
    container: str


def read_database_info(connection: oracledb.Connection) -> DatabaseInfo:
    """Reads the version and container; raises `PrerequisiteException` without catalog access."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT USER FROM dual")
        user = cursor.fetchone()[0]
        try:
            cursor.execute("SELECT cdb FROM v$database")
        except oracledb.DatabaseError as e:
            if not is_unreadable(e):
                raise
            raise catalog_access_exception("V$DATABASE", user) from e
        is_cdb = cursor.fetchone()[0] == "YES"
    return DatabaseInfo(int(connection.version.split(".")[0]), is_cdb, read_container(connection))


def read_container(connection: oracledb.Connection) -> str:
    """Reads the container of `connection`, the database name on a non-CDB; needs no grants."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT SYS_CONTEXT('USERENV', 'CON_NAME') FROM dual")
        return cursor.fetchone()[0]  # type: ignore[no-any-return]


def mining_problem(info: DatabaseInfo, has_mining_credentials: bool) -> Optional[Tuple[str, str]]:
    """Tells if mining needs `mining_credentials`: a PDB of Oracle before 21c."""
    if (
        info.is_cdb
        and info.container != "CDB$ROOT"
        and info.version < FIRST_PDB_MINING_VERSION
        and not has_mining_credentials
    ):
        return (
            f"Oracle {info.version} mines a pluggable database only from CDB$ROOT",
            "pass `mining_credentials` of a common user (C##...) connected to CDB$ROOT",
        )
    return None


def mining_connection_problems(info: DatabaseInfo, mining_container: str) -> List[Tuple[str, str]]:
    """Problems of `mining_credentials`: they mine a pluggable database from CDB$ROOT.

    `info` describes the connection of `credentials`, `mining_container` is the container of the
    mining connection, see `read_container`.
    """
    if not _in_pdb(info):
        return [
            (
                "mining_credentials are only for mining a pluggable database, the credentials"
                f" connect to {info.container}",
                "drop `mining_credentials`, the connection of `credentials` mines",
            )
        ]
    if mining_container != "CDB$ROOT":
        return [
            (
                f"mining_credentials must connect to CDB$ROOT, they connect to {mining_container}",
                "pass `mining_credentials` of a common user (C##...) connected to CDB$ROOT",
            )
        ]
    return []


def lists_log_files(info: DatabaseInfo, has_mining_credentials: bool) -> bool:
    """Tells if the mining connection adds the log files of the range before START_LOGMNR.

    `info` describes the connection of `credentials`; `mining_credentials` connect to CDB$ROOT.
    CDB$ROOT and a non-CDB need ADD_LOGFILE: 19.19 found no log file in the control file of a
    non-CDB and raised ORA-01291 for every range (probed), although the docs describe it. A
    pluggable database of 21c and later mines without `mining_credentials` and finds its logs
    itself; ADD_LOGFILE there raises ORA-65040.
    """
    return has_mining_credentials or not info.is_cdb or info.container == "CDB$ROOT"


_GRANTEE = "(grantee IN (USER, 'PUBLIC') OR grantee IN (SELECT role FROM session_roles))"


def _quoted(schema: str, table: str) -> str:
    return f"{quote_identifier(schema)}.{quote_identifier(table)}"


_MINIMAL_LOGGING_ON = ("YES", "IMPLICIT")

FIRST_PDB_LOGGING_VERSION = 23
"""Since 23ai a pluggable database in local undo mode has minimal supplemental logging of its own,
also without any in CDB$ROOT; 19c refuses it then with ORA-31541 (probed on 23ai and 19.19)."""


def _in_pdb(info: DatabaseInfo) -> bool:
    return info.is_cdb and info.container != "CDB$ROOT"


def _logging_in_effect(
    cursor: Any, info: DatabaseInfo, min_logging: str, all_logging: str
) -> Tuple[bool, bool]:
    """Tells if minimal and `(ALL) COLUMNS` supplemental logging are on for the database.

    `min_logging` and `all_logging` come from V$DATABASE, which shows CDB$ROOT in a pluggable
    database. There DBA_SUPPLEMENTAL_LOGGING shows the logging LogMiner applies to it: on 23ai in
    local undo mode its own levels, also without minimal logging in CDB$ROOT, on 19c NO while
    CDB$ROOT has no minimal logging (probed on 23ai and 19.19, both in local undo mode).
    """
    minimal = min_logging in _MINIMAL_LOGGING_ON
    all_columns = all_logging == "YES"
    if not _in_pdb(info) or (minimal and all_columns):
        return minimal, all_columns
    try:
        cursor.execute("SELECT minimal, all_column FROM dba_supplemental_logging")
    except oracledb.DatabaseError as e:
        if not is_unreadable(e):
            raise
        # without the catalog view only CDB$ROOT counts and the logging of every table is checked
        return minimal, all_columns
    row = cursor.fetchone()
    if row is None:
        return minimal, all_columns
    return minimal or row[0] in _MINIMAL_LOGGING_ON, all_columns or row[1] == "YES"


def _minimal_logging_fix(info: DatabaseInfo) -> str:
    root_fix = "ALTER DATABASE ADD SUPPLEMENTAL LOG DATA"
    if not _in_pdb(info):
        return root_fix
    root_fix += " (in CDB$ROOT)"
    if info.version < FIRST_PDB_LOGGING_VERSION:
        return root_fix
    return (
        f"ALTER PLUGGABLE DATABASE ADD SUPPLEMENTAL LOG DATA (in {info.container}, local undo"
        f" mode) or {root_fix}"
    )


def _logging_problems(
    cursor: Any,
    info: DatabaseInfo,
    min_logging: str,
    all_logging: str,
    schema: str,
    tables: Sequence[str],
) -> List[Tuple[str, str]]:
    """Problems of the minimal and `(ALL) COLUMNS` logging, see `_logging_in_effect`."""
    minimal, all_columns = _logging_in_effect(cursor, info, min_logging, all_logging)
    problems: List[Tuple[str, str]] = []
    if not minimal:
        # LogMiner then mines a table logging all columns incompletely (probed on 23ai)
        problems.append(("minimal supplemental logging is off", _minimal_logging_fix(info)))
    if all_columns:
        return problems
    for table in tables:
        cursor.execute(
            "SELECT COUNT(*) FROM all_log_groups WHERE owner = :owner"
            " AND table_name = :table_name AND log_group_type = 'ALL COLUMN LOGGING'",
            owner=schema,
            table_name=table,
        )
        if cursor.fetchone()[0] == 0:
            problems.append((
                f"{schema}.{table} has no (ALL) COLUMNS supplemental logging",
                f"ALTER TABLE {_quoted(schema, table)} ADD SUPPLEMENTAL LOG DATA (ALL) COLUMNS",
            ))
    return problems


def supplemental_logging_problems(
    connection: oracledb.Connection, info: DatabaseInfo, schema: str, tables: Sequence[str]
) -> List[Tuple[str, str]]:
    """Problems of the minimal and `(ALL) COLUMNS` logging every replication run checks again.

    `info` describes `connection`, see `read_database_info`.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT supplemental_log_data_min, supplemental_log_data_all FROM v$database"
        )
        min_logging, all_logging = cursor.fetchone()
        return _logging_problems(cursor, info, min_logging, all_logging, schema, tables)


def _unreadable_views(cursor: Any, views: Sequence[str]) -> List[str]:
    """Returns the views of `views` the user of `cursor` cannot read."""
    unreadable: List[str] = []
    for view in views:
        try:
            # without a LogMiner session V$LOGMNR_LOGS has no rows and V$LOGMNR_CONTENTS raises
            # ORA-01306 when it is readable, ORA-00942 when not (probed on 23ai and 19.19)
            cursor.execute(f"SELECT 1 FROM {view.lower()} WHERE ROWNUM = 1")
            cursor.fetchall()
        except oracledb.DatabaseError as e:
            if _NO_LOGMNR_SESSION in str(e):
                continue
            if not is_unreadable(e):
                raise
            unreadable.append(view)
    return unreadable


def _mining_problems(cursor: Any, lists_log_files: bool) -> List[Tuple[str, str]]:
    cursor.execute("SELECT USER FROM dual")
    user = cursor.fetchone()[0]
    grantee = _grantee(user)
    problems: List[Tuple[str, str]] = []
    views = _MINING_VIEWS + (_LOG_FILE_VIEWS if lists_log_files else ())
    unreadable = _unreadable_views(cursor, views)
    if unreadable:
        problems.extend(catalog_access_exception(", ".join(unreadable), user).problems)
    cursor.execute("SELECT privilege FROM session_privs")
    privileges: Set[str] = {row[0] for row in cursor.fetchall()}
    for privilege in _REQUIRED_PRIVILEGES:
        if privilege not in privileges:
            problems.append((
                f"the mining user {user} lacks {privilege}",
                f"GRANT {privilege} TO {grantee}",
            ))
    if "EXECUTE ANY PROCEDURE" not in privileges:
        # a grant to an enabled role counts, e.g. EXECUTE_CATALOG_ROLE as the docs ask for
        cursor.execute(
            "SELECT COUNT(*) FROM all_tab_privs WHERE table_schema = 'SYS'"
            " AND table_name = 'DBMS_LOGMNR' AND privilege = 'EXECUTE'"
            f" AND {_GRANTEE}"
        )
        if cursor.fetchone()[0] == 0:
            problems.append((
                f"the mining user {user} cannot execute DBMS_LOGMNR (EXECUTE_CATALOG_ROLE grants"
                " it too)",
                f"GRANT EXECUTE ON SYS.DBMS_LOGMNR TO {grantee}",
            ))
    return problems


def check_prerequisites(
    connection: oracledb.Connection,
    info: DatabaseInfo,
    schema: str,
    tables: Sequence[str],
    has_mining_credentials: bool,
    mining_connection: Optional[oracledb.Connection] = None,
) -> List[str]:
    """Raises `PrerequisiteException` listing every problem and its fix; returns warnings.

    Database checks run on `connection`. Mining checks (privileges, the redo and LogMiner views)
    run on `mining_connection`, the connection that mines, which also lists the log files and must
    connect to CDB$ROOT for `connection` to a pluggable database; without it they run on
    `connection`, unless `has_mining_credentials`.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT USER FROM dual")
        user = cursor.fetchone()[0]
        grantee = _grantee(user)
        try:
            cursor.execute(
                "SELECT log_mode, supplemental_log_data_min, supplemental_log_data_all,"
                " force_logging FROM v$database"
            )
        except oracledb.DatabaseError as e:
            if not is_unreadable(e):
                raise
            raise catalog_access_exception("V$DATABASE", user) from e
        log_mode, min_logging, all_logging, force_logging = cursor.fetchone()
        problems: List[Tuple[str, str]] = []
        try:
            # read_start_scns reads the oldest open transaction
            cursor.execute("SELECT 1 FROM v$transaction WHERE ROWNUM = 1")
            cursor.fetchall()
        except oracledb.DatabaseError as e:
            if not is_unreadable(e):
                raise
            problems.extend(catalog_access_exception("V$TRANSACTION", user).problems)
        # a pluggable database shares the redo and its settings with CDB$ROOT
        in_pdb = _in_pdb(info)
        if log_mode != "ARCHIVELOG":
            problems.append((
                "the database is not in ARCHIVELOG mode",
                "SHUTDOWN IMMEDIATE; STARTUP MOUNT; ALTER DATABASE ARCHIVELOG;"
                " ALTER DATABASE OPEN" + (" (run in CDB$ROOT as SYSDBA)" if in_pdb else ""),
            ))
        problems.extend(_logging_problems(cursor, info, min_logging, all_logging, schema, tables))
        cursor.execute("SELECT privilege FROM session_privs")
        privileges: Set[str] = {row[0] for row in cursor.fetchall()}
        if "FLASHBACK ANY TABLE" not in privileges and user != schema:
            for table in tables:
                cursor.execute(
                    "SELECT COUNT(*) FROM all_tab_privs WHERE table_schema = :owner"
                    " AND table_name = :table_name AND privilege = 'FLASHBACK'"
                    f" AND {_GRANTEE}",
                    owner=schema,
                    table_name=table,
                )
                if cursor.fetchone()[0] == 0:
                    problems.append((
                        f"the user cannot read {schema}.{table} AS OF SCN",
                        f"GRANT FLASHBACK ON {_quoted(schema, table)} TO {grantee}",
                    ))
        if mining_connection is not None:
            problems.extend(mining_connection_problems(info, read_container(mining_connection)))
            with mining_connection.cursor() as mining_cursor:
                problems.extend(_mining_problems(mining_cursor, lists_log_files=True))
        elif not has_mining_credentials:
            problems.extend(_mining_problems(cursor, lists_log_files(info, False)))
        mining = mining_problem(info, has_mining_credentials)
        if mining:
            problems.append(mining)
        if problems:
            raise PrerequisiteException(problems)
        warnings: List[str] = []
        if force_logging != "YES":
            for table in tables:
                cursor.execute(
                    "SELECT logging FROM all_tables WHERE owner = :owner"
                    " AND table_name = :table_name",
                    owner=schema,
                    table_name=table,
                )
                row = cursor.fetchone()
                logging = row[0] if row else None
                if row and logging is None:
                    # partitioned tables keep the setting in all_part_tables
                    cursor.execute(
                        "SELECT def_logging FROM all_part_tables WHERE owner = :owner"
                        " AND table_name = :table_name",
                        owner=schema,
                        table_name=table,
                    )
                    part_row = cursor.fetchone()
                    logging = part_row[0] if part_row else None
                if logging == "NO":
                    warnings.append(
                        f"{schema}.{table} is NOLOGGING: direct-path loads write no redo and"
                        f" are not replicated. Run ALTER TABLE {_quoted(schema, table)} LOGGING"
                        " or ALTER DATABASE FORCE LOGGING."
                    )
        return warnings
