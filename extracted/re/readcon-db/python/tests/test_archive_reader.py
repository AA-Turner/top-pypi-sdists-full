"""Observation archives read back as readcon frames."""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import readcon
import readcon_db
from readcon_db import ArchiveError, ArchiveReader, ConCorpus, ObservationArchive

# H, O, H: CON groups atoms by type, so storage permutes the caller order.
Z = [1, 8, 1]
CELL = [25.0, 25.0, 25.0]


def _rows(n_rows):
    rng = np.random.default_rng(7)
    rows = []
    for i in range(n_rows):
        pos = rng.normal(size=(3, 3)) + 10.0
        frc = rng.normal(size=(3, 3)) * 0.1
        rows.append((pos, frc, -76.4 + 0.25 * i))
    return rows


def _write_archive(dir_path, rows):
    with ObservationArchive(dir_path, Z, CELL) as archive:
        for pos, frc, energy in rows:
            archive.append(pos, frc, energy)
        archive.flush()
        assert archive.committed == len(rows)
        assert archive.dropped == 0


def test_reader_returns_readcon_frames_in_caller_order(tmp_path):
    rows = _rows(3)
    _write_archive(tmp_path / "obs-archive", rows)

    with ArchiveReader(tmp_path / "obs-archive") as reader:
        assert reader.path.endswith("observations.rdb")
        assert len(reader) == 3
        assert reader.n_trajectories == 3
        assert reader.trajectory_ids() == [0, 1, 2]
        assert reader.keys() == [(0, 0), (1, 0), (2, 0)]
        assert reader.source(0) == "observation-archive"
        observations = list(reader)
        assert [obs.index for obs in observations] == [0, 1, 2]
        for obs, (pos, frc, energy) in zip(observations, rows):
            assert isinstance(obs.frame, readcon.ConFrame)
            assert obs.natoms == 3
            assert obs.energy == energy
            assert obs.frame.energy == energy
            assert obs.metadata["energy"] == energy
            assert obs.metadata["units"]["energy"] == "eV"
            order = obs.caller_order
            assert sorted(order) == [0, 1, 2]
            # Stored order is type grouped: both H before O.
            assert [obs.frame.atoms[i].symbol for i in range(3)] == ["H", "H", "O"]
            # The archive writes round-trip floats, so the match is exact.
            np.testing.assert_array_equal(obs.frame.coords_array()[order], pos)
            np.testing.assert_array_equal(obs.frame.forces_array()[order], frc)
        assert reader[-1].key == (2, 0)
        assert reader.get(1).energy == rows[1][2]
        assert reader.frame(1).energy == rows[1][2]
    assert reader.closed


def test_reader_accepts_the_corpus_directory_and_str_paths(tmp_path):
    _write_archive(tmp_path / "obs-archive", _rows(2))
    corpus_dir = tmp_path / "obs-archive" / "observations.rdb"
    with ArchiveReader(str(corpus_dir)) as reader:
        assert len(reader) == 2
        assert reader.path == str(corpus_dir)


def test_text_matches_the_corpus_and_round_trips_through_write_con(tmp_path):
    _write_archive(tmp_path / "obs-archive", _rows(2))
    with ArchiveReader(tmp_path / "obs-archive") as reader:
        obs = reader.get(1)
        text = reader.text(1)
        assert text == obs.text
        out = tmp_path / "one.con"
        readcon.write_con(str(out), [obs.frame])
        again = readcon.read_con(str(out))[0]
        assert again.energy == obs.energy
        np.testing.assert_array_equal(again.coords_array(), obs.frame.coords_array())
    corpus = ConCorpus(
        str(tmp_path / "obs-archive" / "observations.rdb"), readonly=True
    )
    assert corpus.get_frame_text(1, 0) == text


def test_writer_fetch_and_reader_agree(tmp_path):
    rows = _rows(2)
    with ObservationArchive(tmp_path / "a", Z, CELL) as archive:
        for pos, frc, energy in rows:
            archive.append(pos.ravel().tolist(), frc.tolist(), energy)
        archive.flush()
        pos, frc, energy = archive.fetch(1)
        np.testing.assert_array_equal(np.array(pos), rows[1][0])
        np.testing.assert_array_equal(np.array(frc), rows[1][1])
        assert energy == rows[1][2]
        with pytest.raises(IndexError):
            archive.fetch(5)
        with pytest.raises(ValueError, match="expected 9"):
            archive.append([0.0] * 6, [0.0] * 9, 0.0)
    with pytest.raises(ValueError, match="closed"):
        archive.append([0.0] * 9, [0.0] * 9, 0.0)


