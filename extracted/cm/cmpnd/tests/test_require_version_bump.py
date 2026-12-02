"""The release gate that keeps a version honest about what it ships.

Network-free: wheels are built in memory and the "working tree" is a tmp_path,
so this runs in the ordinary unit lane.
"""

from __future__ import annotations

import importlib.util
import io
import zipfile
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "require_version_bump.py"
_spec = importlib.util.spec_from_file_location("require_version_bump", _MODULE_PATH)
assert _spec and _spec.loader
rvb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rvb)


def make_wheel(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, source in files.items():
            archive.writestr(name, source)
    return buffer.getvalue()


def make_tree(root: Path, version: str, files: dict[str, str]) -> Path:
    """A python-sdk-shaped directory: pyproject plus the two shipped packages."""
    (root / "pyproject.toml").write_text(f'[project]\nname = "cmpnd"\nversion = "{version}"\n')
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    return root


class TestTreeSources:
    def test_includes_the_bundled_transport(self, tmp_path: Path):
        # The wheel carries cmpnd_ingest beside cmpnd, so an edit to the transport
        # changes what users install.
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "cmpnd_ingest/b.py": "y = 2"})
        assert set(rvb.tree_sources(tmp_path)) == {"cmpnd/a.py", "cmpnd_ingest/b.py"}

    def test_ignores_bytecode_caches(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "cmpnd/__pycache__/a.py": "junk"})
        assert set(rvb.tree_sources(tmp_path)) == {"cmpnd/a.py"}

    def test_includes_package_data(self, tmp_path: Path):
        # The skill bundle ships Markdown and JSONL inside the cmpnd package. A
        # SKILL.md edit changes what users install as surely as a .py edit does.
        make_tree(
            tmp_path,
            "1.0.0",
            {
                "cmpnd/a.py": "x = 1",
                "cmpnd/skill_bundle/SKILL.md": "# Cmpnd",
                "cmpnd_ingest/py.typed": "",
            },
        )
        assert set(rvb.tree_sources(tmp_path)) == {
            "cmpnd/a.py",
            "cmpnd/skill_bundle/SKILL.md",
            "cmpnd_ingest/py.typed",
        }

    def test_ignores_compiled_bytecode_and_finder_files(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "cmpnd/a.pyc": "junk", "cmpnd/.DS_Store": "junk"})
        assert set(rvb.tree_sources(tmp_path)) == {"cmpnd/a.py"}


class TestWheelSources:
    def test_reads_only_the_shipped_packages(self, tmp_path: Path):
        blob = make_wheel(
            {
                "cmpnd/a.py": "x = 1",
                "cmpnd_ingest/b.py": "y = 2",
                "cmpnd-1.0.0.dist-info/METADATA": "Metadata-Version: 2.4",
                "cmpnd-1.0.0.dist-info/RECORD": "cmpnd/a.py,,",
            }
        )
        assert set(rvb.wheel_sources(blob)) == {"cmpnd/a.py", "cmpnd_ingest/b.py"}

    def test_reads_package_data(self):
        blob = make_wheel({"cmpnd/a.py": "x = 1", "cmpnd/skill_bundle/SKILL.md": "# Cmpnd"})
        assert set(rvb.wheel_sources(blob)) == {"cmpnd/a.py", "cmpnd/skill_bundle/SKILL.md"}


class TestCheck:
    def test_passes_when_the_version_is_new_to_pypi(self, tmp_path: Path):
        make_tree(tmp_path, "9.9.9", {"cmpnd/a.py": "x = 1"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: None)
        assert code == 0
        assert "not on PyPI yet" in message

    def test_passes_when_shipped_source_matches_the_published_wheel(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1"})
        blob = make_wheel({"cmpnd/a.py": "x = 1"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 0
        assert "no bump needed" in message

    def test_fails_when_a_shipped_file_changed_under_a_published_version(self, tmp_path: Path):
        # The regression: the client half of a wire change merged while the
        # version stayed put, so release-sdk.yml ran green and published nothing.
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "path = '/api/v1/optimizations/reserve'"})
        blob = make_wheel({"cmpnd/a.py": "path = '/api/v1/optimizations'"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 1
        assert "cmpnd/a.py" in message
        assert "uv version --bump patch" in message

    def test_fails_when_a_shipped_file_is_added(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "cmpnd/new.py": "y = 2"})
        blob = make_wheel({"cmpnd/a.py": "x = 1"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 1
        assert "cmpnd/new.py" in message

    def test_fails_when_package_data_changed_under_a_published_version(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "cmpnd/skill_bundle/SKILL.md": "# Cmpnd, edited"})
        blob = make_wheel({"cmpnd/a.py": "x = 1", "cmpnd/skill_bundle/SKILL.md": "# Cmpnd"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 1
        assert "cmpnd/skill_bundle/SKILL.md" in message

    def test_fails_when_a_shipped_file_is_removed(self, tmp_path: Path):
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1"})
        blob = make_wheel({"cmpnd/a.py": "x = 1", "cmpnd/gone.py": "y = 2"})
        code, message = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 1
        assert "cmpnd/gone.py" in message

    def test_ignores_files_outside_the_shipped_packages(self, tmp_path: Path):
        # Tests, docs and scripts are not published, so editing them obliges
        # no release.
        make_tree(tmp_path, "1.0.0", {"cmpnd/a.py": "x = 1", "tests/test_a.py": "assert True"})
        blob = make_wheel({"cmpnd/a.py": "x = 1"})
        code, _ = rvb.check(tmp_path, fetch=lambda _v: blob)
        assert code == 0


class TestReport:
    def test_truncates_a_long_list_but_says_how_many_were_hidden(self):
        text = rvb.report("1.0.0", [f"cmpnd/mod{i}.py" for i in range(13)])
        assert "… and 3 more" in text


class TestFetchWheel:
    def test_a_404_means_the_version_is_new(self, monkeypatch: pytest.MonkeyPatch):
        def urlopen(*_args: object, **_kwargs: object):
            raise rvb.urllib.error.HTTPError("url", 404, "Not Found", {}, None)  # pyright: ignore[reportArgumentType]

        monkeypatch.setattr("urllib.request.urlopen", urlopen)
        assert rvb.fetch_wheel("9.9.9") is None

    def test_other_http_errors_propagate(self, monkeypatch: pytest.MonkeyPatch):
        # A check that cannot see PyPI has verified nothing; failing loudly beats
        # a green that means "the network was down".
        def urlopen(*_args: object, **_kwargs: object):
            raise rvb.urllib.error.HTTPError("url", 503, "Service Unavailable", {}, None)  # pyright: ignore[reportArgumentType]

        monkeypatch.setattr("urllib.request.urlopen", urlopen)
        with pytest.raises(rvb.urllib.error.HTTPError):
            rvb.fetch_wheel("9.9.9")
