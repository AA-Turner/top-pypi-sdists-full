"""Unit tests for pg-query-python.

Run with:
    pytest tests/test_pg_query.py -v
"""

from __future__ import annotations

import pytest

from pg_query import Visitor, PgQueryError, deparse, parse, pg_query_pb2


class TestRoundTrip:
    @pytest.mark.parametrize(
        "sql",
        [
            "SELECT 1",
            "SELECT id, name FROM users WHERE active = true",
            "UPDATE \"user\" SET name = 'test' WHERE id = 1",
            "DELETE FROM \"user\" WHERE email = 'a@b.com'",
            "INSERT INTO \"user\" (id, email) VALUES (1, 'a@b.com')",
            "ALTER TABLE foo ADD COLUMN bar varchar(200)",
            "ALTER TABLE foo DROP COLUMN bar",
            "ALTER TABLE foo ALTER COLUMN bar TYPE integer",
            "ALTER TABLE foo ALTER COLUMN bar SET DEFAULT 42",
            "ALTER TABLE foo ALTER COLUMN bar SET NOT NULL",
            "ALTER TABLE foo ALTER COLUMN bar DROP NOT NULL",
            "ALTER TABLE foo RENAME COLUMN old_name TO new_name",
            "ALTER TABLE foo RENAME old_name TO new_name",
            "CREATE TABLE t (id uuid PRIMARY KEY, name varchar)",
            "CREATE INDEX ix_t_name ON t (name)",
            "DROP TABLE t",
            "DROP TABLE IF EXISTS t CASCADE",
        ],
    )
    def test_parse_deparse_roundtrip(self, sql: str):
        tree = parse(sql)
        result = deparse(tree)
        reparsed = parse(result)
        result2 = deparse(reparsed)
        assert result == result2, f"Double round-trip mismatch: {result!r} != {result2!r}"


class TestErrors:
    def test_invalid_sql_raises(self):
        with pytest.raises(PgQueryError):
            parse("SELECTT FROMM WHEREE")

    def test_error_has_message(self):
        with pytest.raises(PgQueryError) as exc_info:
            parse("SELECT * FORM users")
        assert "FORM" in exc_info.value.message

    def test_error_has_cursorpos(self):
        with pytest.raises(PgQueryError) as exc_info:
            parse("SELECT * FORM users")
        assert exc_info.value.cursorpos > 0


class TestVisitor:
    def test_rename_single_table(self):
        class Renamer(Visitor):
            def visit_RangeVar(self, node):
                if node.relname == "user":
                    node.relname = "user_base"

        tree = parse("UPDATE \"user\" SET name = 'x'")
        Renamer().visit(tree)
        assert "user_base" in deparse(tree)

    def test_rename_preserves_other_tables(self):
        class Renamer(Visitor):
            def visit_RangeVar(self, node):
                if node.relname == "user":
                    node.relname = "user_base"

        tree = parse('SELECT * FROM orders JOIN "user" ON orders.user_id = "user".id')
        Renamer().visit(tree)
        result = deparse(tree)
        assert "user_base" in result
        assert "orders" in result

    def test_visitor_collects_tables(self):
        class Collector(Visitor):
            def __init__(self):
                self.tables: list[str] = []

            def visit_RangeVar(self, node):
                self.tables.append(node.relname)

        tree = parse(
            "SELECT * FROM a JOIN b ON a.id = b.a_id WHERE EXISTS (SELECT 1 FROM c)"
        )
        collector = Collector()
        collector.visit(tree)
        assert sorted(collector.tables) == ["a", "b", "c"]


class TestRenameWithoutColumnKeyword:
    def test_parsed_as_column_rename(self):
        tree = parse("ALTER TABLE foo RENAME bar TO baz")
        stmt = getattr(tree.stmts[0].stmt, tree.stmts[0].stmt.WhichOneof("node"))
        assert type(stmt).DESCRIPTOR.name == "RenameStmt"
        assert stmt.rename_type == pg_query_pb2.OBJECT_COLUMN
        assert stmt.relation.relname == "foo"
        assert stmt.subname == "bar"
        assert stmt.newname == "baz"

    def test_deparse_includes_column_keyword(self):
        result = deparse(parse("ALTER TABLE foo RENAME bar TO baz"))
        assert "RENAME COLUMN" in result

    def test_table_rewrite_preserves_column_rename(self):
        class Renamer(Visitor):
            def visit_RangeVar(self, node):
                if node.relname == "foo":
                    node.relname = "foo_base"

        tree = parse("ALTER TABLE foo RENAME bar TO baz")
        Renamer().visit(tree)
        result = deparse(tree)
        assert "foo_base" in result
        assert "RENAME COLUMN" in result
        assert "bar" in result
        assert "baz" in result


