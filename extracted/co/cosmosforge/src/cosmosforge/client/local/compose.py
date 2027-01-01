"""Generate an isolated Compose project and a self-contained runtime build context."""
import os
import shutil
from pathlib import Path

import yaml

from cosmosforge import __version__


def render(cfg, *, bootstrap_mirrors=False):
    root = Path(cfg['root'])
    runtime = root / 'runtime'
    runtime.mkdir(exist_ok=True)
    package = Path(__file__).parents[2]
    target = runtime / 'cosmosforge'
    shutil.copytree(package, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    from cosmosforge.core.environment.harbor_settings import _setting_path
    for name, env, relative in (
        ('ds.toml', 'COSMOSFORGE_CODEX_CONFIG', 'codex-config/ds.toml'),
        ('terminal-bench-science.toml', 'COSMOSFORGE_RUBRIC', 'rubrics/terminal-bench-science.toml')):
        shutil.copy2(_setting_path(env, relative, name), target / 'data' / name)
    shutil.copy2(Path(__file__).parent / 'assets/Dockerfile', runtime / 'Dockerfile')
    requirements = ['typer>=0.12', 'fastapi>=0.110', 'uvicorn>=0.29', 'httpx>=0.27',
                    'anyio>=4', 'python-multipart>=0.0.9', 'rich>=13', 'pyyaml>=6',
                    'toml>=0.10', 'tomli-w>=1.2', 'psycopg[binary,pool]>=3.2,<4', 'harbor==0.25.0']
    (runtime / 'requirements.txt').write_text('\n'.join(requirements) + '\n')
    registry = os.environ.get('COSMOSFORGE_DOCKER_MIRROR', 'docker.1ms.run').rstrip('/')
    bootstrap_args = {}
    if bootstrap_mirrors:
        bootstrap_args = {
            'REGISTRY_PREFIX': f'{registry}/library/' if registry else '',
            'NPM_REGISTRY': os.environ.get('COSMOSFORGE_NPM_MIRROR', 'https://registry.npmmirror.com'),
        }
        for env, primary, fallback, default_mirror in (
            ('COSMOSFORGE_APT_MIRROR', 'APT_MIRROR', 'APT_FALLBACK_MIRROR', 'mirrors.aliyun.com'),
            ('COSMOSFORGE_PYPI_MIRROR', 'PIP_INDEX_URL', 'PIP_FALLBACK_INDEX_URL',
             'https://pypi.tuna.tsinghua.edu.cn/simple'),
        ):
            if source := os.environ.get(env):
                bootstrap_args[primary] = source
            else:
                bootstrap_args[fallback] = default_mirror
    common = {'image': f"cosmosforge-local:{__version__}", 'build': {'context': str(runtime), 'args': bootstrap_args},
              'user': f'{os.getuid()}:{os.getgid()}', 'init': True,
              'volumes': [{'type': 'bind', 'source': str(root), 'target': str(root)}],
              'environment': {'COSMOSFORGE_ROOT': str(root / 'state'),
                  'COSMOSFORGE_LOCAL_SERVICE': '1', 'CF_LOCAL_ROOT': str(root),
                  'HOME': str(root / 'home'), 'TMPDIR': str(root / 'tmp'),
                  'COSMOSFORGE_DATABASE_URL': 'postgresql://cf:' + cfg['db_password'] + '@db/cf',
                  'COSMOSFORGE_NGRAM_CORPUS': str(root / 'corpus'),
                  'COSMOSFORGE_CODEX_BINARY': str(root / 'assets/codex'),
                  'COSMOSFORGE_CA_BUNDLE': str(root / 'assets/ca-certificates.crt'),
                  'COSMOSFORGE_PG_POOL_SIZE': '2', 'COSMOSFORGE_REVIEW_RETRIES': '0',
                  'COSMOSFORGE_SKIP_STARTUP_NETWORK_SWEEP': '1',
                  'COSMOSFORGE_FALLBACK_PROXY': '',
                  **{name: os.environ[name] for name in (
                      'COSMOSFORGE_DOCKER_MIRROR', 'COSMOSFORGE_APT_MIRROR',
                      'COSMOSFORGE_UBUNTU_APT_MIRROR', 'COSMOSFORGE_APK_MIRROR',
                      'COSMOSFORGE_PYPI_MIRROR', 'COSMOSFORGE_NPM_MIRROR') if name in os.environ}},
              'depends_on': {'db': {'condition': 'service_healthy'}},
              'entrypoint': ['python', '-m', 'cosmosforge.server.local.bootstrap']}
    api = {**common, 'command': ['api'], 'healthcheck': {
              'test': ['CMD', 'python', '-c', "import urllib.request; urllib.request.urlopen('http://127.0.0.1:18080/readyz', timeout=3)"],
              'interval': '3s', 'timeout': '5s', 'retries': 30}, 'ports': [f"127.0.0.1:{cfg['port']}:18080"]}
    worker = {**common, 'command': ['worker'], 'hostname': cfg['project'],
              # Existing lease recovery uses host PIDs; share only the PID namespace,
              # not the network, so process identities remain valid across restarts.
              'pid': 'host', 'stop_grace_period': '24h',
              'healthcheck': {'test': ['CMD', 'docker', 'info', '--format', '{{.ServerVersion}}'],
                              'interval': '10s', 'timeout': '5s', 'retries': 3},
              'group_add': [str(Path(cfg['socket']).stat().st_gid)],
              'volumes': common['volumes'] + [{'type': 'bind', 'source': cfg['socket'],
                                             'target': '/var/run/docker.sock'}]}
    if upstream := os.environ.get('COSMOSFORGE_UPSTREAM_SSH'):
        worker['environment'] = {**common['environment'], 'COSMOSFORGE_UPSTREAM_SSH': upstream}
        for name in ('COSMOSFORGE_UPSTREAM_SSH_CONFIG', 'COSMOSFORGE_UPSTREAM_RELAY',
                     'COSMOSFORGE_UPSTREAM_TOKEN_HELPER', 'COSMOSFORGE_UPSTREAM_ACR_REPOSITORY'):
            if value := os.environ.get(name):
                worker['environment'][name] = value
        if directory := os.environ.get('COSMOSFORGE_UPSTREAM_CLIENT_DIR'):
            relay_directory = str(Path(directory).expanduser().resolve(strict=True))
            worker['volumes'].append({'type': 'bind', 'source': relay_directory, 'target': relay_directory})
    document = {'name': cfg['project'], 'services': {
        'db': {'image': bootstrap_args.get('REGISTRY_PREFIX', '') + 'postgres:17-bookworm',
               'environment': {'POSTGRES_USER': 'cf', 'POSTGRES_DB': 'cf',
                               'POSTGRES_PASSWORD': cfg['db_password']},
               'volumes': ['database:/var/lib/postgresql/data'],
               'healthcheck': {'test': ['CMD-SHELL', 'pg_isready -U cf -d cf'],
                               'interval': '2s', 'timeout': '3s', 'retries': 30}},
        'api': api, 'worker': worker}, 'volumes': {'database': {}}}
    # Escape interpolation for literal dollar characters in user-selected paths.
    text = yaml.safe_dump(document, sort_keys=False).replace('$', '$$')
    path = root / 'compose.yaml'
    from .settings import private_text

    private_text(path, text)
