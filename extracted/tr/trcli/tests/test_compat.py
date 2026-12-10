import dataclasses
import subprocess
import sys
import textwrap

import pytest

from trcli.compat import ensure_dataclasses_missing_type


class TestDataclassesMissingTypeCompat:
    """Python 3.15 removed `dataclasses._MISSING_TYPE`, which pyserde still uses at import time."""

    @pytest.mark.compat
    def test_noop_when_attribute_exists(self, monkeypatch):
        sentinel = object()
        monkeypatch.setattr(dataclasses, "_MISSING_TYPE", sentinel, raising=False)

        assert ensure_dataclasses_missing_type() is False
        assert dataclasses._MISSING_TYPE is sentinel

    @pytest.mark.compat
    def test_installs_stand_in_when_attribute_missing(self, monkeypatch):
        monkeypatch.delattr(dataclasses, "_MISSING_TYPE", raising=False)

        assert ensure_dataclasses_missing_type() is True

        missing_type = dataclasses._MISSING_TYPE
        # isinstance() recognises MISSING (and only MISSING), as pyserde's checks rely on
        assert isinstance(dataclasses.MISSING, missing_type)
        assert not isinstance(None, missing_type)
        assert not isinstance(0, missing_type)
        assert not isinstance("", missing_type)
        # Constructing the type yields MISSING, which is what `field(default_factory=_MISSING_TYPE)` relies on
        assert missing_type() is dataclasses.MISSING

    @pytest.mark.compat
    def test_stand_in_works_in_dataclass_field(self, monkeypatch):
        monkeypatch.delattr(dataclasses, "_MISSING_TYPE", raising=False)
        ensure_dataclasses_missing_type()

        @dataclasses.dataclass
        class Sample:
            default: object = dataclasses.field(default_factory=dataclasses._MISSING_TYPE)

        assert isinstance(Sample().default, dataclasses._MISSING_TYPE)

    @pytest.mark.compat
    def test_idempotent(self, monkeypatch):
        monkeypatch.delattr(dataclasses, "_MISSING_TYPE", raising=False)

        assert ensure_dataclasses_missing_type() is True
        installed = dataclasses._MISSING_TYPE
        assert ensure_dataclasses_missing_type() is False
        assert dataclasses._MISSING_TYPE is installed

    @pytest.mark.compat
    def test_serde_and_cli_import_without_dataclasses_missing_type(self):
        """End to end, in a fresh interpreter: with `_MISSING_TYPE` stripped (as on 3.15) importing trcli must
        make `serde` importable and the CLI importable."""
        code = textwrap.dedent(
            """
            import dataclasses
            if hasattr(dataclasses, "_MISSING_TYPE"):
                del dataclasses._MISSING_TYPE
            import trcli  # must install the stand-in before serde is imported
            from serde import serialize, deserialize, field
            from serde.json import to_dict
            from trcli.cli import cli

            @serialize
            @deserialize
            @dataclasses.dataclass
            class Sample:
                name: str
                tags: list = field(default_factory=list)
                note: str = field(default="", metadata={"serde_skip_if_default": True})

            assert to_dict(Sample(name="a")) == {"name": "a", "tags": []}
            print("ok")
            """
        )
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip().splitlines()[-1] == "ok"  # earlier lines are the CLI banner