class TestStatementDetection:
    @pytest.mark.parametrize(
        "sql, expected_type",
        [
            ("SELECT 1", "select_stmt"),
            ("UPDATE t SET a = 1", "update_stmt"),
            ("DELETE FROM t", "delete_stmt"),
            ("INSERT INTO t (a) VALUES (1)", "insert_stmt"),
            ("ALTER TABLE t ADD COLUMN a int", "alter_table_stmt"),
            ("ALTER TABLE t RENAME a TO b", "rename_stmt"),
            ("CREATE TABLE t (id int)", "create_stmt"),
            ("DROP TABLE t", "drop_stmt"),
            ("CREATE INDEX ix ON t (a)", "index_stmt"),
        ],
    )
    def test_which_oneof(self, sql: str, expected_type: str):
        tree = parse(sql)
        which = tree.stmts[0].stmt.WhichOneof("node")
        assert which == expected_type


class TestAlterTableSubtypes:
    @pytest.mark.parametrize(
        "sql, expected_subtype",
        [
            ("ALTER TABLE t ADD COLUMN a int", pg_query_pb2.AT_AddColumn),
            ("ALTER TABLE t DROP COLUMN a", pg_query_pb2.AT_DropColumn),
            (
                "ALTER TABLE t ALTER COLUMN a TYPE varchar(200)",
                pg_query_pb2.AT_AlterColumnType,
            ),
            (
                "ALTER TABLE t ALTER COLUMN a SET DEFAULT 0",
                pg_query_pb2.AT_ColumnDefault,
            ),
            ("ALTER TABLE t ALTER COLUMN a SET NOT NULL", pg_query_pb2.AT_SetNotNull),
            ("ALTER TABLE t ALTER COLUMN a DROP NOT NULL", pg_query_pb2.AT_DropNotNull),
        ],
    )
    def test_alter_table_cmd_subtype(self, sql: str, expected_subtype: int):
        tree = parse(sql)
        stmt = getattr(tree.stmts[0].stmt, "alter_table_stmt")
        cmd = stmt.cmds[0]
        assert cmd.alter_table_cmd.subtype == expected_subtype


class TestDropTableStringList:
    def test_drop_table_has_string_sval(self):
        tree = parse("DROP TABLE my_table")
        stmt = getattr(tree.stmts[0].stmt, "drop_stmt")
        assert stmt.remove_type == pg_query_pb2.OBJECT_TABLE
        found = False
        for obj_node in stmt.objects:
            for item in obj_node.list.items:
                if item.HasField("string") and item.string.sval == "my_table":
                    found = True
        assert found

    def test_drop_table_string_rewrite(self):
        tree = parse("DROP TABLE my_table")
        stmt = getattr(tree.stmts[0].stmt, "drop_stmt")
        for obj_node in stmt.objects:
            for item in obj_node.list.items:
                if item.HasField("string") and item.string.sval == "my_table":
                    item.string.sval = "my_table_base"
        result = deparse(tree)
        assert "my_table_base" in result


class TestEdgeCases:
    def test_quoted_identifier(self):
        tree = parse('SELECT * FROM "User"')
        result = deparse(tree)
        reparsed = deparse(parse(result))
        assert result == reparsed

    def test_uuid_cast(self):
        result = deparse(parse("SELECT 'abc'::uuid"))
        assert "uuid" in result.lower()

    def test_do_block_passthrough(self):
        sql = "DO $$ BEGIN RAISE NOTICE 'hello'; END $$"
        tree = parse(sql)
        result = deparse(tree)
        assert "RAISE NOTICE" in result

    def test_multiple_statements(self):
        tree = parse("SELECT 1; SELECT 2")
        assert len(tree.stmts) == 2

    def test_create_table_detects_relation(self):
        tree = parse("CREATE TABLE foo (id uuid PRIMARY KEY, name varchar)")
        stmt = getattr(tree.stmts[0].stmt, "create_stmt")
        assert stmt.relation.relname == "foo"

    def test_schema_qualified_table(self):
        tree = parse('SELECT * FROM myschema."user"')
        result = deparse(tree)
        reparsed = deparse(parse(result))
        assert result == reparsed