def test_trajectory_ids_continue_across_writer_restarts(tmp_path):
    rows = _rows(3)
    _write_archive(tmp_path / "a", rows[:2])
    archive = ObservationArchive(tmp_path / "a", Z, CELL)
    assert archive.committed == 2
    archive.append(*rows[2])
    archive.flush()
    archive.close()
    with ArchiveReader(tmp_path / "a") as reader:
        assert reader.keys() == [(0, 0), (1, 0), (2, 0)]
        assert reader[2].energy == rows[2][2]


def _frame(x):
    atoms = [
        readcon.Atom("Cu", x, 0.0, 0.0, atom_id=0),
        readcon.Atom("Cu", x + 1.0, 0.0, 0.0, atom_id=1),
    ]
    frame = readcon.ConFrame((10.0, 10.0, 10.0), (90.0, 90.0, 90.0), atoms)
    frame.metadata = {"energy": -x}
    return frame


def test_multi_frame_trajectories_are_keyed_by_frame(tmp_path):
    path = tmp_path / "corpus"
    db = ConCorpus(str(path))
    db.append_trajectory_frames(
        7, [_frame(1.0), _frame(2.0), _frame(3.0)], source="neb"
    )
    db.append_trajectory_frames(2, [_frame(9.0)], source="single")
    del db

    with ArchiveReader(path) as reader:
        assert len(reader) == 4
        assert reader.keys() == [(2, 0), (7, 0), (7, 1), (7, 2)]
        assert reader.trajectory_ids() == [2, 7]
        assert reader.n_frames(7) == 3
        assert reader.n_frames(2) == 1
        assert reader.source(7) == "neb"
        assert (7, 2) in reader
        assert (7, 3) not in reader
        traj = reader.trajectory(7)
        assert [obs.frame_idx for obs in traj] == [0, 1, 2]
        assert [obs.index for obs in traj] == [1, 2, 3]
        assert [obs.energy for obs in traj] == [-1.0, -2.0, -3.0]
        obs = reader.get(7, 2)
        assert obs.index == 3
        assert obs.frame.atoms[1].x == 4.0
        assert reader[-1].key == (7, 2)
        assert reader[0].key == (2, 0)
        assert [o.key for o in reader] == reader.keys()


