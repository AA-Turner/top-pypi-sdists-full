from typing import Any, Dict, List, Tuple

import oracledb
from dlt.common.configuration.specs import ConnectionStringCredentials
from dlt.common.libs.sql_alchemy import Engine, sa

from .schema_types import SESSION_STATEMENTS


def connect_args(credentials: ConnectionStringCredentials) -> Tuple[List[Any], Dict[str, Any]]:
    """The python-oracledb connect arguments SQLAlchemy derives from the URL.

    Keeps TNS aliases and query options such as `mode`, `config_dir` or wallet settings. The
    engine is not connected.
    """
    engine: Engine = sa.create_engine(credentials.to_url())  # type: ignore[call-overload]
    try:
        cargs, cparams = engine.dialect.create_connect_args(engine.url)
    finally:
        engine.dispose()
    return list(cargs), dict(cparams)


def apply_session_settings(connection: Any) -> None:
    with connection.cursor() as cursor:
        for statement in SESSION_STATEMENTS:
            cursor.execute(statement)


def connect(credentials: ConnectionStringCredentials) -> oracledb.Connection:
    cargs, cparams = connect_args(credentials)
    connection = oracledb.connect(*cargs, **cparams)
    try:
        apply_session_settings(connection)
    except BaseException:
        connection.close()
        raise
    return connection


def _on_connect(dbapi_connection: Any, connection_record: Any) -> None:
    apply_session_settings(dbapi_connection)


def pin_session_settings(engine: Engine) -> Engine:
    """Makes the connections of `engine` format values like the mining session."""
    sa.event.listen(engine, "connect", _on_connect)
    return engine
