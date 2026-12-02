"""Unit tests for resmoke_proxy.py."""

import os
import tempfile
from unittest.mock import patch

import db_contrib_tool.clients.resmoke_proxy as under_test


def _write_yaml(path: str, contents: str) -> None:
    with open(path, "w") as fh:
        fh.write(contents)


class TestEnableLastPatch:
    def test_lazy_load_omits_flag_by_default(self):
        proxy = under_test.ResmokeProxy(["resmoke.py"])

        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                def fake_run(cmd, **kwargs):
                    assert "--include-last-patch" not in cmd
                    _write_yaml(
                        "multiversion-config.yml",
                        "last_lts_fcv: '7.0'\nlast_continuous_fcv: '8.0'\n",
                    )

                    class _Result:
                        returncode = 0

                    return _Result()

                with patch.object(under_test.subprocess, "run", side_effect=fake_run):
                    constants = proxy.get_multiversion_constants()
            finally:
                os.chdir(cwd)

        assert constants.last_lts_fcv == "7.0"
        assert constants.last_continuous_fcv == "8.0"
        assert constants.last_patch_version is None

    def test_enable_last_patch_appends_flag(self):
        proxy = under_test.ResmokeProxy(["resmoke.py"])
        proxy.enable_last_patch()

        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                def fake_run(cmd, **kwargs):
                    assert "--include-last-patch" in cmd
                    _write_yaml(
                        "multiversion-config.yml",
                        "last_lts_fcv: '7.0'\n"
                        "last_continuous_fcv: '8.0'\n"
                        "last_patch_version: '9.0.1'\n",
                    )

                    class _Result:
                        returncode = 0

                    return _Result()

                with patch.object(under_test.subprocess, "run", side_effect=fake_run):
                    constants = proxy.get_multiversion_constants()
            finally:
                os.chdir(cwd)

        assert constants.last_patch_version == "9.0.1"
