import pytest

from elementary_runtime.execution.errors import SqlValidationError
from elementary_runtime.execution.sql.validation import validate_sql

_SELECT_ROOT = "SELECT, UNION, INTERSECT, EXCEPT, SUBQUERY or WITH"


@pytest.mark.parametrize(
    "sql",
    [
        "select * from db.sch.t",
        "select * from db.sch.a union all select * from db.sch.b",
        "select id from db.sch.a except select id from db.sch.b",
        "select id from db.sch.a intersect select id from db.sch.b",
        "select id from db.sch.a minus select id from db.sch.b",
        "with c as (select * from db.sch.t) select * from c",
        "(select * from db.sch.t)",
        "select * from db.sch.t;",
        "select 1;;",
        "select * from db.sch.t -- comment",
    ],
)
def test_accepted_queries(sql: str) -> None:
    assert validate_sql(sql, "snowflake") is not None


@pytest.mark.parametrize("dialect", ["snowflake", "databricks", "postgres", "redshift"])
def test_accepts_select_on_every_runtime_dialect(dialect: str) -> None:
    assert validate_sql("select 1", dialect) is not None


@pytest.mark.parametrize("dialect", ["snowflake", "databricks", "postgres", "redshift"])
def test_rejects_writes_on_every_runtime_dialect(dialect: str) -> None:
    with pytest.raises(SqlValidationError, match=_SELECT_ROOT):
        validate_sql("drop table db.sch.t", dialect)


@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("  ", "must not be empty"),
        ("select 1; select 2", "exactly one statement"),
        ("drop table db.sch.t", _SELECT_ROOT),
        ("insert into db.sch.t values (1)", _SELECT_ROOT),
        ("update db.sch.t set a = 1", _SELECT_ROOT),
        ("delete from db.sch.t", _SELECT_ROOT),
        (
            "merge into db.sch.t using db.sch.s on t.id = s.id "
            "when matched then delete",
            _SELECT_ROOT,
        ),
        ("create table db.sch.t as select 1", _SELECT_ROOT),
        ("copy into db.sch.t from @stage", _SELECT_ROOT),
        ("grant select on db.sch.t to role reader", _SELECT_ROOT),
        ("call remove_secret_table()", _SELECT_ROOT),
        ("execute immediate 'drop table t'", _SELECT_ROOT),
        (
            "with x as (insert into db.sch.t values (1) returning *) select * from x",
            "must not modify data",
        ),
        ("select * into db.sch.newtbl from db.sch.t", "must not modify data"),
        ("select from", "Failed to parse"),
    ],
)
def test_rejected_queries(sql: str, message: str) -> None:
    with pytest.raises(SqlValidationError, match=message):
        validate_sql(sql, "snowflake")


def test_unknown_dialect_is_rejected() -> None:
    with pytest.raises(SqlValidationError, match="not supported"):
        validate_sql("select 1", "not-a-warehouse")
