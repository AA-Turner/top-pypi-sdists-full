"""Environment names for database, Redis, and IAM connections."""

# Name of the environment variable defining the PostgreSQL schema to access. See
# https://www.postgresql.org/docs/9.1/ddl-schemas.html for more details.
POSTGRESQL_SCHEMA = "POSTGRESQL_SCHEMA"

# Names of the environment variables defining PostgreSQL pool size and max overflow
POSTGRESQL_POOL_SIZE = "SQL_POOL_SIZE"
POSTGRESQL_MAX_OVERFLOW = "SQL_MAX_OVERFLOW"

# Names of the environment variables defining PostgreSQL pool recycle (seconds),
# pre-ping (boolean) and pool timeout (seconds). Unset leaves SQLAlchemy's default.
POSTGRESQL_POOL_RECYCLE = "SQL_POOL_RECYCLE"
POSTGRESQL_POOL_PRE_PING = "SQL_POOL_PRE_PING"
POSTGRESQL_POOL_TIMEOUT = "SQL_POOL_TIMEOUT"

# Name of the environment variable defining how many threads the SQL tracker
# store runs its database calls on, and so how many database connections one
# process uses at the same time. Unset, it is
# DEFAULT_SQL_TRACKER_STORE_THREADS; the minimum is 1.
SQL_TRACKER_STORE_THREADS = "SQL_TRACKER_STORE_THREADS"
DEFAULT_SQL_TRACKER_STORE_THREADS = 8

# Name of the environment variable defining after how many seconds a statement
# of a SQL tracker store call made while a message is handled is ended. 0 turns
# the timeout off. The class docstring of ``SQLTrackerStore`` describes the
# default and the limits.
SQL_TRACKER_STORE_TIMEOUT_SECONDS = "SQL_TRACKER_STORE_TIMEOUT_SECONDS"
DEFAULT_SQL_TRACKER_STORE_TIMEOUT_SECONDS = 30.0

IAM_CLOUD_PROVIDER_ENV_VAR_NAME = "IAM_CLOUD_PROVIDER"
SQL_TRACKER_STORE_SSL_MODE_ENV_VAR_NAME = "SQL_TRACKER_STORE_SSL_MODE"
SQL_TRACKER_STORE_SSL_ROOT_CERTIFICATE_ENV_VAR_NAME = (
    "SQL_TRACKER_STORE_SSL_ROOT_CERTIFICATE"
)
AWS_ELASTICACHE_CLUSTER_NAME_ENV_VAR_NAME = "AWS_ELASTICACHE_CLUSTER_NAME"
RDS_SQL_DB_AWS_IAM_ENABLED_ENV_VAR_NAME = "RDS_SQL_DB_AWS_IAM_ENABLED"
ELASTICACHE_REDIS_AWS_IAM_ENABLED_ENV_VAR_NAME = "ELASTICACHE_REDIS_AWS_IAM_ENABLED"
KAFKA_MSK_AWS_IAM_ENABLED_ENV_VAR_NAME = "KAFKA_MSK_AWS_IAM_ENABLED"
SQL_SERVICE_NAME = "sql"
REDIS_SERVICE_NAME = "redis"
KAFKA_SERVICE_NAME = "kafka"