def test_missing_and_non_archive_paths_raise(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        ArchiveReader(tmp_path / "nope")
    (tmp_path / "empty").mkdir()
    with pytest.raises(ArchiveError, match="not an observation archive"):
        ArchiveReader(tmp_path / "empty")
    junk = tmp_path / "junk"
    junk.mkdir()
    (junk / "data.mdb").write_bytes(b"not lmdb" * 512)
    with pytest.raises(ArchiveError, match="cannot open"):
        ArchiveReader(junk)
    assert issubclass(ArchiveError, RuntimeError)
    assert readcon_db.ArchiveError is ArchiveError


def test_lookup_errors_and_closed_reader(tmp_path):
    _write_archive(tmp_path / "a", _rows(2))
    reader = ArchiveReader(tmp_path / "a")
    with pytest.raises(KeyError):
        reader.get(9)
    with pytest.raises(KeyError):
        reader.get(0, 1)
    with pytest.raises(KeyError):
        reader.text(9)
    with pytest.raises(KeyError):
        reader.n_frames(9)
    with pytest.raises(KeyError):
        reader.trajectory(9)
    with pytest.raises(KeyError):
        reader.source(9)
    with pytest.raises(IndexError):
        reader[2]
    with pytest.raises(IndexError):
        reader[-3]
    assert "observations=2" in repr(reader)
    reader.close()
    reader.close()
    assert "closed" in repr(reader)
    for call in (len, list, lambda r: r[0], lambda r: r.get(0), lambda r: r.keys()):
        with pytest.raises(ValueError, match="closed"):
            call(reader)


def test_caller_order_rejects_ids_that_are_not_a_permutation(tmp_path):
    path = tmp_path / "corpus"
    db = ConCorpus(str(path))
    atoms = [
        readcon.Atom("Cu", 0.0, 0.0, 0.0, atom_id=4),
        readcon.Atom("Cu", 1.0, 0.0, 0.0, atom_id=5),
    ]
    db.append_trajectory_frames(
        0, [readcon.ConFrame((5.0, 5.0, 5.0), (90.0, 90.0, 90.0), atoms)]
    )
    del db
    with ArchiveReader(path) as reader:
        obs = reader[0]
        assert obs.energy is None
        with pytest.raises(ValueError, match="out of range"):
            obs.caller_order


_APPEND_ONE = """
import sys
from readcon_db import ObservationArchive
with ObservationArchive(sys.argv[1], [1, 8, 1], [25.0, 25.0, 25.0]) as a:
    a.append([0.5] * 9, [0.0] * 9, -1.5)
    a.flush()
"""


def test_refresh_sees_rows_another_process_appended(tmp_path):
    _write_archive(tmp_path / "a", _rows(1))
    with ArchiveReader(tmp_path / "a") as reader:
        assert len(reader) == 1
        subprocess.run(
            [sys.executable, "-c", _APPEND_ONE, str(tmp_path / "a")], check=True
        )
        assert len(reader) == 1
        assert reader.refresh() == 2
        assert reader[1].energy == -1.5


# ---------------------------------------------------------------------------
# A real archive against the C ABI text path
# ---------------------------------------------------------------------------


def _con_columns(text):
    """Energy and the coordinate rows of one CON frame, parsed by hand."""
    lines = text.split("\n")
    energy = json.loads(lines[1])["energy"]
    counts = [int(c) for c in lines[7].split()]
    rows, i = [], 9
    for count in counts:
        i += 2  # symbol line, "Coordinates of Component" line
        rows.extend([float(v) for v in lines[i + j].split()[:3]] for j in range(count))
        i += count
    return energy, np.array(rows)


_CAPI_DUMP = """
import ctypes, json, sys
lib = ctypes.CDLL(sys.argv[1])
lib.rkrdb_open_readonly.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_size_t)]
lib.rkrdb_get_frame_text.argtypes = [
    ctypes.c_size_t, ctypes.c_uint64, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_size_t,
]
h = ctypes.c_size_t()
assert lib.rkrdb_open_readonly(sys.argv[2].encode(), ctypes.byref(h)) == 0
buf = ctypes.create_string_buffer(1 << 22)
texts = []
for traj in range(1 << 20):
    if lib.rkrdb_get_frame_text(h.value, traj, 0, buf, len(buf)) <= 0:
        break
    texts.append(buf.value.decode())
json.dump(texts, sys.stdout)
"""


@pytest.mark.skipif(
    not os.environ.get("READCON_DB_CAPI_LIB"),
    reason="set READCON_DB_CAPI_LIB to a libreadcon_db built with the capi feature",
)
def test_archive_matches_the_c_abi_text_path(tmp_path):
    """READCON_DB_REAL_ARCHIVE names an archive to compare, else one is written."""
    real = os.environ.get("READCON_DB_REAL_ARCHIVE")
    if real:
        archive = Path(real)
    else:
        archive = tmp_path / "obs-archive" / "observations.rdb"
        _write_archive(archive.parent, _rows(4))
    lib = os.environ["READCON_DB_CAPI_LIB"]
    # A second LMDB library in this process would open the same environment
    # twice, so the C ABI reads in a child process.
    out = subprocess.run(
        [sys.executable, "-c", _CAPI_DUMP, lib, str(archive)],
        check=True,
        capture_output=True,
        text=True,
    )
    texts = json.loads(out.stdout)
    assert texts
    with ArchiveReader(archive) as reader:
        assert len(reader) == len(texts)
        assert reader.keys() == [(t, 0) for t in range(len(texts))]
        for obs, text in zip(reader, texts):
            assert obs.text == text
            ref = readcon.read_con_string(text)[0]
            energy, coords = _con_columns(text)
            assert obs.energy == energy == ref.energy
            np.testing.assert_array_equal(obs.frame.coords_array(), coords)
            np.testing.assert_array_equal(obs.frame.coords_array(), ref.coords_array())
            np.testing.assert_array_equal(obs.frame.forces_array(), ref.forces_array())
            assert sorted(obs.caller_order) == list(range(obs.natoms))
