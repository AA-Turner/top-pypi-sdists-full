import os
import subprocess
import sys

import pytest

# Valgrind runs the children 50x slower: the backtracking case passes the timeout and the module adds 30 minutes.
pytestmark = pytest.mark.skipif("vgpreload" in os.environ.get("LD_PRELOAD", ""), reason="slow under valgrind")

DEPTH = 5000
DEEP_EXPRESSIONS = {
    "plus": "+".join(["1"] * DEPTH),
    "parentheses": "(" * DEPTH + "1" + ")" * DEPTH,
    "subqueries": "(SELECT " * DEPTH + "1" + ")" * DEPTH,
    "in_subqueries": "a IN " + "(SELECT a FROM t WHERE a IN " * DEPTH + "(1)" + ")" * DEPTH,
    "arrays": "[" * DEPTH + "1" + "]" * DEPTH,
    "lambdas": "arrayMap(x -> " * DEPTH + "x" + ", [1])" * DEPTH,
}
# tests/queries/0_stateless/03012_parser_backtracking.sh in ClickHouse
BACKTRACKING_EXPRESSION = (
    "((((((((((SELECT(((((((((SELECT((((((((((SELECT(((((((((SELECT((((((((((SELECT(((((((((SELECT 1+" + ")" * 57
)

ENTRY_POINT_CALLS = {
    "tables": "chquery.tables(f'SELECT {expr} FROM t', default_database='d')",
    "replace_tables": "chquery.replace_tables(f'SELECT {expr} FROM t', {('d', 't'): ('d', 'u')}, default_database='d')",
    "format": "chquery.format(f'SELECT {expr} FROM t')",
    "explain_ast": "chquery.explain_ast(f'SELECT {expr} FROM t')",
    "rewrite_aggregation_states": "chquery.rewrite_aggregation_states(f'SELECT {expr} FROM t')",
    "check_valid_write_query": "chquery.check_valid_write_query(f'SELECT {expr} FROM t')",
    "get_left_table": "chquery.get_left_table(f'SELECT {expr} FROM t')",
    "table_if_is_simple_query": "chquery.table_if_is_simple_query(f'SELECT {expr} FROM t')",
    "normalize_query_keep_names": "chquery.normalize_query_keep_names(f'SELECT {expr} FROM t')",
    "query_get_type": "chquery.query_get_type(f'SELECT {expr} FROM t')",
    "get_columns_from_create_query": "chquery.get_columns_from_create_query(f'CREATE TABLE t (a Int32 DEFAULT {expr}) ENGINE = Memory')",
    "parse_create_materialized_view_target_table": "chquery.parse_create_materialized_view_target_table(f'CREATE MATERIALIZED VIEW v TO d.x AS SELECT {expr} FROM t')",
    "normalize_table_column": "chquery.normalize_table_column(column={'name': 'a', 'type': 'Int32', 'default_value': f'DEFAULT {expr}'})",
}

# These return a fallback instead of raising: table_if_is_simple_query returns None, normalize_query_keep_names only lexes.
ENTRY_POINTS_WITHOUT_ERRORS = {"table_if_is_simple_query", "normalize_query_keep_names"}

# Each call runs in a child process: a native stack overflow kills the process instead of raising.
CHILD_SCRIPT = """
import sys
from chtoolset import query as chquery
expr = sys.stdin.read()
try:
    {call}
except ValueError as e:
    print('ValueError: ' + str(e)[:300])
"""


def run_entry_point(entry_point: str, expression: str) -> subprocess.CompletedProcess:
    script = CHILD_SCRIPT.format(call=ENTRY_POINT_CALLS[entry_point])
    return subprocess.run([sys.executable, "-c", script], input=expression, capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("entry_point", ENTRY_POINT_CALLS)
@pytest.mark.parametrize("shape", DEEP_EXPRESSIONS)
def test_deep_query_fails_without_crashing(entry_point: str, shape: str) -> None:
    result = run_entry_point(entry_point, DEEP_EXPRESSIONS[shape])
    assert result.returncode == 0, result.stderr[-2000:]
    if entry_point not in ENTRY_POINTS_WITHOUT_ERRORS:
        assert result.stdout.startswith("ValueError: "), result.stdout + result.stderr[-2000:]


@pytest.mark.parametrize("entry_point", ["format", "normalize_table_column"])
def test_backtracking_query_raises_value_error(entry_point: str) -> None:
    result = run_entry_point(entry_point, BACKTRACKING_EXPRESSION)
    assert result.returncode == 0, result.stderr[-2000:]
    assert "Maximum amount of backtracking" in result.stdout, result.stdout
