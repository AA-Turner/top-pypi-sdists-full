"""Detect verifier runtime requirements unsupported by the restricted backend."""

import re


def requires_loopback(directory):
    # Gradle uses local UDP/TCP for its cache locks even with --offline and
    # --no-daemon. K8s socket filtering cannot provide loopback-only IP access.
    invocation = re.compile(r"(?:^|[\s/'\"])(?:gradle|gradlew)(?:[\s'\";]|$)", re.MULTILINE)
    loopback = re.compile(r"(?<![\w.])(?:127\.0\.0\.1|localhost)(?![\w.])")
    server = re.compile(r"\b(?:HTTPServer|ThreadingHTTPServer|TCPServer|ThreadingTCPServer)\b")
    for path in directory.rglob('*'):
        if path.is_file() and path.suffix in {'.sh', '.py'} and path.stat().st_size <= 1024 * 1024:
            source = path.read_text(errors='replace')
            if invocation.search(source) or (path.suffix == '.py' and
                                            loopback.search(source) and server.search(source)):
                return True
    return False


def requires_chroot(directory):
    command = re.compile(r'''["']/usr/sbin/chroot["']|(?:^|[;&|]\s*)chroot\s+''', re.MULTILINE)
    for path in directory.rglob('*'):
        if (path.is_file() and not path.is_symlink() and path.suffix in {'.sh', '.py'}
                and path.stat().st_size <= 1024 * 1024):
            if command.search(path.read_text(errors='replace')):
                return True
    return False


def landlock_source_abi(source):
    """Recognize direct and name-resolved Landlock syscalls without importing task code."""
    source = source.lower()
    if "landlock" not in source or "syscall" not in source:
        return 0
    # libseccomp can resolve either a complete name or a prefix plus a suffix.
    named = ("landlock_create_ruleset" in source or
             ("landlock_" in source and "create_ruleset" in source
              and "seccomp_syscall_resolve_name" in source))
    if not re.search(r"\b444\b", source) and not (named and re.search(r"\bsyscall\s*\(", source)):
        return 0
    # Some checkers query the ABI and add REFER/TRUNCATE only if available.
    if (re.search(r"landlock abi\s*(?:>=\s*)?3|1\s*<<\s*15|truncate\s*=\s*1\s*<<\s*14", source)
            and not re.search(r"if\s+abi\s*>=\s*3\s*:\s*handled\s*\|=", source)):
        return 3
    return 1


def landlock_abi(directory):
    """Detect native ruleset calls in the verifier, including imported helpers."""
    required = 0
    for path in directory.rglob("*.py"):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
            continue
        required = max(required, landlock_source_abi(path.read_text(errors="replace")))
        if required == 3:
            break
    return required
