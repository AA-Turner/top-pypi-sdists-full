"""Start packaged services with local credentials and host-visible runtime assets."""
import json
import os
import shutil
import sys
from pathlib import Path


def main():
    root = Path(os.environ['CF_LOCAL_ROOT'])
    credentials = json.loads((root / 'credentials.json').read_text())
    if credentials.get('DEEPSEEK_API_KEY'):
        os.environ['DEEPSEEK_API_KEY'] = credentials['DEEPSEEK_API_KEY']
    if sys.argv[1] == 'worker':
        binary = next(Path('/opt/openai').rglob('bin/codex'))
        shutil.copy2(binary, root / 'assets/codex')
        shutil.copy2('/etc/ssl/certs/ca-certificates.crt', root / 'assets/ca-certificates.crt')
        from cosmosforge.server.cli import worker
        worker()
    else:
        from cosmosforge.server.queue import job_queue
        job_queue.initialize()
        from cosmosforge.server.cli import serve
        serve(host='0.0.0.0', port=18080, api_only=True, read_only=False)


if __name__ == '__main__':
    main()
