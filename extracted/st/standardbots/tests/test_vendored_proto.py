"""The vendored realtime protobuf modules must match the generated ones.

The modules in ``standardbots/realtime/_proto/`` are hand-copied files and
nothing in the build syncs them — ``check-codegen.yml`` does not cover
``sdks/``. Without this test, a proto change lands in the monorepo and the SDK
silently keeps decoding the old shape: ``HasField`` on a field the vendored
descriptor has never heard of *raises*, so ``decode_server_message`` would fail
rather than degrade.

``scripts/sync_realtime_proto.py`` is the fixer.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
GENERATED_DIR = REPO_ROOT / "protobuf" / "generated" / "python" / "external"
VENDORED_DIR = REPO_ROOT / "sdks" / "python" / "standardbots" / "realtime" / "_proto"
MODULES = ("external_control_pb2.py", "external_control_camera_pb2.py")
VENDORED = VENDORED_DIR / MODULES[0]

# The generated tree is not tracked, so a checkout can lack it; only outside
# the monorepo is there nothing to compare against.
IN_MONOREPO = (REPO_ROOT / "protobuf" / "ensure_generated.bash").is_file()


@pytest.mark.skipif(
    not IN_MONOREPO,
    reason="not a monorepo checkout (installed wheel)",
)
@pytest.mark.parametrize("module", MODULES)
def test_vendored_proto_matches_generated(module: str) -> None:
    generated = GENERATED_DIR / module
    vendored = VENDORED_DIR / module
    assert generated.is_file(), (
        f"{generated} is missing. The generated protobuf output is not tracked; "
        "run protobuf/ensure_generated.bash from the repo root first."
    )
    assert vendored.read_bytes() == generated.read_bytes(), (
        "The vendored realtime protobuf has drifted from the generated one. Run:\n"
        "  python3 sdks/python/scripts/sync_realtime_proto.py"
    )


def test_only_one_copy_of_the_module_is_vendored() -> None:
    """A second copy registering the same descriptor filename is fatal.

    There used to be one at ``_proto/external/external_control_pb2.py``:
    importing both in one process raises a duplicate-registration error from the
    descriptor pool, which would take down ``protocol.py``, ``robot_stream.py``
    and the ROS bridge together.
    """
    proto_dir = VENDORED.parent
    copies = sorted(p.name for p in proto_dir.rglob("external_control_pb2.py"))

    assert copies == ["external_control_pb2.py"], f"unexpected extra copies: {copies}"
