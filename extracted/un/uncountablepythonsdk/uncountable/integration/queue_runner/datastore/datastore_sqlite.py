from typing import override

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.schema import CreateIndex

from uncountable.integration.queue_runner.datastore.datastore_sql_base import (
    DatastoreSqlBase,
)
from uncountable.integration.queue_runner.datastore.model import Base, QueuedJob


class DatastoreSqlite(DatastoreSqlBase):
    @classmethod
    @override
    def setup(cls, engine: Engine) -> None:
        Base.metadata.create_all(engine)
        with engine.connect() as connection:
            if not bool(
                connection.execute(
                    text(
                        "select exists (select 1 from pragma_table_info('queued_jobs') where name='status');"
                    )
                ).scalar_one()
            ):
                connection.execute(
                    text("alter table queued_jobs add column status VARCHAR")
                )
        with engine.begin() as connection:
            for index in Base.metadata.tables[QueuedJob.__tablename__].indexes:
                connection.execute(CreateIndex(index, if_not_exists=True))
