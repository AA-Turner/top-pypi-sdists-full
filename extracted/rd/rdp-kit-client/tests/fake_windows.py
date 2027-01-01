"""What Windows refuses, on Linux: this text goes at the end of a wheel's updates.py. A program that runs
holds its file and the folder it is in: the file can be renamed but not removed, the folder neither."""

WINDOWS = '''
HOLDS, FREE_SECONDS = True, 3.0


def _held(path):
    for entry in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            words = entry.read_bytes().decode("utf-8").split("\\0")[:2]
        except (OSError, UnicodeDecodeError):
            continue
        if any(w == str(path) or w.startswith(f"{path}/") for w in words):
            return True
    return False


def _refusing(name, folders_only):
    real = getattr(os, name)

    def step(path, *more, **kw):
        if not kw.get("dir_fd") and (os.path.isdir(path) or not folders_only) and _held(path):  # rmtree's have one
            raise PermissionError(13, "The process cannot access the file", str(path))
        return real(path, *more, **kw)

    setattr(os, name, step)


_refusing("replace", True)
_refusing("rename", True)
_refusing("remove", False)
_refusing("unlink", False)
_run_uv = run_uv


def run_uv(*args, env=None):
    if args[:2] == ("tool", "install"):  # uv gives up over a launcher that runs, and takes its folder away
        launcher = Path(env["UV_TOOL_BIN_DIR"]) / NAME
        assert not os.path.lexists(launcher) and not Path(env["UV_TOOL_DIR"], NAME).exists()
    return _run_uv(*args, env=env)
'''
