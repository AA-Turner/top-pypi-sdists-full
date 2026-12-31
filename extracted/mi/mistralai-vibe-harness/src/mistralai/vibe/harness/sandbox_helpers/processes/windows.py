"""Windows pipe and process-tree ownership for the background-process server."""

import contextlib
import csv
import ctypes
import errno
import functools
import importlib
import logging
import os
import subprocess
import threading
import time
from _thread import LockType
from collections.abc import Callable, Mapping
from ctypes import wintypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Any, cast

from ..process_tree import merge_env_case_insensitive
from ..shell import windows_shell_args
from .backend import (
    ProcessBackend,
    ProcessHandle,
    build_windows_batch_command_line,
    is_windows_batch_script,
    resolve_direct_program,
)
from .protocol import (
    CLEAN_ENV_NETWORK_NAMES,
    PROCESS_STOP_GRACE_SECONDS,
    STDERR_TAIL_BYTES,
    WINDOWS_CLEAN_ENV_NAMES,
    ProcessCommandEnvironment,
    ProcessEnvBase,
    ProcessProtocolError,
    ProcessStdio,
    direct_argv,
)

CONTROL_BYTES = {
    "ctrl_c": b"\x03",
    "ctrl_d": b"\x04",
    "ctrl_z": b"\x1a",
    "esc": b"\x1b",
    "tab": b"\x09",
    "enter": b"\r\n",
    "backspace": b"\x08",
    "up": b"\x1b[A",
    "down": b"\x1b[B",
    "left": b"\x1b[D",
    "right": b"\x1b[C",
}
_WRITE_RETRY_SECONDS = 1.0
_CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
_CREATE_SUSPENDED = 0x00000004
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_WINDOWS_C_RUNTIME = importlib.import_module("msvcrt")
_LOCK_FILE = cast(Callable[[int, int, int], None], _WINDOWS_C_RUNTIME.locking)
_GET_OS_HANDLE = cast(Callable[[int], int], _WINDOWS_C_RUNTIME.get_osfhandle)
_LOCK_NONBLOCKING = cast(int, _WINDOWS_C_RUNTIME.LK_NBLCK)
_LOCK_CONTENTION_ERRNOS = frozenset({errno.EACCES, errno.EAGAIN, errno.EDEADLK})

_WINDOWS_CTYPES = cast(Any, ctypes)
_WINDOWS_DLL = cast(Callable[..., Any], _WINDOWS_CTYPES.WinDLL)
_GET_LAST_ERROR = cast(Callable[[], int], _WINDOWS_CTYPES.get_last_error)
_WIN_ERROR = cast(Callable[[int], OSError], _WINDOWS_CTYPES.WinError)
logger = logging.getLogger(__name__)

