"""Harbor service operations for an isolated instrument and its final snapshot."""

import asyncio
import json
import tempfile
from pathlib import Path

from harbor.environments.base import ExecResult

from cosmosforge.core.k8s.isolation.identity import ROOT_USERS


class InstrumentServices:
    async def stop_service(self, service):
        if not self.instrument or not self.is_main_service(service):
            return await super().stop_service(service)
        if self._main_stopped:
            return
        await self._call(["exec", self.pod, "-c", "task", "--", "touch", "/run/cf/stop"])
        async with asyncio.timeout(60):
            while True:
                _, output, _ = await self._call(["get", "pod", self.pod, "-o", "json"])
                statuses = json.loads(output)["status"].get("containerStatuses", [])
                if any(c["name"] == "task" and "terminated" in c["state"] for c in statuses):
                    self._main_stopped = True
                    return
                await asyncio.sleep(1)

    async def service_exec(self, command, *, service=None, cwd=None, env=None, timeout_sec=None, user=None):
        side = self.instrument
        if not side or service != side.name:
            return await super().service_exec(command, service=service, cwd=cwd, env=env,
                                              timeout_sec=timeout_sec, user=user)
        user_ok = user in ROOT_USERS if side.export else user is None
        if not side.collect or command != side.collect or cwd or env or not user_ok or not self._main_stopped:
            raise ValueError("Instrument export requires the declared hook and a stopped main service")
        self._exported = False
        code, out, err = await self._call(["exec", self.pod, "-c", service, "--",
                                          "/usr/local/bin/cf-instrument", "/bin/sh", "-ec", command],
                                         check=False, timeout=timeout_sec)
        self._exported = code == 0
        return ExecResult(return_code=code, stdout=out.decode(errors="replace"), stderr=err.decode(errors="replace"))

    async def service_is_dir(self, path, *, service=None, user=None):
        if self.instrument and service == self.instrument.name and self.instrument.provides(path):
            return False
        return await super().service_is_dir(path, service=service, user=user)

    async def service_download_file(self, source_path, target_path, *, service=None):
        side = self.instrument
        if not side or service != side.name:
            return await super().service_download_file(source_path, target_path, service=service)
        if not self._main_stopped or not side.provides(source_path) or (side.collect and not self._exported):
            raise ValueError("Instrument did not produce a verified export")
        target = Path(target_path)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            tmp = Path(stream.name)
            try:
                await self._call(["exec", self.pod, "-c", service, "--",
                                  "/usr/local/bin/cf-instrument", "cat", "--", source_path],
                                 stdout=stream, timeout=180, replay_transfer=True)
                stream.flush()
                if not tmp.stat().st_size:
                    raise ValueError("Empty instrument export")
                tmp.replace(target)
            finally:
                tmp.unlink(missing_ok=True)
