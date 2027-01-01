"""Executed by the task image's interpreter, including older Python 3 versions."""

import os
import site
import sys
from pathlib import Path


def cpu_budget():
    root = Path("/sys/fs/cgroup")
    if (root / "cpu.max").is_file():
        amount, period = (root / "cpu.max").read_text().split()
        if amount == "max":
            return None
    else:
        for name in ("cpu", "cpu,cpuacct", "cpuacct,cpu", ""):
            cpu = root / name
            if (cpu / "cpu.cfs_quota_us").is_file():
                amount = (cpu / "cpu.cfs_quota_us").read_text()
                period = (cpu / "cpu.cfs_period_us").read_text()
                break
        else:
            return None
    if int(amount) > 0 and int(period) > 0:
        return (int(amount) + int(period) - 1) // int(period)


def install():
    count = cpu_budget()
    if count is None:
        return
    # Use system site so that isolated (-I) Python also sees the quota.
    # Never write into a mounted volume that may be shared by several tasks.
    mounts = {line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()}
    for name in site.getsitepackages():
        directory = Path(name).resolve()
        if name not in sys.path or not directory.is_dir() or not os.access(name, os.W_OK):
            continue
        if any(str(p) in mounts for p in (directory,) + tuple(directory.parents) if str(p) != "/"):
            continue
        hook = ("import os; os.cpu_count = (lambda native, affinity: lambda: "
                "min(native() or %d, len(affinity(0)), %d))(os.cpu_count, os.sched_getaffinity)"
                % (count, count))
        if hasattr(os, "process_cpu_count"):
            hook += ("; os.process_cpu_count = (lambda native, capped: lambda: "
                     "min(native() or %d, capped()))(os.process_cpu_count, os.cpu_count)" % count)
        target = directory / "cosmosforge_cpu_budget.pth"
        try:
            with target.open("x") as stream:
                stream.write(hook + "\n")
        except FileExistsError:
            if target.is_symlink() or target.read_text() != hook + "\n":
                raise
        return
    sys.stderr.write("No writable, container-local Python site directory\n")


if __name__ == "__main__":
    install()
