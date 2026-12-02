import os
import stat as stat_module
from collections.abc import Callable
from typing import IO, Self

import paramiko


class SFTPCredentialError(Exception):
    pass


def _open_ssh_and_sftp(
    host: str,
    *,
    port: int,
    username: str,
    private_key: str | paramiko.PKey | None,
    password: str | None,
) -> tuple[paramiko.SSHClient, paramiko.SFTPClient]:
    if private_key is None and password is None:
        raise SFTPCredentialError("Must specify either a private key or a password.")
    ssh = paramiko.SSHClient()
    # ruff: ignore[ssh-no-host-key-verification]
    # The platform does not hold host keys for dynamic customer SFTP endpoints.
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        if private_key is not None:
            if isinstance(private_key, str):
                ssh.connect(
                    host, port=port, username=username, key_filename=private_key
                )
            else:
                ssh.connect(host, port=port, username=username, pkey=private_key)
        else:
            ssh.connect(host, port=port, username=username, password=password)
        sftp = ssh.open_sftp()
    except Exception:
        ssh.close()
        raise
    return ssh, sftp


class SFTPConnection:
    """Connection façade over paramiko.SFTPClient providing the pysftp-style API
    that this codebase relies on.
    """

    def __init__(
        self,
        host: str,
        *,
        port: int = 22,
        username: str,
        private_key: str | paramiko.PKey | None = None,
        password: str | None = None,
    ) -> None:
        self._ssh, self._sftp = _open_ssh_and_sftp(
            host,
            port=port,
            username=username,
            private_key=private_key,
            password=password,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()

    def close(self) -> None:
        try:
            self._sftp.close()
        finally:
            self._ssh.close()

    def listdir(self, path: str = ".") -> list[str]:
        return self._sftp.listdir(path)

    def listdir_attr(self, path: str = ".") -> list[paramiko.SFTPAttributes]:
        return self._sftp.listdir_attr(path)

    def stat(self, path: str) -> paramiko.SFTPAttributes:
        return self._sftp.stat(path)

    def lstat(self, path: str) -> paramiko.SFTPAttributes:
        return self._sftp.lstat(path)

    def chmod(self, path: str, mode: int) -> None:
        self._sftp.chmod(path, mode)

    def isdir(self, path: str) -> bool:
        try:
            attrs = self._sftp.stat(path)
        except OSError:
            return False
        return stat_module.S_ISDIR(attrs.st_mode or 0)

    def isfile(self, path: str) -> bool:
        try:
            attrs = self._sftp.stat(path)
        except OSError:
            return False
        return stat_module.S_ISREG(attrs.st_mode or 0)

    def exists(self, path: str) -> bool:
        try:
            self._sftp.stat(path)
        except OSError:
            return False
        return True

    def rename(self, src: str, dest: str) -> None:
        self._sftp.rename(src, dest)

    def mkdir(self, path: str, mode: int = 0o777) -> None:
        self._sftp.mkdir(path, mode)

    def remove(self, path: str) -> None:
        self._sftp.remove(path)

    def open(
        self, filename: str, mode: str = "r", bufsize: int = -1
    ) -> paramiko.SFTPFile:
        return self._sftp.open(filename, mode, bufsize)

    def put(
        self, localpath: str, remotepath: str, *, confirm: bool = True
    ) -> paramiko.SFTPAttributes:
        return self._sftp.put(localpath, remotepath, confirm=confirm)

    def putfo(
        self,
        fl: IO[bytes],
        remotepath: str,
        *,
        file_size: int = 0,
        confirm: bool = True,
    ) -> paramiko.SFTPAttributes:
        return self._sftp.putfo(fl, remotepath, file_size=file_size, confirm=confirm)

    def cwd(self, path: str) -> None:
        self._sftp.chdir(path)

    def walktree(
        self,
        remotepath: str,
        fcallback: Callable[[str], None],
        dcallback: Callable[[str], None],
        ucallback: Callable[[str], None],
        recurse: bool = True,
    ) -> None:
        for entry in self._sftp.listdir_attr(remotepath):
            entry_path = os.path.join(remotepath, entry.filename)
            mode = entry.st_mode or 0
            if stat_module.S_ISDIR(mode):
                dcallback(entry_path)
                if recurse:
                    self.walktree(
                        entry_path,
                        fcallback,
                        dcallback,
                        ucallback,
                        recurse=recurse,
                    )
            elif stat_module.S_ISREG(mode):
                fcallback(entry_path)
            else:
                ucallback(entry_path)
