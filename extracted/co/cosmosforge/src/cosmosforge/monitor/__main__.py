"""Run the dashboard independently of cf-server."""

import argparse
import logging
import os
from pathlib import Path

import uvicorn

from cosmosforge import __version__

from .app import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18088)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--live-interval", type=int, default=15)
    parser.add_argument("--history-interval", type=int, default=20)
    parser.add_argument("--proxy-dir", type=Path, help="Directory containing the active Nginx upstream includes")
    parser.add_argument("--live-only", action="store_true")
    args = parser.parse_args()
    dsn = os.environ.get("COSMOSFORGE_MONITOR_DATABASE_URL")
    password = os.environ.get("COSMOSFORGE_MONITOR_PASSWORD", "")
    kubeconfig = os.environ.get("COSMOSFORGE_MONITOR_KUBECONFIG")
    namespace = os.environ.get("COSMOSFORGE_MONITOR_NAMESPACE")
    if not dsn or len(password) < 16:
        parser.error("Set COSMOSFORGE_MONITOR_DATABASE_URL and a monitor password of at least 16 characters")
    if args.live_interval < 15 or args.history_interval < 20:
        parser.error("Minimum polling intervals are 15 seconds live and 20 seconds historical")
    if bool(kubeconfig) != bool(namespace):
        parser.error("Set both monitoring kubeconfig and namespace to enable Kubernetes sampling")
    root = (Path(os.environ.get("COSMOSFORGE_ROOT", "/data/cosmosforge")) / "runs").resolve()
    state_dir = args.state_dir.resolve()
    if state_dir.is_relative_to(root):
        parser.error("Monitor state must be outside the production runs tree")
    logging.basicConfig(level=logging.INFO)
    app = create_app(dsn=dsn, root=root, state_dir=state_dir, password=password,
                     live_interval=args.live_interval, history_interval=args.history_interval,
                     kubeconfig=kubeconfig, namespace=namespace, history_enabled=not args.live_only,
                     singapore_ssh_config=os.environ.get("COSMOSFORGE_MONITOR_SINGAPORE_SSH_CONFIG"),
                     proxy_dir=args.proxy_dir,
                     release=os.environ.get("COSMOSFORGE_MONITOR_RELEASE", __version__))
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False, server_header=False)


if __name__ == "__main__":
    main()
