"""Pure-FASM compiled `pygments.lexers`."""

from __future__ import annotations


class Lexer:
    """Lightweight language descriptor for the pure-FASM syntax tokenizer."""

    name: str
    lang_id: str

    def __init__(self, name: str = "Text", lang_id: str = "text") -> None:
        self.name = name
        self.lang_id = lang_id


def TextLexer() -> Lexer:
    return Lexer("Text", "text")


def get_lexer_by_name(alias: str) -> Lexer:
    low: str = alias.strip().lower()
    if low in ("py", "python", "python3"):
        return Lexer("Python", "python")
    if low in ("js", "javascript", "jsx", "ts", "typescript", "tsx"):
        return Lexer("JavaScript", "javascript")
    if low in ("c", "cpp", "c++", "cs", "csharp", "java", "go", "rust", "rs", "kotlin", "swift"):
        return Lexer(low.upper(), "cfamily")
    if low in ("sh", "bash", "shell", "zsh", "ps1", "powershell"):
        return Lexer("Bash", "shell")
    if low == "sql":
        return Lexer("SQL", "sql")
    if low in ("html", "htm", "xml"):
        return Lexer("HTML", "html")
    if low == "json":
        return Lexer("JSON", "json")
    return TextLexer()


def guess_lexer(code: str) -> Lexer:
    if "def " in code or "import " in code or "elif " in code:
        return Lexer("Python", "python")
    if "function " in code or "const " in code or "console.log" in code:
        return Lexer("JavaScript", "javascript")
    if "SELECT " in code.upper() and "FROM " in code.upper():
        return Lexer("SQL", "sql")
    if "<div" in code or "<html" in code or "<p>" in code:
        return Lexer("HTML", "html")
    if "#include" in code or "int main(" in code:
        return Lexer("C", "cfamily")
    return TextLexer()
