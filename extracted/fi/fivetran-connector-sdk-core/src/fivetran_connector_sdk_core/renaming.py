"""How Fivetran names the tables and columns of a Connector SDK connector.

`fivetran debug` applies them unless `--naming SOURCE_NAMING` was chosen, in which case the names stay as the connector
wrote them (the choice of the first run stays, see `Destination.naming_strategy`). Each name is renamed on its own:
collisions are not resolved.
"""
import re
import unicodedata
from typing import Optional

_NON_WORD = re.compile(r"\W", re.ASCII)
_DROP_LEADING_UNDERSCORE = re.compile(r"_+([a-zA-Z]\w*)", re.ASCII)
_WORD_DASH_DOT = re.compile(r"[\w\-.]*", re.ASCII)


class Renaming:
    """The names the destination gets; with `apply` false (source naming) they are left alone."""

    def __init__(self, apply: bool):
        self.apply = apply

    def table(self, name: str) -> str:
        return safe_drop_underscores(name) if self.apply else name

    def column(self, name: str) -> str:
        return redshift_safe(name) if self.apply else name

    def schema(self, declared: Optional[str], default: str) -> str:
        """The destination schema of a table that declares `declared` (`None` if it declares none): the default schema, or
        the declared one. Fivetran naming puts it after the default one (`<default>_<declared>`) so that it cannot be
        mistaken for it, and only lower-cases it and replaces what a name cannot hold, as the tester always has (a schema
        is not split into words, as a table or a column is); source naming keeps it as it is."""
        if declared is None:
            return default
        return _NON_WORD.sub("_", f"{default}_{declared}").lower() if self.apply else declared


def redshift_safe(name: str) -> str:
    return _underscore_invalid_leading_character(_single_underscore_case(_NON_WORD.sub("_", _transliterate(name))))


def safe_drop_underscores(name: str) -> str:
    safe = redshift_safe(name)
    match = _DROP_LEADING_UNDERSCORE.fullmatch(safe)
    return match.group(1) if match else safe


def _transliterate(name: str) -> str:
    """Removes accents. Han, Katakana and Arabic are not romanised."""
    if _WORD_DASH_DOT.fullmatch(name):
        return name
    decomposed = unicodedata.normalize("NFD", name)
    return unicodedata.normalize("NFC", "".join(c for c in decomposed if unicodedata.category(c) != "Mn"))


def _underscore_invalid_leading_character(name: str) -> str:
    return "_" + name if name and not re.match(r"\w", name[0], re.ASCII) else name


def _single_underscore_case(name: str) -> str:
    """Lower-cases and puts an underscore before each new word, where a word starts at a capital after a lower case
    letter or at a switch between digits and non-digits; runs of underscores become one."""
    out = []
    previous = "\0"
    for c in name:
        if (previous.islower() and c.isupper()) or (previous.isdigit() != c.isdigit()):
            out.append("_")
        out.append(c.lower())
        previous = c
    return re.sub("_+", "_", "".join(out))
