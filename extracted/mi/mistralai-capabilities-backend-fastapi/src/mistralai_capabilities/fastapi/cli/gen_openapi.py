"""Write the FastAPI app's OpenAPI schema to PATH (default: apps/api/openapi.json).

``--check`` also fails when an operation would not import as a Studio HTTP connector tool: an
operationId missing, shared, over 64 characters or outside ``[A-Za-z0-9_-]``, or no description.
"""

import argparse
import json
import sys
from pathlib import Path

from ..openapi import operation_id_problems, undescribed_operations


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="gen-openapi", description=__doc__)
    parser.add_argument("path", nargs="?", default="apps/api/openapi.json", type=Path)
    parser.add_argument("--check", action="store_true", help="fail on operations a connector cannot import")
    args = parser.parse_args(argv)

    # Importing `api.main` builds the app once; use that instance rather than building a second.
    from api.main import app

    spec = app.openapi()
    args.path.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")
    print(f"wrote {args.path}")  # noqa: T201
    if not args.check:
        return
    problems = [str(problem) for problem in operation_id_problems(spec)]
    problems += [f"{operation} has no description" for operation in undescribed_operations(spec)]
    if problems:
        sys.exit("operations a connector cannot import:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    main()
