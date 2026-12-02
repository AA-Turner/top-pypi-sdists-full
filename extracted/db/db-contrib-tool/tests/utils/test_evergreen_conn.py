"""Unit tests for db_contrib_tool/utils/evergreen_conn.py."""

import os.path
import unittest

from evergreen import RetryingEvergreenApi

from db_contrib_tool.config import SetupReproEnvConfig
from db_contrib_tool.utils import evergreen_conn


class TestEvergreenConnBase(unittest.TestCase):
    def setUp(self):
        raw_yaml = {
            "evergreen_tasks": {
                "binary": ["compile", "archive_dist_test"],
                "symbols": ["archive_dist_test_debug"],
                "push": ["push"],
            },
            "evergreen_buildvariants": [
                {
                    "name": "macos-any",
                    "edition": "base",
                    "platform": "osx",
                    "architecture": "x86_64",
                },
                {
                    "name": "macos-4.0",
                    "edition": "base",
                    "platform": "osx",
                    "architecture": "x86_64",
                    "versions": ["4.0"],
                },
            ],
        }
        evergreen_conn.SETUP_REPRO_ENV_CONFIG = SetupReproEnvConfig(**raw_yaml)


class TestGetEvgApi(unittest.TestCase):
    def test_incorrect_evergreen_config(self):
        evergreen_config = "some-random-file-i-hope-does-not-exist"
        self.assertRaises(Exception, evergreen_conn.get_evergreen_api, evergreen_config)

    def test_passing_dummy_evergreen_config(self):
        evergreen_config = os.path.join("tests", "data", "dummy_dot_evergreen.yml")
        evg_api = evergreen_conn.get_evergreen_api(evergreen_config)
        self.assertIsInstance(evg_api, RetryingEvergreenApi)
