"""Standalone entry point copied beside the selected contract by Harbor staging."""

import json
import sys
from pathlib import Path

if __name__ == "__main__":
    from contract import validate

    validate(json.loads(Path(sys.argv[1]).read_text()),
             json.loads(Path(__file__).with_name("manifest.json").read_text()))
