"""Authoring remains usable without any managed runtime installation."""

import subprocess
import sys


def test_sdk_can_author_and_describe_without_runtime_dependencies():
    script = """
import importlib.abc
import sys

class RejectRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {
            'segmentstream_runtime', 'dagster_postgres', 'dagster_webserver',
            'dagster_graphql', 'dagster_gcp',
        } or fullname.startswith('segmentstream.runtime'):
            raise AssertionError('SDK imported managed runtime dependency: ' + fullname)

sys.meta_path.insert(0, RejectRuntime())
import dagster as dg
import segmentstream as s

@dg.asset
def example():
    return 1

result = s.describe(dg.Definitions(assets=[example]))
assert result['assets'][0]['key'] == 'example'
assert not hasattr(s, 'runtime')
"""
    subprocess.run([sys.executable, "-I", "-c", script], check=True, capture_output=True, text=True)
