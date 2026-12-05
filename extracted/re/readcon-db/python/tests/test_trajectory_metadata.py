"""Trajectory metadata: one JSON object per trajectory, beside its frames."""

import pytest
import readcon
from readcon_db import ArchiveReader, ConCorpus


def _frame(x):
    atoms = [
        readcon.Atom("Cu", x, 0.0, 0.0, atom_id=0),
        readcon.Atom("H", x + 1.0, 0.0, 0.0, atom_id=1),
    ]
    return readcon.ConFrame((10.0, 10.0, 10.0), (90.0, 90.0, 90.0), atoms)


def test_metadata_round_trips_and_survives_appends(tmp_path):
    path = tmp_path / "band.rdb"
    summary = {
        "barrier_eV": 1.078,
        "oracle_calls": 85,
        "converged": True,
        "units": {"energy": "eV"},
    }
    db = ConCorpus(str(path))
    db.append_trajectory_frames(0, [_frame(0.0), _frame(0.5)])
    assert db.trajectory_metadata(0) is None
    db.set_trajectory_metadata(0, summary)
    assert db.trajectory_metadata(0) == summary
    db.extend_trajectory_str(0, readcon.write_con_string([_frame(1.0)]), "band")
    assert db.trajectory_metadata(0) == summary
    with pytest.raises(KeyError):
        db.trajectory_metadata(3)
    with pytest.raises(KeyError):
        db.set_trajectory_metadata(3, {"a": 1})
    del db
    with ArchiveReader(path) as reader:
        assert reader.n_frames(0) == 3
        assert reader.trajectory_metadata(0) == summary
        with pytest.raises(KeyError):
            reader.trajectory_metadata(9)


def test_metadata_must_be_a_dict(tmp_path):
    db = ConCorpus(str(tmp_path / "c"))
    db.append_trajectory_frames(0, [_frame(0.0)])
    with pytest.raises(TypeError):
        db.set_trajectory_metadata(0, [1, 2])
