"""Example program compilable to pure FASM x86-64 and runnable directly in CPython."""

from __future__ import annotations


class Stats:
    total: int
    unique: int

    def __init__(self, total: int = 0, unique: int = 0) -> None:
        self.total = total
        self.unique = unique

    def __str__(self) -> str:
        return f"Stats(total={self.total}, unique={self.unique})"


def count_words(line: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw in line.split(" "):
        word: str = raw.strip().lower()
        if len(word) == 0:
            continue
        counts[word] = counts.get(word, 0) + 1
    return counts


def main() -> None:
    sample: str = "FASM is fast and FASM is pure x64 and Python is clean"
    counts: dict[str, int] = count_words(sample)
    keys: list[str] = counts.keys()
    repeated: list[str] = [k for k in keys if counts[k] > 1]
    stats: Stats = Stats(total=len(sample.split(" ")), unique=len(keys))
    print(stats)
    print(f"repeated: {', '.join(repeated)}")
    print(f"reversed: {'fast'[::-1]}")


if __name__ == "__main__":
    main()
