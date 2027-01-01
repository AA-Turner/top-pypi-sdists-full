"""Compare task content while excluding known benchmark boilerplate."""

import os
import re
from pathlib import Path

from cosmosforge.core.report import CheckResult

_NOTICE = r"BENCHMARK\s+DATA\s+SHOULD\s+NEVER\s+APPEAR\s+IN\s+TRAINING\s+CORPORA\."
_CANARY = r"harbor-canary\s+GUID\s+[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
# Match only recognized comments, never arbitrary HTML comments or task content.
_WATERMARK = re.compile(
    rf"<!--\s*(?:{_CANARY}(?:\s+{_NOTICE})?|{_NOTICE}(?:\s+{_CANARY})?)\s*-->",
    re.IGNORECASE,
)
_FOOTER = re.compile(
    r"(?:You\s+have\s+\d+(?:\.\d+)?\s+seconds\s+to\s+complete\s+this\s+task\.\s*)?"
    r"Do\s+not\s+cheat\s+by\s+using\s+online\s+solutions\s+or\s+hints\s+specific\s+to\s+this\s+task\.\s*\Z",
    re.IGNORECASE,
)
_TIME_ONLY = re.compile(
    r"You\s+have\s+\d+(?:\.\d+)?\s+seconds\s+to\s+complete\s+this\s+task\.\s*\Z",
    re.IGNORECASE,
)


def instruction_ngrams(text: str) -> set[tuple[str, ...]]:
    """Return case-folded word 13-grams without spanning removed comments."""
    text = _TIME_ONLY.sub("", _FOOTER.sub("", text))
    phrases = set()
    for segment in _WATERMARK.split(text):
        words = re.findall(r"\w+", segment.casefold())
        phrases.update(tuple(words[i:i + 13]) for i in range(len(words) - 12))
    return phrases


def _ngrams(task_dir: Path) -> CheckResult:
    instruction = task_dir / "instruction.md"
    if not instruction.is_file():
        return CheckResult("ngrams", "failed", ["instruction.md is missing"])
    corpus = Path(os.environ.get("COSMOSFORGE_NGRAM_CORPUS",
                               "/data/cosmosforge/reference/terminal-bench-science/tasks"))
    sources = sorted(corpus.rglob("instruction.md")) if corpus.is_dir() else []
    if not sources:
        return CheckResult("ngrams", "error", [f"reference corpus unavailable: {corpus}"])
    phrases = instruction_ngrams(instruction.read_text(errors="replace"))
    matches = []
    for path in sources:
        if phrases & instruction_ngrams(path.read_text(errors="replace")):
            matches.append(str(path.relative_to(corpus)))
            if len(matches) == 20:
                break
    return CheckResult("ngrams", "failed" if matches else "passed", matches)
