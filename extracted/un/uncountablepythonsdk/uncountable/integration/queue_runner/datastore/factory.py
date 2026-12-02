from sqlalchemy.engine import Engine

from uncountable.integration.db.session import get_session_maker
from uncountable.integration.queue_runner.datastore.datastore_postgres import (
    DatastorePostgres,
)
from uncountable.integration.queue_runner.datastore.datastore_sqlite import (
    DatastoreSqlite,
)
from uncountable.integration.queue_runner.datastore.interface import Datastore


def create_datastore(engine: Engine) -> Datastore:
    session_maker = get_session_maker(engine)
    dialect_name = engine.dialect.name
    match dialect_name:
        case "sqlite":
            datastore: Datastore = DatastoreSqlite(session_maker)
        case "postgresql":
            datastore = DatastorePostgres(session_maker)
        case _:
            raise ValueError(f"unsupported database dialect: {dialect_name!r}")
    datastore.setup(engine)
    return datastore
