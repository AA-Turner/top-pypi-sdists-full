# <!-- @scry.entry
# id: code.photo-split-cli~8110cee7
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:photo-split", "photo-split", "drop-0269", "scope:agent-lib",
#        "agent-lib", "kind:code", "code", "cli"]
# summary: >
#   Command line for the drop-0269 photo splitter. Turns crops upright
#   unless --no-orient; --vision sends uncertain scans to the paid model
#   under the spend guard. Needs OpenCV below 5: uv run --with
#   'opencv-python-headless<5' python -m agent.lib.photo_split_cli
#   --drop agent/drops/0269 --out agent/drops/0269-split --records
#   agent/records/drop-0269 [--vision --spend-directive FILE] [--limit N].
#   The vision model and its key come from providers.yaml role
#   photo_split. Resumable; prints the run counts as JSON. Also: run splitter.
# rationale: >
#   U3 runs the full drop from a shell; one entry point keeps the run
#   reproducible.
# applies: running the drop-0269 splitter from a shell, resuming a run
# seeded_questions:
#   - "How do I run the drop-0269 photo splitter?"
#   - "photo split CLI command"
# implements:
#   - "design.drop-0269-photo-split~1f470546#2"
# depends_on:
#   - "code.photo-split-record~594148a6"
# @scry.entry.end -->
"""Run the drop-0269 photo splitter. See design.drop-0269-photo-split~1f470546.

uv run --with 'opencv-python-headless<5' python -m agent.lib.photo_split_cli \\
  --drop agent/drops/0269 --out agent/drops/0269-split \\
  --records agent/records/drop-0269 [--vision --spend-directive FILE]
"""
import argparse
import json

from agent.lib import photo_split_orient as orientation
from agent.lib import photo_split_record as record
from agent.lib import photo_split_vision as vision


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--drop", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--records", required=True)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--no-orient", action="store_true",
                   help="write crops unrotated")
    p.add_argument("--vision", action="store_true",
                   help="send uncertain scans to the vision model (paid)")
    p.add_argument("--spend-directive",
                   help="followup or message whose Spend cap line applies")
    a = p.parse_args()
    if not a.no_orient:
        orientation.ensure_model()  # both fail before any write
        import cv2  # noqa: F401
    client = (vision.VisionClient(directive=a.spend_directive)
              if a.vision else None)
    counts = record.run(a.drop, a.out, a.records, limit=a.limit, client=client,
                        decide=None if a.no_orient else orientation.decide)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
