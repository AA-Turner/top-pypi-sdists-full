import argparse
from pathlib import Path

from ._inspection import inspect_events


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect event declarations in an isolated build")
    parser.add_argument("command", choices=["inspect"])
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    inspect_events(arguments.output)


if __name__ == "__main__":
    main()