_KERNEL32 = _WINDOWS_DLL("kernel32", use_last_error=True)
_CREATE_JOB_OBJECT = _KERNEL32.CreateJobObjectW
_CREATE_JOB_OBJECT.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
_CREATE_JOB_OBJECT.restype = wintypes.HANDLE
_SET_JOB_INFORMATION = _KERNEL32.SetInformationJobObject
_SET_JOB_INFORMATION.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
_SET_JOB_INFORMATION.restype = wintypes.BOOL
_ASSIGN_PROCESS_TO_JOB = _KERNEL32.AssignProcessToJobObject
_ASSIGN_PROCESS_TO_JOB.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
_ASSIGN_PROCESS_TO_JOB.restype = wintypes.BOOL
_QUERY_JOB_INFORMATION = _KERNEL32.QueryInformationJobObject
_QUERY_JOB_INFORMATION.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_QUERY_JOB_INFORMATION.restype = wintypes.BOOL
_TERMINATE_JOB = _KERNEL32.TerminateJobObject
_TERMINATE_JOB.argtypes = [wintypes.HANDLE, wintypes.UINT]
_TERMINATE_JOB.restype = wintypes.BOOL
_OPEN_PROCESS = _KERNEL32.OpenProcess
_OPEN_PROCESS.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_OPEN_PROCESS.restype = wintypes.HANDLE
_CREATE_THREAD_SNAPSHOT = _KERNEL32.CreateToolhelp32Snapshot
_CREATE_THREAD_SNAPSHOT.argtypes = [wintypes.DWORD, wintypes.DWORD]
_CREATE_THREAD_SNAPSHOT.restype = wintypes.HANDLE
_THREAD_FIRST = _KERNEL32.Thread32First
_THREAD_FIRST.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
_THREAD_FIRST.restype = wintypes.BOOL
_THREAD_NEXT = _KERNEL32.Thread32Next
_THREAD_NEXT.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
_THREAD_NEXT.restype = wintypes.BOOL
_OPEN_THREAD = _KERNEL32.OpenThread
_OPEN_THREAD.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_OPEN_THREAD.restype = wintypes.HANDLE
_RESUME_THREAD = _KERNEL32.ResumeThread
_RESUME_THREAD.argtypes = [wintypes.HANDLE]
_RESUME_THREAD.restype = wintypes.DWORD
_CLOSE_HANDLE = _KERNEL32.CloseHandle
_CLOSE_HANDLE.argtypes = [wintypes.HANDLE]
_CLOSE_HANDLE.restype = wintypes.BOOL
_GET_SYSTEM_DIRECTORY = _KERNEL32.GetSystemDirectoryW
_GET_SYSTEM_DIRECTORY.argtypes = [wintypes.LPWSTR, wintypes.UINT]
_GET_SYSTEM_DIRECTORY.restype = wintypes.UINT
_CREATE_FILE = _KERNEL32.CreateFileW
_CREATE_FILE.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.HANDLE,
]
_CREATE_FILE.restype = wintypes.HANDLE
_GET_FILE_INFORMATION_BY_HANDLE_EX = _KERNEL32.GetFileInformationByHandleEx
_GET_FILE_INFORMATION_BY_HANDLE_EX.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    ctypes.c_void_p,
    wintypes.DWORD,
]
_GET_FILE_INFORMATION_BY_HANDLE_EX.restype = wintypes.BOOL
_LOCAL_FREE = _KERNEL32.LocalFree
_LOCAL_FREE.argtypes = [ctypes.c_void_p]
_LOCAL_FREE.restype = ctypes.c_void_p
_PEEK_NAMED_PIPE = _KERNEL32.PeekNamedPipe
_PEEK_NAMED_PIPE.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
]
_PEEK_NAMED_PIPE.restype = wintypes.BOOL
_INITIALIZE_ATTRIBUTE_LIST = _KERNEL32.InitializeProcThreadAttributeList
_INITIALIZE_ATTRIBUTE_LIST.argtypes = [
    ctypes.c_void_p,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_size_t),
]
_INITIALIZE_ATTRIBUTE_LIST.restype = wintypes.BOOL
_UPDATE_ATTRIBUTE = _KERNEL32.UpdateProcThreadAttribute
_UPDATE_ATTRIBUTE.argtypes = [
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.c_size_t,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_void_p,
    ctypes.c_void_p,
]
_UPDATE_ATTRIBUTE.restype = wintypes.BOOL
_DELETE_ATTRIBUTE_LIST = _KERNEL32.DeleteProcThreadAttributeList
_DELETE_ATTRIBUTE_LIST.argtypes = [ctypes.c_void_p]
_DELETE_ATTRIBUTE_LIST.restype = None
_CREATE_PROCESS = _KERNEL32.CreateProcessW
_CREATE_PROCESS.argtypes = [
    wintypes.LPCWSTR,
    wintypes.LPWSTR,
    ctypes.c_void_p,
    ctypes.c_void_p,
    wintypes.BOOL,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.LPCWSTR,
    ctypes.c_void_p,
    ctypes.c_void_p,
]
_CREATE_PROCESS.restype = wintypes.BOOL
_DUPLICATE_HANDLE = _KERNEL32.DuplicateHandle
_DUPLICATE_HANDLE.argtypes = [
    wintypes.HANDLE,
    wintypes.HANDLE,
    wintypes.HANDLE,
    ctypes.POINTER(wintypes.HANDLE),
    wintypes.DWORD,
    wintypes.BOOL,
    wintypes.DWORD,
]
_DUPLICATE_HANDLE.restype = wintypes.BOOL
_GET_CURRENT_PROCESS = _KERNEL32.GetCurrentProcess
_GET_CURRENT_PROCESS.argtypes = []
_GET_CURRENT_PROCESS.restype = wintypes.HANDLE
_WAIT_FOR_SINGLE_OBJECT = _KERNEL32.WaitForSingleObject
_WAIT_FOR_SINGLE_OBJECT.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_WAIT_FOR_SINGLE_OBJECT.restype = wintypes.DWORD
_GET_EXIT_CODE_PROCESS = _KERNEL32.GetExitCodeProcess
_GET_EXIT_CODE_PROCESS.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
_GET_EXIT_CODE_PROCESS.restype = wintypes.BOOL
_TERMINATE_PROCESS = _KERNEL32.TerminateProcess
_TERMINATE_PROCESS.argtypes = [wintypes.HANDLE, wintypes.UINT]
_TERMINATE_PROCESS.restype = wintypes.BOOL

_ADVAPI32 = _WINDOWS_DLL("advapi32", use_last_error=True)
_CONVERT_STRING_SECURITY_DESCRIPTOR = _ADVAPI32.ConvertStringSecurityDescriptorToSecurityDescriptorW
_CONVERT_STRING_SECURITY_DESCRIPTOR.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.DWORD),
]
_CONVERT_STRING_SECURITY_DESCRIPTOR.restype = wintypes.BOOL
_CONVERT_STRING_SID = _ADVAPI32.ConvertStringSidToSidW
_CONVERT_STRING_SID.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
_CONVERT_STRING_SID.restype = wintypes.BOOL
_SET_KERNEL_OBJECT_SECURITY = _ADVAPI32.SetKernelObjectSecurity
_SET_KERNEL_OBJECT_SECURITY.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p]
_SET_KERNEL_OBJECT_SECURITY.restype = wintypes.BOOL
_GET_KERNEL_OBJECT_SECURITY = _ADVAPI32.GetKernelObjectSecurity
_GET_KERNEL_OBJECT_SECURITY.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
_GET_KERNEL_OBJECT_SECURITY.restype = wintypes.BOOL
_GET_SECURITY_DESCRIPTOR_OWNER = _ADVAPI32.GetSecurityDescriptorOwner
_GET_SECURITY_DESCRIPTOR_OWNER.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.BOOL),
]
_GET_SECURITY_DESCRIPTOR_OWNER.restype = wintypes.BOOL
_GET_SECURITY_DESCRIPTOR_DACL = _ADVAPI32.GetSecurityDescriptorDacl
_GET_SECURITY_DESCRIPTOR_DACL.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.BOOL),
    ctypes.POINTER(ctypes.c_void_p),
    ctypes.POINTER(wintypes.BOOL),
]
_GET_SECURITY_DESCRIPTOR_DACL.restype = wintypes.BOOL
_GET_SECURITY_DESCRIPTOR_CONTROL = _ADVAPI32.GetSecurityDescriptorControl
_GET_SECURITY_DESCRIPTOR_CONTROL.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(wintypes.WORD),
    ctypes.POINTER(wintypes.DWORD),
]
_GET_SECURITY_DESCRIPTOR_CONTROL.restype = wintypes.BOOL
_GET_ACL_INFORMATION = _ADVAPI32.GetAclInformation
_GET_ACL_INFORMATION.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.c_int,
]
_GET_ACL_INFORMATION.restype = wintypes.BOOL
_GET_ACE = _ADVAPI32.GetAce
_GET_ACE.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
_GET_ACE.restype = wintypes.BOOL
_EQUAL_SID = _ADVAPI32.EqualSid
_EQUAL_SID.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_EQUAL_SID.restype = wintypes.BOOL

_JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION = 1
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
_FILE_ATTRIBUTE_REPARSE_POINT = 0x00000400
_FILE_ATTRIBUTE_TAG_INFO = 9
_FILE_READ_ATTRIBUTES = 0x00000080
_FILE_SHARE_ALL = 0x00000001 | 0x00000002 | 0x00000004
_OPEN_EXISTING = 3
_FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
_FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
_READ_CONTROL = 0x00020000
_WRITE_DAC = 0x00040000
_WRITE_OWNER = 0x00080000
_OWNER_SECURITY_INFORMATION = 0x00000001
_DACL_SECURITY_INFORMATION = 0x00000004
_PROTECTED_DACL_SECURITY_INFORMATION = 0x80000000
_SE_DACL_PROTECTED = 0x1000
_SDDL_REVISION_1 = 1
_ACL_SIZE_INFORMATION = 2
_ACCESS_ALLOWED_ACE_TYPE = 0
_OBJECT_INHERIT_ACE = 0x01
_CONTAINER_INHERIT_ACE = 0x02
_FILE_ALL_ACCESS = 0x001F01FF
_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100
_PROCESS_DUP_HANDLE = 0x0040
_PROCESS_CREATE_PROCESS = 0x0080
_SYNCHRONIZE = 0x00100000
_PROC_THREAD_ATTRIBUTE_PARENT_PROCESS = 0x00020000
_PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002
_EXTENDED_STARTUPINFO_PRESENT = 0x00080000
_CREATE_UNICODE_ENVIRONMENT = 0x00000400
_DETACHED_PROCESS = 0x00000008
_STARTF_USESTDHANDLES = 0x00000100
_DUPLICATE_CLOSE_SOURCE = 0x00000001
_DUPLICATE_SAME_ACCESS = 0x00000002
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT = 0x00000102
_INFINITE = 0xFFFFFFFF
_THREAD_SUSPEND_RESUME = 0x0002
_TH32CS_SNAPTHREAD = 0x00000004
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_ERROR_INVALID_PARAMETER = 87
_ERROR_BROKEN_PIPE = 109
_ERROR_NO_DATA = 232
_ERROR_PIPE_NOT_CONNECTED = 233
_CLOSED_PIPE_ERRORS = frozenset({_ERROR_BROKEN_PIPE, _ERROR_NO_DATA, _ERROR_PIPE_NOT_CONNECTED})


class _FileAttributeTagInformation(ctypes.Structure):
    _fields_ = [("FileAttributes", wintypes.DWORD), ("ReparseTag", wintypes.DWORD)]


class _AclSizeInformation(ctypes.Structure):
    _fields_ = [
        ("AceCount", wintypes.DWORD),
        ("AclBytesInUse", wintypes.DWORD),
        ("AclBytesFree", wintypes.DWORD),
    ]


class _AceHeader(ctypes.Structure):
    _fields_ = [
        ("AceType", ctypes.c_ubyte),
        ("AceFlags", ctypes.c_ubyte),
        ("AceSize", wintypes.WORD),
    ]


class _AccessAllowedAce(ctypes.Structure):
    _fields_ = [
        ("Header", _AceHeader),
        ("Mask", wintypes.DWORD),
        ("SidStart", wintypes.DWORD),
    ]


class _JobObjectBasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class _JobObjectExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobObjectBasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _JobObjectBasicAccountingInformation(ctypes.Structure):
    _fields_ = [
        ("TotalUserTime", ctypes.c_longlong),
        ("TotalKernelTime", ctypes.c_longlong),
        ("ThisPeriodTotalUserTime", ctypes.c_longlong),
        ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
        ("TotalPageFaultCount", wintypes.DWORD),
        ("TotalProcesses", wintypes.DWORD),
        ("ActiveProcesses", wintypes.DWORD),
        ("TotalTerminatedProcesses", wintypes.DWORD),
    ]


class _ThreadEntry(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ThreadID", wintypes.DWORD),
        ("th32OwnerProcessID", wintypes.DWORD),
        ("tpBasePri", wintypes.LONG),
        ("tpDeltaPri", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
    ]


class _StartupInfo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.c_void_p),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class _StartupInfoEx(ctypes.Structure):
    _fields_ = [("StartupInfo", _StartupInfo), ("lpAttributeList", ctypes.c_void_p)]


