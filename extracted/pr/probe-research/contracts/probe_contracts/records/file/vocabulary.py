"""What a file is, and where it is kept."""

from __future__ import annotations

from ...compat import StrEnum


class ArtifactKind(StrEnum):
    """The twelve kinds an artifact can be."""

    # The twelve values `artifacts.kind` may hold (0336 CHECK; `config_file` 0566, `code_diff` 0652).

    CHECKPOINT = "checkpoint"
    DATASET = "dataset"
    EVALUATION = "evaluation"
    CODE = "code"
    OTHER = "other"
    CODE_SNAPSHOT = "code_snapshot"
    CODE_BYTES = "code_bytes"
    INPUTS_DECISION = "inputs_decision"
    HARBOR_TRIAL = "harbor_trial"
    HARBOR_CAPTURE_MANIFEST = "harbor_capture_manifest"
    CONFIG_FILE = "config_file"
    CODE_DIFF = "code_diff"


class FileStorage(StrEnum):
    """Where a run's files are kept: their bytes in Probe, or only a link to the team's own storage. One choice for
    a team, a run and its checkpoints; unset reads `upload`."""

    UPLOAD = "upload"
    REFERENCE = "reference"


class FileDisk(StrEnum):
    """What a link's file sits on (`meta.disk`): this machine's own disk, which goes when the machine does, or
    storage that outlives it."""

    MACHINE = "machine"
    SHARED = "shared"
