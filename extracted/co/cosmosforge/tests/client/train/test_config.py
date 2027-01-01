import stat
import subprocess
import zipfile

import pytest
from cosmosforge.client.train import config


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    key = tmp_path / 'test-key'
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key)], check=True)
    target = tmp_path / 'access.zip'
    with zipfile.ZipFile(target, 'w') as archive:
        archive.write(key, 'user/id_ed25519')
        archive.write(key.with_suffix('.pub'), 'user/id_ed25519.pub')
        archive.writestr('user/连接说明.md', 'Host storage\n HostName example.com\n User alice\n IdentityFile ~/.ssh/key\n')
    monkeypatch.setattr(config, 'ROOT', tmp_path / 'config')
    return target


def test_import_key_and_configuration(bundle):
    result = config.configure(bundle)
    assert result['host'] == 'example.com'
    assert result['user'] == 'alice'
    assert result['port'] == 22
    from pathlib import Path
    assert stat.S_IMODE(Path(result['identity_file']).stat().st_mode) == 0o600
    assert stat.S_IMODE((config.ROOT / 'config.json').stat().st_mode) == 0o600
    assert config.load() == result


@pytest.mark.parametrize('extra,content', [
    ('../escape', 'x'),
    ('other/连接说明.md', 'HostName attacker\nUser root'),
    ('other/id_ed25519', 'bad'),
])
def test_bundle_rejects_traversal_and_ambiguity(bundle, extra, content):
    with zipfile.ZipFile(bundle, 'a') as archive:
        archive.writestr(extra, content)
    with pytest.raises(ValueError):
        config.configure(bundle)
    assert not (config.ROOT / 'config.json').exists()


def test_instruction_shell_is_not_executed(bundle, tmp_path):
    marker = tmp_path / 'executed'
    with zipfile.ZipFile(bundle, 'a') as archive:
        archive.writestr('instructions.sh', f'touch {marker}')
    config.configure(bundle)
    assert not marker.exists()


def test_invalid_key_does_not_replace_configuration(bundle):
    original = config.configure(bundle)
    with zipfile.ZipFile(bundle, 'w') as archive:
        archive.writestr('id_ed25519', 'not a key')
        archive.writestr('id_ed25519.pub', 'not a public key')
        archive.writestr('连接说明.md', 'HostName other\nUser alice\n')
    with pytest.raises(ValueError):
        config.configure(bundle)
    assert config.load() == original


@pytest.mark.parametrize('filename', ['README.md', 'ssh_config', '使用说明.txt', 'garbled-name.md'])
def test_renamed_connection_notes(bundle, filename):
    with zipfile.ZipFile(bundle) as archive:
        entries = [(i.filename, archive.read(i)) for i in archive.infolist()]
    with zipfile.ZipFile(bundle, 'w') as archive:
        for path, content in entries:
            archive.writestr('nested/' + filename if path.endswith('连接说明.md') else path, content)
    assert config.configure(bundle)['host'] == 'example.com'


def test_duplicate_same_connection_is_allowed(bundle):
    with zipfile.ZipFile(bundle, 'a') as archive:
        archive.writestr('ssh_config', 'hostname example.com\nuser alice\nport 22 # default\n')
    assert config.configure(bundle)['user'] == 'alice'
