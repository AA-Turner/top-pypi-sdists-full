from sqlglot import exp, parse
from sqlglot.dialects.dialect import Dialects
from sqlglot.errors import ParseError, TokenError

from elementary_runtime.execution.errors import SqlValidationError

_SELECT_ROOT_EXPRESSIONS: tuple[type[exp.Expr], ...] = (
    exp.Select,
    exp.Union,
    exp.Intersect,
    exp.Except,
    exp.Subquery,
    exp.With,
)

_WRITE_EXPRESSION_TYPES: tuple[type[exp.Expr], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Into,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.TruncateTable,
    exp.Grant,
    exp.Copy,
    exp.Command,
)

_SUPPORTED_DIALECTS = {dialect.value for dialect in Dialects}


def validate_sql(sql: str, dialect: str) -> exp.Expr:
    if not sql.strip():
        raise SqlValidationError("SQL query must not be empty.")
    _require_supported_dialect(dialect)
    statement = _parse_single_statement(sql, dialect)
    if not isinstance(statement, _SELECT_ROOT_EXPRESSIONS):
        raise SqlValidationError(_select_root_error_message())
    write_expressions = _find_write_expressions(statement)
    if write_expressions:
        raise SqlValidationError(
            "SQL query must not modify data: found "
            + ", ".join(write_expressions)
            + "."
        )
    return statement


def _select_root_error_message() -> str:
    names = [expression.__name__.upper() for expression in _SELECT_ROOT_EXPRESSIONS]
    if len(names) == 1:
        choices = names[0]
    else:
        choices = ", ".join(names[:-1]) + " or " + names[-1]
    return f"SQL query must be a {choices} query."


def _require_supported_dialect(dialect: str) -> None:
    if dialect not in _SUPPORTED_DIALECTS:
        raise SqlValidationError(f"SQL dialect {dialect!r} is not supported.")


def _parse_single_statement(sql: str, dialect: str) -> exp.Expr:
    try:
        parsed_statements = parse(sql, read=dialect, dialect=dialect)
    except (ParseError, TokenError):
        raise SqlValidationError("Failed to parse the SQL query.") from None
    statements = [
        statement
        for statement in parsed_statements
        if statement is not None and not isinstance(statement, exp.Semicolon)
    ]
    if len(statements) != 1:
        raise SqlValidationError("SQL query must contain exactly one statement.")
    return statements[0]


def _find_write_expressions(statement: exp.Expr) -> list[str]:
    keywords: list[str] = []
    for write_type in _WRITE_EXPRESSION_TYPES:
        for node in statement.find_all(write_type):
            keyword = type(node).__name__.upper()
            if keyword not in keywords:
                keywords.append(keyword)
    return keywords
