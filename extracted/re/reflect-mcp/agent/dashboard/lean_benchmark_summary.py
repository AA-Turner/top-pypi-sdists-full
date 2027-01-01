# @scry.entry
# id: code.lean-ask-benchmark-summary~8a383d94
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:lean-ask", "lean-ask", "topic:benchmark", "benchmark", "scope:dashboard", "dashboard", "L2"]
# summary: >
#   Writes summary.md of `reflect bench lean-ask --coverage-only` from coverage.json: the six
#   figures of design lean-ask-start part one as tables, each with its counts. Also: lean benchmark
#   summary render.
# rationale: The run folder must be readable without the code.
# applies: changing what summary.md of the lean ask benchmark shows
# seeded_questions:
#   - "What does the lean ask benchmark summary show?"
# depends_on:
#   - "code.lean-ask-benchmark~f6acdca6"
# @scry.entry.end
"""The tables of a lean ask coverage run."""
from __future__ import annotations


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}% ({part} of {whole})" if whole else "0 of 0"


def _table(head: list[str], rows: list[list]) -> list[str]:
    cells = [head] + [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(head))]
    line = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"
    rule = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return [line(head), rule, *(line(r) for r in cells[1:]), ""]


def render(cov: dict, run_id: str) -> str:
    base = cov["variants"][cov["base"]]
    total = cov["specifics"]
    out = [f"# Lean ask coverage run {run_id}", "",
           f"{cov['asks']} asks that started from the page, {total} specifics in their "
           f"recorded answers ({cov['asks_with_a_specific']} asks have one or more). "
           "No model call.", "",
           f"Transcript limit of the figures 1 to 3 and 5: {cov['base']} characters, "
           "with Recent exchanges.", "",
           "## 1. Asks with at least one page-only specific", "",
           _share(cov["asks_with_a_page_only_specific"], cov["asks"]), "",
           "## 2. Specifics by class", ""]
    out += _table(["class", "share of specifics"],
                  [[k, _share(v, total)] for k, v in base["classes"].items()])
    pos = base["search"]["page_only_specifics"]
    out += ["## 3. Which section of the page held the page-only specifics", ""]
    out += _table(["section", "page-only specifics"],
                  [[k, _share(v, pos)] for k, v in
                   sorted(base["page_only_sections"].items(), key=lambda x: -x[1])])
    for section, counts in base["page_only_back"].items():
        out += [f"How many exchanges back, {section} (1 is the newest):", ""]
        out += _table(["back", "specifics"], [
            [k, v] for k, v in sorted(counts.items(),
                                      key=lambda x: (not x[0].isdigit(),
                                                     int(x[0]) if x[0].isdigit() else 0))])
    out += ["## 4. The same figures at each transcript limit, with and without "
            "Recent exchanges", ""]
    rows = []
    for name, v in cov["variants"].items():
        s = v["search"]
        rows.append([name, _share(v["asks_with_a_page_only_specific"], cov["asks"]),
                     *(v["classes"][c] for c in ("ask", "lean", "page only", "ledger",
                                                 "outside")),
                     _share(s["found"], s["page_only_specifics"])])
    out += _table(["transcript", "asks with page only", "ask", "lean", "page only",
                   "ledger", "outside", "search finds"], rows)
    out += ["## 5. Page-only specifics that `reflect ask search` prints", "",
            f"Within the first 8,000 characters of the output: "
            f"{_share(base['search']['found'], pos)}. Anywhere in the output: "
            f"{_share(base['search']['printed'], pos)}.", "",
            "## 6. Size of the lean start at each ask's moment, characters", ""]
    out += _table(["section", "limit", "median", "p90", "largest", "asks over"],
                  [[k, v["limit"], v["median"], v["p90"], v["max"], v["over"]]
                   for k, v in cov["sizes"].items()])
    return "\n".join(out)
