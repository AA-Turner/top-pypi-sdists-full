import argparse
from pathlib import Path

from segmentstream_connections._inspection import inspect_connections


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect connection declarations in an isolated build"
    )
    parser.add_argument("command", choices=["inspect"])
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    inspect_connections(arguments.output)


if __name__ == "__main__":
    main()
