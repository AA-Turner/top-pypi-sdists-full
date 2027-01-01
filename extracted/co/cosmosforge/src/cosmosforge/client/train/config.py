"""Import a bounded access bundle without executing its instructions."""
import json
import os
import re
import subprocess
import tempfile
import uuid
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path.home() / '.cosmosforge' / 'train'


def name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', value):
        raise ValueError('Invalid name: use 1-128 letters, digits, dots, underscores or hyphens.')
    return value


def load():
    try:
        cfg = json.loads((ROOT / 'config.json').read_text())
    except FileNotFoundError:
        raise ValueError('Run cf train configure ACCESS_BUNDLE.zip first.') from None
    try:
        name(cfg['host']); name(cfg['user'])
        if not 1 <= int(cfg['port']) <= 65535:
            raise ValueError('Invalid SSH port.')
        if not Path(cfg['identity_file']).is_file():
            raise ValueError('Train SSH identity file is missing; import your access bundle again.')
    except (KeyError, TypeError):
        raise ValueError('Invalid train configuration; import your access bundle again.') from None
    return cfg


def configure(bundle):
    with zipfile.ZipFile(bundle) as archive:
        members = archive.infolist()
        if len(members) > 30 or sum(x.file_size for x in members) > 1024 * 1024:
            raise ValueError('Access bundle exceeds allowed size.')
        for item in members:
            path = PurePosixPath(item.filename)
            if path.is_absolute() or '..' in path.parts or '\\' in item.filename:
                raise ValueError('Unsafe bundle path.')
        def one(basename):
            matches = [x for x in members if PurePosixPath(x.filename).name == basename]
            if len(matches) != 1:
                raise ValueError(f'Bundle must contain exactly one {basename}.')
            return archive.read(matches[0])
        private, public = one('id_ed25519'), one('id_ed25519.pub')
        # ZIP producers can rename notes or encode non-ASCII filenames differently.
        # Discover SSH directives by content, never execute the documentation.
        candidates = []
        for item in members:
            if item.is_dir() or PurePosixPath(item.filename).name in {'id_ed25519', 'id_ed25519.pub'}:
                continue
            if '__MACOSX' in PurePosixPath(item.filename).parts or PurePosixPath(item.filename).name.startswith('._'):
                continue
            try:
                notes = archive.read(item).decode('utf-8-sig')
            except UnicodeDecodeError:
                continue
            fields = {}
            for key in ('HostName', 'User', 'Port'):
                values = re.findall(r'^\s*' + key + r'\s+([^\s#]+)[ \t]*(?:#[^\n]*)?$', notes, re.M | re.I)
                values = list(dict.fromkeys(values))
                if len(values) > 1:
                    raise ValueError(f'Ambiguous SSH {key} in bundle; provide one storage connection.')
                if values:
                    fields[key] = values[0]
            if 'HostName' in fields and 'User' in fields:
                fields.setdefault('Port', '22')
                if fields not in candidates:
                    candidates.append(fields)
        if len(candidates) != 1:
            raise ValueError('Bundle must describe one SSH connection (HostName and User, optional Port); note filenames do not matter.')
        fields = candidates[0]
        cfg = {'host': name(fields['HostName']), 'user': name(fields['User']),
               'port': int(fields['Port'])}
        if not 1 <= cfg['port'] <= 65535:
            raise ValueError('Invalid SSH port.')
    if ROOT.is_symlink():
        raise ValueError('Train configuration directory must not be a symlink.')
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    ROOT.chmod(0o700)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        key = Path(tmp) / 'key'
        key.write_bytes(private); key.chmod(0o600)
        result = subprocess.run(['ssh-keygen', '-y', '-P', '', '-f', str(key)],
                                capture_output=True, text=True, timeout=10)
        if result.returncode or result.stdout.split()[:2] != public.decode().split()[:2]:
            raise ValueError('Invalid, encrypted, or mismatched SSH key pair.')
        destination = ROOT / ('identity-' + uuid.uuid4().hex)
        os.replace(key, destination)
        cfg['identity_file'] = str(destination)
        config = Path(tmp) / 'config.json'
        config.write_text(json.dumps(cfg)); config.chmod(0o600)
        os.replace(config, ROOT / 'config.json')
    return cfg