class _ProcessInformation(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


class _JobObject:
    def __init__(self, handle: int) -> None:
        self._handle: int | None = handle

    @classmethod
    def create(cls, *, kill_on_close: bool = True) -> "_JobObject":
        handle = _CREATE_JOB_OBJECT(None, None)
        if not handle:
            raise _last_winerror()
        job = cls(cast(int, handle))
        if not kill_on_close:
            return job
        limits = _JobObjectExtendedLimitInformation()
        limits.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _SET_JOB_INFORMATION(
            job.handle,
            _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(limits),
            ctypes.sizeof(limits),
        ):
            error = _last_winerror()
            job.close()
            raise error
        return job

    @property
    def handle(self) -> int:
        if self._handle is None:
            raise OSError("Windows Job Object is closed")
        return self._handle

    def assign(self, process_id: int) -> None:
        process = _OPEN_PROCESS(_PROCESS_TERMINATE | _PROCESS_SET_QUOTA, False, process_id)
        if not process:
            raise _last_winerror()
        try:
            if not _ASSIGN_PROCESS_TO_JOB(self.handle, process):
                raise _last_winerror()
        finally:
            _CLOSE_HANDLE(process)

    def active_processes(self) -> int:
        accounting = _JobObjectBasicAccountingInformation()
        if not _QUERY_JOB_INFORMATION(
            self.handle,
            _JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION,
            ctypes.byref(accounting),
            ctypes.sizeof(accounting),
            None,
        ):
            raise _last_winerror()
        return accounting.ActiveProcesses

    def wait(self, timeout: float | None) -> bool:
        deadline = None if timeout is None else time.monotonic() + timeout
        while self.active_processes():
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        return True

    def terminate(self) -> None:
        if not _TERMINATE_JOB(self.handle, 1):
            raise _last_winerror()

    def close(self) -> None:
        handle = self._handle
        if handle is None:
            return
        self._handle = None
        if not _CLOSE_HANDLE(handle):
            raise _last_winerror()


CREATE_SUSPENDED = _CREATE_SUSPENDED
"""Start a process suspended, so that it is in its job before it can start another."""


class ProcessTreeJob:
    """A Job Object that holds a command's process and every process that it starts.

    Terminating it ends the whole tree. `taskkill /T` cannot, because it follows parent
    process IDs, and a Git Bash process that starts a program leaves that program with a
    parent that has ended. Closing it leaves the processes running: a command's background
    processes outlive it, as on other systems.

    The job refuses breakaway: Git Bash starts its programs outside any job that allows it.
    So a process server that a command starts is created as a child of the host's worker,
    outside the job (`start_under_parent`), when the host names its worker
    (`process_tree.PROCESS_SERVER_PARENT_ENV`) and Windows accepts the start: a stop of the
    command then leaves the server and the Session's background processes running, as the
    server's own session does on POSIX. Otherwise the server stays in the job.
    """

    def __init__(self, job: _JobObject) -> None:
        self._job = job

    @classmethod
    def contain_suspended(
        cls, process_id: int, on_refused: Callable[[OSError], None] | None = None
    ) -> "ProcessTreeJob | None":
        """Put the suspended process `process_id` in a new job, then resume it.

        None when Windows refuses the job: `on_refused` gets the error, and the process
        runs without a job. An error to resume the process propagates, so that the caller
        kills it.
        """
        job: _JobObject | None = None
        try:
            job = _JobObject.create(kill_on_close=False)
            job.assign(process_id)
        except OSError as error:
            if job is not None:
                with contextlib.suppress(OSError):
                    job.close()
            job = None
            if on_refused is not None:
                on_refused(error)
        try:
            _resume_primary_thread(process_id)
        except BaseException:
            if job is not None:
                with contextlib.suppress(OSError):
                    job.close()
            raise
        return None if job is None else cls(job)

    def terminate(self) -> None:
        self._job.terminate()

    def close(self) -> None:
        self._job.close()


class ProcessUnderParent:
    """A process that `start_under_parent` started: what the process client reads of a `Popen`."""

    def __init__(self, handle: int, pid: int, args: list[str]) -> None:
        self._handle: int | None = handle
        self.pid = pid
        self.args = args
        self.returncode: int | None = None

    def poll(self) -> int | None:
        return self._wait_milliseconds(0)

    def wait(self, timeout: float | None = None) -> int:
        returncode = self._wait_milliseconds(
            _INFINITE if timeout is None else max(0, int(timeout * 1000))
        )
        if returncode is None:
            raise subprocess.TimeoutExpired(self.args, timeout or 0)
        return returncode

    def terminate(self) -> None:
        handle = self._handle
        if handle is None or self.poll() is not None:
            return
        if not _TERMINATE_PROCESS(handle, 1):
            error = _last_winerror()
            if self.poll() is None:
                raise error

    def kill(self) -> None:
        self.terminate()

    def _wait_milliseconds(self, milliseconds: int) -> int | None:
        handle = self._handle
        if handle is None:
            return self.returncode
        waited = _WAIT_FOR_SINGLE_OBJECT(handle, milliseconds)
        if waited == _WAIT_TIMEOUT:
            return None
        if waited != _WAIT_OBJECT_0:
            raise _last_winerror()
        exit_code = wintypes.DWORD()
        if not _GET_EXIT_CODE_PROCESS(handle, ctypes.byref(exit_code)):
            raise _last_winerror()
        self.returncode = exit_code.value
        self._close()
        return self.returncode

    def _close(self) -> None:
        handle = self._handle
        self._handle = None
        if handle is not None:
            _CLOSE_HANDLE(handle)

    def __del__(self) -> None:
        self._close()


def start_under_parent(
    parent_process_id: int, args: list[str], *, env: dict[str, str], output_descriptor: int
) -> ProcessUnderParent:
    """Start `args` detached, as a child of the process `parent_process_id`, with stdout and
    stderr on `output_descriptor`.

    The child joins the parent's job, not the caller's: a stop that terminates the job of the
    command that called this leaves the child running.
    """
    parent = _OPEN_PROCESS(_PROCESS_CREATE_PROCESS | _PROCESS_DUP_HANDLE, False, parent_process_id)
    if not parent:
        raise _last_winerror()
    try:
        # The child inherits handles from its parent: the output handle is copied there for the
        # child, then closed there.
        output = wintypes.HANDLE()
        if not _DUPLICATE_HANDLE(
            _GET_CURRENT_PROCESS(),
            _GET_OS_HANDLE(output_descriptor),
            parent,
            ctypes.byref(output),
            0,
            True,
            _DUPLICATE_SAME_ACCESS,
        ):
            raise _last_winerror()
        try:
            return _create_process_under(parent, output, args, env)
        finally:
            _DUPLICATE_HANDLE(parent, output, None, None, 0, False, _DUPLICATE_CLOSE_SOURCE)
    finally:
        _CLOSE_HANDLE(parent)


def _create_process_under(
    parent: int, output: wintypes.HANDLE, args: list[str], env: dict[str, str]
) -> ProcessUnderParent:
    size = ctypes.c_size_t()
    _INITIALIZE_ATTRIBUTE_LIST(None, 2, 0, ctypes.byref(size))
    attributes = ctypes.create_string_buffer(size.value)
    if not _INITIALIZE_ATTRIBUTE_LIST(attributes, 2, 0, ctypes.byref(size)):
        raise _last_winerror()
    try:
        # The attribute list points at these values until it is deleted.
        parent_value = wintypes.HANDLE(parent)
        inherited = (wintypes.HANDLE * 1)(output.value)
        for attribute, value, value_size in (
            (
                _PROC_THREAD_ATTRIBUTE_PARENT_PROCESS,
                ctypes.byref(parent_value),
                ctypes.sizeof(parent_value),
            ),
            (_PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherited, ctypes.sizeof(inherited)),
        ):
            if not _UPDATE_ATTRIBUTE(attributes, 0, attribute, value, value_size, None, None):
                raise _last_winerror()
        startup = _StartupInfoEx()
        startup.StartupInfo.cb = ctypes.sizeof(startup)
        startup.StartupInfo.dwFlags = _STARTF_USESTDHANDLES
        startup.StartupInfo.hStdOutput = output.value
        startup.StartupInfo.hStdError = output.value
        startup.lpAttributeList = ctypes.addressof(attributes)
        block = "".join(
            f"{name}={value}\0"
            for name, value in sorted(env.items(), key=lambda item: item[0].upper())
        )
        # UTF-16, ended by a second NUL: a character outside the BMP takes two code units.
        environment = ctypes.create_string_buffer(
            block.encode("utf-16-le", "surrogatepass") + b"\0\0"
        )
        information = _ProcessInformation()
        if not _CREATE_PROCESS(
            None,
            ctypes.create_unicode_buffer(subprocess.list2cmdline(args)),
            None,
            None,
            True,
            _CREATE_NEW_PROCESS_GROUP
            | _DETACHED_PROCESS
            | _EXTENDED_STARTUPINFO_PRESENT
            | _CREATE_UNICODE_ENVIRONMENT,
            environment,
            os.getcwd(),
            ctypes.byref(startup),
            ctypes.byref(information),
        ):
            raise _last_winerror()
    finally:
        _DELETE_ATTRIBUTE_LIST(attributes)
    _CLOSE_HANDLE(information.hThread)
    return ProcessUnderParent(cast(int, information.hProcess), information.dwProcessId, args)


@dataclass(slots=True)
class WindowsProcessHandle(ProcessHandle):
    process: subprocess.Popen[bytes]
    stdin: IO[bytes]
    stdout: IO[bytes]
    job: _JobObject
    stdio: ProcessStdio = "terminal"
    # A pipes process only: its stderr pipe, `None` once closed.
    stderr: IO[bytes] | None = None
    stderr_tail: bytearray | None = None
    stopping: bool = False
    terminal_closed: bool = False
    _terminal_lock: LockType = field(default_factory=threading.Lock, repr=False)

    def poll(self) -> int | None:
        return self.process.poll()

    def wait(self) -> int:
        return self.process.wait()

    def write(self, value: bytes) -> int:
        with self._terminal_lock:
            if self.terminal_closed:
                raise OSError(errno.EBADF, "terminal input is closed")
            try:
                descriptor = self.stdin.fileno()
            except ValueError as error:
                raise OSError(errno.EBADF, "terminal input is closed") from error
            total = 0
            deadline = time.monotonic() + _WRITE_RETRY_SECONDS
            while total < len(value):
                blocked: BlockingIOError | None = None
                try:
                    written = os.write(descriptor, value[total:])
                except BlockingIOError as error:
                    blocked = error
                    written = 0
                if written:
                    total += written
                    continue
                if total == 0:
                    return 0
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    time.sleep(min(0.01, remaining))
                    continue
                raise blocked or BlockingIOError(errno.EAGAIN, "terminal write would block")
            return total

    def read(self, max_bytes: int = 65_536) -> bytes | None:
        self.read_stderr()
        output = _read_available(self.stdout, max_bytes)
        if output is None:
            time.sleep(0.1)
            return None
        return output

    def read_stderr(self) -> None:
        if self.stderr is None:
            return
        assert self.stderr_tail is not None
        chunk = _read_available(self.stderr, 65_536)
        if chunk is None:
            return
        if not chunk:
            with contextlib.suppress(OSError):
                self.stderr.close()
            self.stderr = None
            return
        self.stderr_tail += chunk
        del self.stderr_tail[:-STDERR_TAIL_BYTES]

    def group_is_alive(self) -> bool:
        return self.job.active_processes() > 0

    def wait_for_group_exit(self, timeout: float | None = None) -> bool:
        return self.job.wait(timeout)

    def stop(self, grace_seconds: float = PROCESS_STOP_GRACE_SECONDS) -> None:
        with self._terminal_lock:
            if self.terminal_closed:
                return
            self.stopping = True
            self.job.terminate()
            if not self.wait_for_group_exit(grace_seconds):
                raise subprocess.TimeoutExpired(self.process.args, grace_seconds)
            self.process.wait()

    def close_terminal(self) -> None:
        with self._terminal_lock:
            if self.terminal_closed:
                return
            self.terminal_closed = True
            with contextlib.suppress(OSError):
                self.stdin.close()
            with contextlib.suppress(OSError):
                self.stdout.close()
            if self.stderr is not None:
                with contextlib.suppress(OSError):
                    self.stderr.close()
                self.stderr = None
            self.job.close()


def _read_available(pipe: IO[bytes], max_bytes: int) -> bytes | None:
    """Read what `pipe` has without waiting: `None` if nothing, `b""` at its end."""
    available = wintypes.DWORD()
    if not _PEEK_NAMED_PIPE(
        _GET_OS_HANDLE(pipe.fileno()),
        None,
        0,
        None,
        ctypes.byref(available),
        None,
    ):
        error = _GET_LAST_ERROR()
        if error in _CLOSED_PIPE_ERRORS:
            return b""
        raise _WIN_ERROR(error)
    if available.value:
        return pipe.read(min(max_bytes, available.value))
    return None


class WindowsProcessBackend(ProcessBackend):
    command_environments: frozenset[ProcessCommandEnvironment] = frozenset(
        {"git_bash", "powershell", "direct"}
    )
    # A `clean` child gets `WINDOWS_CLEAN_ENV_NAMES` rather than the POSIX base: a Windows
    # child needs more than PATH and HOME (SystemRoot, COMSPEC...).
    env_bases: frozenset[ProcessEnvBase] = frozenset({"inherit", "clean"})

    def configure_process_server(self) -> None:
        pass

    def reap_orphans(self) -> None:
        pass

    def lock_file(self, descriptor: int, *, blocking: bool) -> None:
        os.lseek(descriptor, 0, os.SEEK_SET)
        while True:
            try:
                _LOCK_FILE(descriptor, _LOCK_NONBLOCKING, 1)
                return
            except OSError as error:
                if error.errno not in _LOCK_CONTENTION_ERRNOS and getattr(
                    error, "winerror", None
                ) not in {32, 33}:
                    raise
                if not blocking:
                    raise BlockingIOError(error.errno, str(error)) from error
                time.sleep(0.05)

    def watch_parent(self, parent_pid: int) -> Callable[[], bool]:
        # Windows does not reparent a process whose parent ends: wait on the parent's handle,
        # kept open for the life of this process. A parent ID reused in the moment before this
        # call leaves the server running, as before.
        handle = _OPEN_PROCESS(_SYNCHRONIZE, False, parent_pid)
        if handle:
            return lambda: _WAIT_FOR_SINGLE_OBJECT(handle, 0) == _WAIT_OBJECT_0
        error = _GET_LAST_ERROR()
        if error == _ERROR_INVALID_PARAMETER:
            # No process has this ID: the parent already ended.
            return lambda: True
        # Any other refusal says nothing of the parent: the server runs on without the watch.
        logger.warning(
            "process server cannot watch its parent: parent_pid=%s error=%s",
            parent_pid,
            _WIN_ERROR(error),
        )
        return lambda: False

    def start_process(
        self,
        command: str,
        *,
        command_environment: ProcessCommandEnvironment,
        cwd: str,
        env: dict[str, str],
        base_env: Mapping[str, str] | None = None,
        env_base: ProcessEnvBase = "inherit",
        stdio: ProcessStdio = "terminal",
    ) -> WindowsProcessHandle:
        if env_base == "clean":
            child_env = merge_env_case_insensitive(clean_environment(), env)
        else:
            child_env = merge_env_case_insensitive(
                os.environ if base_env is None else base_env, env
            )
        argv = _command_argv(
            command_environment, command, cwd=cwd, env=base_env, child_env=child_env
        )
        job = _JobObject.create()
        process: subprocess.Popen[bytes] | None = None
        try:
            process = subprocess.Popen(
                argv,
                cwd=cwd or None,
                env=child_env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT if stdio == "terminal" else subprocess.PIPE,
                close_fds=True,
                bufsize=0,
                creationflags=_CREATE_NEW_PROCESS_GROUP | _CREATE_SUSPENDED | _CREATE_NO_WINDOW,
            )
            if process.stdin is None or process.stdout is None:
                raise OSError("Windows process pipes were not created")
            job.assign(process.pid)
            os.set_blocking(process.stdin.fileno(), False)
            _resume_primary_thread(process.pid)
        except BaseException:
            if process is not None:
                with contextlib.suppress(OSError):
                    process.kill()
                with contextlib.suppress(OSError, subprocess.SubprocessError):
                    process.wait(timeout=1)
                if process.stdin is not None:
                    process.stdin.close()
                if process.stdout is not None:
                    process.stdout.close()
                if process.stderr is not None:
                    with contextlib.suppress(OSError):
                        process.stderr.close()
            with contextlib.suppress(OSError):
                job.close()
            raise
        return WindowsProcessHandle(
            process,
            process.stdin,
            process.stdout,
            job,
            stdio,
            stderr=process.stderr,
            stderr_tail=None if process.stderr is None else bytearray(),
        )

    def encode_controls(self, controls: list[str]) -> bytes:
        try:
            return b"".join(CONTROL_BYTES[control] for control in controls)
        except KeyError as error:
            raise ValueError(f"unsupported control key: {error.args[0]}") from error


def protect_state_directory(path: Path) -> None:
    sid = _current_user_sid()
    handle = _CREATE_FILE(
        str(path),
        _FILE_READ_ATTRIBUTES | _READ_CONTROL | _WRITE_DAC | _WRITE_OWNER,
        _FILE_SHARE_ALL,
        None,
        _OPEN_EXISTING,
        _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT,
        None,
    )
    if handle == _INVALID_HANDLE_VALUE:
        raise _last_winerror()
    try:
        attributes = _FileAttributeTagInformation()
        if not _GET_FILE_INFORMATION_BY_HANDLE_EX(
            handle,
            _FILE_ATTRIBUTE_TAG_INFO,
            ctypes.byref(attributes),
            ctypes.sizeof(attributes),
        ):
            raise _last_winerror()
        if attributes.FileAttributes & _FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError(errno.ELOOP, "process state directory must not be a reparse point", path)
        _replace_directory_security(handle, sid)
        _verify_directory_security(handle, sid)
    finally:
        if not _CLOSE_HANDLE(handle):
            raise _last_winerror()


def _replace_directory_security(handle: int, sid: str) -> None:
    descriptor = ctypes.c_void_p()
    if not _CONVERT_STRING_SECURITY_DESCRIPTOR(
        f"O:{sid}D:P(A;OICI;FA;;;{sid})",
        _SDDL_REVISION_1,
        ctypes.byref(descriptor),
        None,
    ):
        raise _last_winerror()
    try:
        if not _SET_KERNEL_OBJECT_SECURITY(
            handle,
            _OWNER_SECURITY_INFORMATION
            | _DACL_SECURITY_INFORMATION
            | _PROTECTED_DACL_SECURITY_INFORMATION,
            descriptor,
        ):
            raise _last_winerror()
    finally:
        _LOCAL_FREE(descriptor)


def _verify_directory_security(handle: int, sid: str) -> None:
    descriptor = _read_directory_security(handle)
    expected_sid = ctypes.c_void_p()
    if not _CONVERT_STRING_SID(sid, ctypes.byref(expected_sid)):
        raise _last_winerror()
    try:
        owner = ctypes.c_void_p()
        owner_defaulted = wintypes.BOOL()
        if not _GET_SECURITY_DESCRIPTOR_OWNER(
            descriptor,
            ctypes.byref(owner),
            ctypes.byref(owner_defaulted),
        ):
            raise _last_winerror()
        control = wintypes.WORD()
        revision = wintypes.DWORD()
        if not _GET_SECURITY_DESCRIPTOR_CONTROL(
            descriptor,
            ctypes.byref(control),
            ctypes.byref(revision),
        ):
            raise _last_winerror()
        dacl_present = wintypes.BOOL()
        dacl = ctypes.c_void_p()
        dacl_defaulted = wintypes.BOOL()
        if not _GET_SECURITY_DESCRIPTOR_DACL(
            descriptor,
            ctypes.byref(dacl_present),
            ctypes.byref(dacl),
            ctypes.byref(dacl_defaulted),
        ):
            raise _last_winerror()
        if not dacl_present or not dacl:
            raise PermissionError("process state directory has no private DACL")
        acl_info = _AclSizeInformation()
        if not _GET_ACL_INFORMATION(
            dacl,
            ctypes.byref(acl_info),
            ctypes.sizeof(acl_info),
            _ACL_SIZE_INFORMATION,
        ):
            raise _last_winerror()
        ace_pointer = ctypes.c_void_p()
        if acl_info.AceCount != 1 or not _GET_ACE(dacl, 0, ctypes.byref(ace_pointer)):
            raise PermissionError("process state directory DACL is not private")
        if ace_pointer.value is None:
            raise PermissionError("process state directory DACL has an invalid ACE")
        ace = ctypes.cast(ace_pointer, ctypes.POINTER(_AccessAllowedAce)).contents
        ace_sid = ctypes.c_void_p(ace_pointer.value + _AccessAllowedAce.SidStart.offset)
        if (
            not owner
            or owner_defaulted
            or not _EQUAL_SID(owner, expected_sid)
            or not dacl_present
            or dacl_defaulted
            or not (control.value & _SE_DACL_PROTECTED)
            or ace.Header.AceType != _ACCESS_ALLOWED_ACE_TYPE
            or ace.Header.AceFlags != _OBJECT_INHERIT_ACE | _CONTAINER_INHERIT_ACE
            or ace.Mask != _FILE_ALL_ACCESS
            or not _EQUAL_SID(ace_sid, expected_sid)
        ):
            raise PermissionError("process state directory owner or DACL is not private")
    finally:
        _LOCAL_FREE(expected_sid)


def _read_directory_security(handle: int) -> ctypes.Array[ctypes.c_char]:
    information = _OWNER_SECURITY_INFORMATION | _DACL_SECURITY_INFORMATION
    required = wintypes.DWORD()
    _GET_KERNEL_OBJECT_SECURITY(handle, information, None, 0, ctypes.byref(required))
    if required.value == 0:
        raise _last_winerror()
    descriptor = ctypes.create_string_buffer(required.value)
    if not _GET_KERNEL_OBJECT_SECURITY(
        handle,
        information,
        descriptor,
        len(descriptor),
        ctypes.byref(required),
    ):
        raise _last_winerror()
    return descriptor


def clean_environment() -> dict[str, str]:
    env = {
        name.upper(): value
        for name in (*WINDOWS_CLEAN_ENV_NAMES, *CLEAN_ENV_NETWORK_NAMES)
        if (value := os.environ.get(name))
    }
    if "PATH" in env:
        env["PATH"] = os.pathsep.join(
            entry
            for entry in env["PATH"].split(os.pathsep)
            if (stripped := entry.strip('"'))
            and os.path.isabs(stripped)
            and os.path.splitdrive(stripped)[0]
        )
    return env


def _command_argv(
    command_environment: ProcessCommandEnvironment,
    command: str,
    *,
    cwd: str,
    env: Mapping[str, str] | None,
    child_env: Mapping[str, str],
) -> list[str] | str:
    if command_environment == "unix":
        raise ProcessProtocolError(
            "unsupported_command_environment",
            f"Windows does not support the {command_environment} command environment",
        )
    if command_environment == "direct":
        program, *arguments = direct_argv(command)
        path = next((value for name, value in child_env.items() if name.upper() == "PATH"), "")
        pathext = next(
            (value for name, value in child_env.items() if name.upper() == "PATHEXT"), None
        )
        resolved = resolve_direct_program(program, cwd=cwd, path=path, pathext=pathext)
        if is_windows_batch_script(resolved):
            return build_windows_batch_command_line(
                resolved, arguments, comspec=_system_executable("cmd.exe")
            )
        return [resolved, *arguments]
    # A background process keeps its stdin pipe open for `process.write`, so the
    # model can answer its prompts: no `-NonInteractive` (the local runtime does
    # the same for its background processes).
    return windows_shell_args(command_environment, command, env=env, interactive=True)


@functools.lru_cache(maxsize=1)
def _current_user_sid() -> str:
    result = subprocess.run(
        [_system_executable("whoami.exe"), "/user", "/fo", "csv", "/nh"],
        capture_output=True,
        text=True,
        errors="replace",
        creationflags=_CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        raise OSError(f"could not resolve the current Windows user: {result.stderr.strip()}")
    rows = list(csv.reader(result.stdout.splitlines()))
    if len(rows) != 1 or len(rows[0]) < 2 or not rows[0][1].startswith("S-"):
        raise OSError("could not parse the current Windows user SID")
    return rows[0][1]


def _resume_primary_thread(process_id: int) -> None:
    snapshot = _CREATE_THREAD_SNAPSHOT(_TH32CS_SNAPTHREAD, 0)
    if snapshot == _INVALID_HANDLE_VALUE:
        raise _last_winerror()
    try:
        entry = _ThreadEntry()
        entry.dwSize = ctypes.sizeof(entry)
        found = _THREAD_FIRST(snapshot, ctypes.byref(entry))
        while found:
            if entry.th32OwnerProcessID == process_id:
                thread = _OPEN_THREAD(_THREAD_SUSPEND_RESUME, False, entry.th32ThreadID)
                if not thread:
                    raise _last_winerror()
                try:
                    if _RESUME_THREAD(thread) == 0xFFFFFFFF:
                        raise _last_winerror()
                finally:
                    _CLOSE_HANDLE(thread)
                return
            found = _THREAD_NEXT(snapshot, ctypes.byref(entry))
    finally:
        _CLOSE_HANDLE(snapshot)
    raise OSError(f"could not find the primary thread for process {process_id}")


@functools.lru_cache(maxsize=1)
def _system_directory() -> str:
    buffer = ctypes.create_unicode_buffer(32_768)
    length = _GET_SYSTEM_DIRECTORY(buffer, len(buffer))
    if length == 0:
        raise _last_winerror()
    if length >= len(buffer):
        raise OSError("Windows system directory exceeds the supported path length")
    return buffer.value


def _system_executable(name: str) -> str:
    return str(Path(_system_directory()) / name)


def _last_winerror() -> OSError:
    return _WIN_ERROR(_GET_LAST_ERROR())
