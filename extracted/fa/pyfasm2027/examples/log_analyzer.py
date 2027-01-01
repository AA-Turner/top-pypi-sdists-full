"""Stage 6 showcase: log analyzer compiled by pyfasmc to pure standalone FASM."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LogEntry:
    level: str
    code: int
    msg: str


class DetailedEntry(LogEntry):
    source: str

    def __init__(self, level: str, code: int, msg: str, source: str = "app") -> None:
        super().__init__(level, code, msg)
        self.source = source

    def tag(self) -> str:
        return f"[{self.source}:{self.level}]"


def parse_line(raw: str) -> tuple[str, int, str]:
    parts: list[str] = raw.strip().split("|")
    return parts[0], int(parts[1]), parts[2]


def analyze_file(path: str) -> None:
    entries: list[DetailedEntry] = []
    with open(path) as f:
        for line in f.readlines():
            clean: str = line.strip()
            if not clean:
                continue
            level, code, msg = parse_line(clean)
            entries.append(DetailedEntry(level, code, msg, source="core"))

    levels: set[str] = {e.level for e in entries}
    counts: dict[str, int] = {lv: 0 for lv in sorted(levels)}
    for e in entries:
        counts[e.level] += 1

    def is_error(item: DetailedEntry) -> bool:
        return item.code >= 400

    err_codes: list[int] = [e.code for e in entries if is_error(e)]
    print(f"entries={len(entries)} errors={len(err_codes)} code_sum={sum(err_codes)}")
    for idx, lv in enumerate(sorted(counts)):
        print(f"{idx + 1}. {lv}: {counts[lv]}")
    if entries:
        first: DetailedEntry = entries[0]
        print(f"first={first.tag()} {first.msg}")


def main() -> None:
    sample: str = "pyfasmc_demo.log"
    with open(sample, "w") as out:
        out.write("INFO|200|started\n")
        out.write("WARN|301|redirect\n")
        out.write("ERROR|500|crash\n")
        out.write("ERROR|404|missing\n")
    analyze_file(sample)
    try:
        with open("no_such_pyfasmc.log") as missing:
            print(missing.read())
    except FileNotFoundError as exc:
        print(f"missing_ok={bool(str(exc))}")


if __name__ == "__main__":
    main()
