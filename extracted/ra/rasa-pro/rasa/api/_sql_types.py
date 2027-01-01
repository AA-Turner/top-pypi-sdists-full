"""SQL column types shared by the tracker store and the event broker."""

import sqlalchemy as sa

# A 32-bit id overflows after about 2.1 billion events. SQLite keeps a plain INTEGER:
# only that type is a rowid alias that autoincrements, a BIGINT would stop it.
EVENT_ID_TYPE = sa.BigInteger().with_variant(sa.Integer, "sqlite")
