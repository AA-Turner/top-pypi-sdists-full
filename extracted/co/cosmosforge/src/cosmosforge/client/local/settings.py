"""Local-only connection state; never changes the cloud configuration."""
import json
import os
import tempfile
from contextvars import ContextVar
from pathlib import Path

import typer

active = ContextVar('cosmosforge_local', default=False)


def config_path():
    return Path(os.environ.get('COSMOSFORGE_LOCAL_CONFIG',
                               Path.home() / '.cosmosforge/local.json'))


def read():
    try:
        return json.loads(config_path().read_text())
    except FileNotFoundError:
        raise typer.BadParameter('Local service is not configured. Run `cf local init`.') from None


def private_text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix=f'.{path.name}-', delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def private_json(path, value):
    private_text(path, json.dumps(value, indent=2))


def source_path(path):
    return os.path.abspath(os.path.expanduser(str(path)))
