"""An error of the OS is an OSError, whatever it says, and never a ValueError."""

import errno
from pathlib import Path

from network_namespace import run_in_network_namespace
from test_unreachable_receiver import UNICAST


def test_an_invalid_argument_is_an_error_of_the_os() -> None:
    result = run_in_network_namespace(
        f"""
import shutil, subprocess

sys.path.insert(0, {str(Path(__file__).parent)!r})
from test_unreachable_receiver import UNICAST

if not shutil.which("ip"):
    print("needs the ip command", file=sys.stderr)
    sys.exit(77)

def ip(command):
    subprocess.run(["ip", *command.split()], check=True)

# Linux refuses to send into a blackhole with EINVAL.
ip("route del local 127.0.0.1 dev lo table local")
ip("route del local 127.0.0.0/8 dev lo table local")
ip("route add blackhole 127.0.0.1")
raised = {{}}
for name, opened in UNICAST.items():
    sender, send = opened(4048)
    try:
        send(1)
    except Exception as error:
        raised[name] = [isinstance(error, OSError), getattr(error, "errno", None)]
print(json.dumps(raised))
"""
    )
    assert result == {name: [True, errno.EINVAL] for name in UNICAST}
