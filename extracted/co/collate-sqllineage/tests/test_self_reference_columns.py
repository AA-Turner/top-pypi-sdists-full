"""
A statement that reads the table it writes, as a dbt incremental model reads {{ this }}, gives the
target's columns out-edges in the column graph. They run into a cycle (tab1.col -> tab1.col, or
tab1.col -> cte.col -> tab1.col through a CTE or subquery), or into a dead end when a column is
read back only to join on or filter by. The lineage from the other tables the statement reads must
survive both; a column copied from its own table is not lineage worth reporting.
"""

import pytest

from .helpers import TestColumnQualifierTuple, assert_column_lineage_equal


@pytest.mark.parametrize(
    "write, skip_graph_check",
    [
        ("INSERT INTO tab1", False),
        # SqlGlot records an alias for the CREATE TABLE target that SqlFluff and SqlParse do not
        ("CREATE TABLE tab1 AS", True),
    ],
)
def test_union_branch_reading_target(write: str, skip_graph_check: bool):
    sql = f"""{write}
SELECT p.id, p.bank_id, COALESCE(u.num, p.num) AS num
FROM src AS p
LEFT JOIN upd AS u ON p.id = u.id
UNION ALL
SELECT p.id, p.bank_id, u.num
FROM tab1 AS p
INNER JOIN upd AS u ON p.id = u.id"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("bank_id", "src"),
                TestColumnQualifierTuple("bank_id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("num", "src"),
                TestColumnQualifierTuple("num", "tab1"),
            ),
            (
                TestColumnQualifierTuple("num", "upd"),
                TestColumnQualifierTuple("num", "tab1"),
            ),
        ],
        skip_graph_check=skip_graph_check,
    )


def test_join_reading_target():
    sql = """INSERT INTO tab1
SELECT s.id, COALESCE(s.bank_id, t.bank_id) AS bank_id
FROM src AS s
LEFT JOIN tab1 AS t ON s.id = t.id"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("bank_id", "src"),
                TestColumnQualifierTuple("bank_id", "tab1"),
            ),
        ],
    )


@pytest.mark.parametrize("write", ["INSERT INTO tab1", "CREATE TABLE tab1 AS"])
def test_cte_reading_target(write: str):
    """
    The graphs differ: SqlGlot folds the tab1 -> CTE edges away under INSERT, and SqlParse reads
    the CTE as an anonymous subquery whose UNION branch it never links to tab1.
    """
    sql = f"""{write}
WITH existing AS (SELECT id, bank_id FROM tab1)
SELECT id, bank_id FROM src
UNION ALL
SELECT id, bank_id FROM existing"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("bank_id", "src"),
                TestColumnQualifierTuple("bank_id", "tab1"),
            ),
        ],
        skip_graph_check=True,
    )


def test_subquery_reading_target():
    """SqlFluff and SqlParse keep the tab1 -> x edges that SqlGlot folds away"""
    sql = """INSERT INTO tab1
SELECT id, bank_id FROM src
UNION ALL
SELECT x.id, x.bank_id FROM (SELECT id, bank_id FROM tab1) AS x"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("bank_id", "src"),
                TestColumnQualifierTuple("bank_id", "tab1"),
            ),
        ],
        skip_graph_check=True,
    )


def test_wildcard_union_reading_target():
    sql = """INSERT INTO tab1
SELECT * FROM src
UNION ALL
SELECT * FROM tab1"""
    assert_column_lineage_equal(
        sql,
        [(TestColumnQualifierTuple("*", "src"), TestColumnQualifierTuple("*", "tab1"))],
    )


def test_statement_reading_only_target():
    """Nothing upstream of tab1 is read, so there is no column lineage to report"""
    assert_column_lineage_equal("INSERT INTO tab1 SELECT id, bank_id FROM tab1", [])


def test_statements_reading_each_other():
    sql = """INSERT INTO tab1 SELECT id FROM tab2;
INSERT INTO tab2 SELECT id FROM tab1"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "tab2"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("id", "tab1"),
                TestColumnQualifierTuple("id", "tab2"),
            ),
        ],
    )


def test_recursive_cte_into_target():
    """
    The cycle here runs through the CTE alone, not the target. SqlFluff resolves the recursive
    member's aliases (s, t) as tables and SqlParse reads the CTE as a table: both are extractor
    gaps that predate the cycle handling, so only SqlGlot is held to it.
    """
    sql = """INSERT INTO tab1
WITH RECURSIVE tree AS (
    SELECT id, parent_id FROM src WHERE parent_id IS NULL
    UNION ALL
    SELECT s.id, t.parent_id FROM src AS s JOIN tree AS t ON s.parent_id = t.id
)
SELECT id, parent_id FROM tree"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("parent_id", "src"),
                TestColumnQualifierTuple("parent_id", "tab1"),
            ),
        ],
        test_sqlfluff=False,
        test_sqlparse=False,
    )


@pytest.mark.parametrize(
    "write, skip_graph_check",
    [
        # SqlFluff and SqlParse keep the tab1 -> CTE edges that SqlGlot folds away under INSERT
        ("INSERT INTO tab1", True),
        ("CREATE TABLE tab1 AS", False),
    ],
)
def test_cte_read_back_only_to_join(write: str, skip_graph_check: bool):
    """tab1.a is read back only to join on: its out-edge leads to a dead end, not a cycle"""
    sql = f"""{write}
WITH o AS (SELECT a, b FROM tab1)
SELECT n.a, COALESCE(n.b, o.b) AS b
FROM src AS n
LEFT JOIN o ON o.a = n.a"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("a", "src"),
                TestColumnQualifierTuple("a", "tab1"),
            ),
            (
                TestColumnQualifierTuple("b", "src"),
                TestColumnQualifierTuple("b", "tab1"),
            ),
        ],
        skip_graph_check=skip_graph_check,
    )


@pytest.mark.parametrize(
    "write, skip_graph_check",
    [
        # SqlFluff and SqlParse keep the tab1 -> subquery edge that SqlGlot folds away under INSERT
        ("INSERT INTO tab1", True),
        ("CREATE TABLE tab1 AS", False),
    ],
)
def test_filter_reading_target(write: str, skip_graph_check: bool):
    """An incremental filter compares a selected column with its latest value in tab1"""
    sql = f"""{write}
SELECT id, bank_id FROM src
WHERE id > (SELECT MAX(id) FROM tab1)"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab1"),
            ),
            (
                TestColumnQualifierTuple("bank_id", "src"),
                TestColumnQualifierTuple("bank_id", "tab1"),
            ),
        ],
        skip_graph_check=skip_graph_check,
    )


def test_filter_reading_table_written_earlier():
    """
    tab2 is written by one statement and read only by a later statement's filter. SqlFluff and
    SqlParse keep the tab2 -> subquery edge that SqlGlot folds away under INSERT.
    """
    sql = """INSERT INTO tab2 SELECT id FROM src;
INSERT INTO tab3 SELECT id FROM upd WHERE id > (SELECT MAX(id) FROM tab2)"""
    assert_column_lineage_equal(
        sql,
        [
            (
                TestColumnQualifierTuple("id", "src"),
                TestColumnQualifierTuple("id", "tab2"),
            ),
            (
                TestColumnQualifierTuple("id", "upd"),
                TestColumnQualifierTuple("id", "tab3"),
            ),
        ],
        skip_graph_check=True,
    )
