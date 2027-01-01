"""Pure-FASM compiled `pygments` syntax tokenizer."""

from __future__ import annotations

from . import lexers as lexers
from . import token as token
from .lexers import Lexer
from .token import Token


def _is_ident_start(ch: str) -> bool:
    return ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"


def _is_ident_char(ch: str) -> bool:
    return ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789"


def _is_digit(ch: str) -> bool:
    return ch in "0123456789"


def _classify_word(word: str, lang_id: str) -> str:
    if word in ("True", "False", "None", "true", "false", "null", "undefined"):
        return Token.Keyword_Constant
    if lang_id == "sql":
        up: str = word.upper()
        if up in (
            "SELECT", "FROM", "WHERE", "INSERT", "INTO", "VALUES", "UPDATE", "SET",
            "DELETE", "JOIN", "INNER", "LEFT", "RIGHT", "ON", "AND", "OR", "NOT",
            "ORDER", "BY", "GROUP", "LIMIT", "AS", "CREATE", "TABLE",
        ):
            return Token.Keyword
        return Token.Name
    if word in (
        "def", "class", "import", "from", "return", "if", "elif", "else", "for", "while",
        "break", "continue", "pass", "try", "except", "finally", "raise", "with", "as",
        "in", "is", "and", "or", "not", "lambda", "yield", "async", "await", "global",
        "function", "const", "let", "var", "new", "switch", "case", "struct", "fn",
        "pub", "mut", "match", "static", "void", "public", "private",
    ):
        return Token.Keyword
    if word in ("int", "float", "str", "bool", "bytes", "list", "dict", "tuple", "set"):
        return Token.Keyword_Type
    if word in ("print", "len", "range", "sum", "min", "max", "abs", "open", "enumerate", "zip"):
        return Token.Name_Builtin
    return Token.Name


def lex(code: str, lexer: Lexer) -> list[tuple[str, str]]:
    """Tokenize source code into `(token_type_str, chunk)` pairs."""
    out: list[tuple[str, str]] = []
    lid: str = lexer.lang_id
    if lid == "text":
        out.append((Token.Text, code))
        return out
    n: int = len(code)
    i: int = 0
    while i < n:
        ch: str = code[i]
        # Line comments (# or //)
        if (ch == "#" and lid in ("python", "shell")) or (
            ch == "/" and i + 1 < n and code[i + 1] == "/" and lid in ("javascript", "cfamily")
        ):
            nl_rel: int = code[i:].find("\n")
            end: int = (i + nl_rel) if nl_rel >= 0 else n
            out.append((Token.Comment_Single, code[i:end]))
            i = end
            continue
        # Strings ("..." or '...')
        if ch == '"' or ch == "'":
            q: str = ch
            j: int = i + 1
            while j < n:
                if code[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if code[j] == q:
                    j += 1
                    break
                j += 1
            out.append((Token.String, code[i:j]))
            i = j
            continue
        # Numbers
        if _is_digit(ch):
            j2: int = i + 1
            while j2 < n and (_is_digit(code[j2]) or code[j2] == "." or code[j2] == "_"):
                j2 += 1
            out.append((Token.Number, code[i:j2]))
            i = j2
            continue
        # Identifiers & keywords
        if _is_ident_start(ch):
            j3: int = i + 1
            while j3 < n and _is_ident_char(code[j3]):
                j3 += 1
            w: str = code[i:j3]
            out.append((_classify_word(w, lid), w))
            i = j3
            continue
        if ch in "+-*/%=<>!&|^~:":
            out.append((Token.Operator, ch))
            i += 1
            continue
        if ch in "()[]{},.;":
            out.append((Token.Punctuation, ch))
            i += 1
            continue
        out.append((Token.Text, ch))
        i += 1
    return out
