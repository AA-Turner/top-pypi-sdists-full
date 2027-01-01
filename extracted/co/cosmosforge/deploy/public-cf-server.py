#!/usr/bin/python3
"""Public SSH bootstrap entry point; the service owns token storage."""

import getpass
import socket
import sys

SOCKET_PATH = "/data/cosmosforge/provision.sock"


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] != "provision-user":
        print("usage: cf-server provision-user USER", file=sys.stderr)
        return 2
    user = getpass.getuser()
    if sys.argv[2] != user:
        print("cannot provision another account", file=sys.stderr)
        return 1
    try:
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(10)
            connection.connect(SOCKET_PATH)
            connection.sendall((user + "\n").encode("ascii"))
            response = connection.makefile("r").readline().strip()
    except OSError as exc:
        print(f"token provision service unavailable: {exc}", file=sys.stderr)
        return 1
    if not response.startswith("TOKEN="):
        print(response or "token provision failed", file=sys.stderr)
        return 1
    print(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
