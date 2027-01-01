import json
from typer.testing import CliRunner
from cosmosforge.client import cli
from cosmosforge.client.train import commands


def test_table_hides_internal_metadata_and_json_retains_it(monkeypatch):
    data = {'items': [{'name': 'dataset', 'operation': {'state': 'completed',
             'updated_at': 1796115418, 'source_executable_files': {'task': ['solution/solve.sh']}}}],
            'operation': None, 'path': '/mnt/oss-datasets/alice'}
    monkeypatch.setattr(commands, 'invoke', lambda request: data)
    runner = CliRunner()
    result = runner.invoke(cli.app, ['folders', '--train'])
    assert result.exit_code == 0, result.output
    assert 'Folder' in result.output and 'completed' in result.output
    assert 'source_executable_files' not in result.output
    assert 'solution/solve.sh' not in result.output
    result = runner.invoke(cli.app, ['folders', '--train', '--output', 'json'])
    assert json.loads(result.stdout) == data
    result = runner.invoke(cli.app, ['folders', '--train', '--names-only'])
    assert json.loads(result.stdout) == ['dataset']


def test_sort_and_empty_catalog(monkeypatch):
    data = {'items': [{'name': 'a', 'operation': {'updated_at': 1}},
                      {'name': 'z', 'operation': {'updated_at': 2}}]}
    monkeypatch.setattr(commands, 'invoke', lambda request: data)
    runner = CliRunner()
    result = runner.invoke(cli.app, ['folders', '--train', '--names-only'])
    assert json.loads(result.stdout) == ['z','a']
    result = runner.invoke(cli.app, ['folders', '--train', '--names-only', '--sort', 'name'])
    assert json.loads(result.stdout) == ['a','z']
    data['items'] = []
    result = runner.invoke(cli.app, ['folders', '--train'])
    assert 'No folders found.' in result.output


def test_train_sizes_display_mb_and_keep_json_bytes(monkeypatch):
    data = {'items': [{'name': 'dataset', 'size_bytes': 12345678}], 'operation': None}
    monkeypatch.setattr(commands, 'invoke', lambda request: data)
    runner = CliRunner()
    for args in (['folders'], ['folder', 'dataset']):
        result = runner.invoke(cli.app, [*args, '--train'])
        assert result.exit_code == 0, result.output
        assert 'Size (MB)' in result.output
        assert '12.35' in result.output
    result = runner.invoke(cli.app, ['folders', '--train', '--output', 'json'])
    assert json.loads(result.stdout)['items'][0]['size_bytes'] == 12345678
