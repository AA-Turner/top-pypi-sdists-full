"""Use the image's named agent account for Harbor agent commands."""

import re
import stat
from dataclasses import dataclass


ROOT_USERS = (None, 0, "0", "root")


def named_user(user):
    return isinstance(user, str) and user not in ROOT_USERS and bool(
        re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.-]*", user)
    )


@dataclass(frozen=True)
class Identity:
    name: str
    uid: int
    gid: int
    home: str

    @classmethod
    def from_passwd(cls, name, data):
        fields = data.decode(errors="strict").rstrip("\n").split(":")
        if (len(fields) != 7 or fields[0] != name or not fields[2].isdecimal()
                or not fields[3].isdecimal() or not fields[5].startswith("/")
                or "\n" in fields[5]):
            raise ValueError(f"Invalid image account for Kubernetes agent user {name!r}")
        uid, gid = int(fields[2]), int(fields[3])
        if not (0 < uid < 2**32 - 1 and 0 <= gid < 2**32 - 1):
            raise ValueError(f"Invalid UID or GID for Kubernetes agent user {name!r}")
        return cls(name, uid, gid, fields[5])

    def command(self):
        return [
            "/usr/bin/setpriv", "--reuid", str(self.uid), "--regid", str(self.gid),
            "--init-groups", "--no-new-privs", "--inh-caps=-all", "--ambient-caps=-all",
            "--", "/usr/bin/env", f"HOME={self.home}", f"USER={self.name}", f"LOGNAME={self.name}",
        ]

    def solution_member(self, member):
        # Preserve private file modes while giving the image account access to
        # the uploaded oracle package. Never install set-ID bits from the host.
        member.uid, member.gid = self.uid, self.gid
        member.uname, member.gname = "", ""
        member.mode &= ~(stat.S_ISUID | stat.S_ISGID)
        return member


async def prepare(environment, name):
    async def call(args):
        return await environment._call(
            ["exec", environment.pod, "--", *environment._guard(args)], timeout=30
        )

    try:
        _, passwd, _ = await call(["getent", "passwd", name])
        identity = Identity.from_passwd(name, passwd)
        # Test the UID transition under the same runtime policy as the agent.
        await call([*identity.command(), "/bin/true"])
        # Harbor collects output using its root transport. The solution upload
        # sets ownership separately when Harbor sends the solution.
        await call(["chown", "--no-dereference", "--", f"{identity.uid}:{identity.gid}",
                    "/logs/agent", "/logs/artifacts"])
        return identity
    except (RuntimeError, ValueError) as exc:
        raise ValueError(f"Unable to prepare Kubernetes agent user {name!r}: {exc}") from exc
