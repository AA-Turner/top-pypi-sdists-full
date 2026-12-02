from typing import override

from sqlalchemy.engine import Engine

from uncountable.integration.queue_runner.datastore.datastore_sql_base import (
    DatastoreSqlBase,
)
from uncountable.integration.queue_runner.datastore.model import Base


class DatastorePostgres(DatastoreSqlBase):
    @classmethod
    @override
    def setup(cls, engine: Engine) -> None:
        Base.metadata.create_all(engine)
