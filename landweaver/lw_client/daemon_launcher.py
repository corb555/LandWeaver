"""Out-of-process daemon launcher and socket readiness probe for LandWeaver.

Provides `ensure_render_daemon()`, which ensures that a background `lw-server` render
daemon is online and accepting connections on a specified `QLocalSocket` endpoint.

Architecture & Startup Workflow:
--------------------------------
1. **Phase 1: Readiness Probe (`_can_connect`)**:
   Attaches a temporary `QLocalSocket` to `socket_name`. If the connection succeeds,
   returns immediately with `already_running=True` without spawning a new process.

2. **Phase 2: Detached Process Launch (`_launch_detached`)**:
   If no server responds, spawns the daemon binary specified by `daemon_cmd` as a detached
   session (`start_new_session=True`, `close_fds=True`, `stdin=DEVNULL`).
   stdout/stderr streams are combined and redirected into an unlinked `tempfile.TemporaryFile`
   to capture startup logs without risking pipe buffer deadlocks.

3. **Phase 3: Readiness Verification Loop (`_wait_for_ready`)**:
   Polls `_can_connect()` every `poll_interval_s` until `startup_timeout_s` is reached.
   Simultaneously checks `process.poll()` for early process crashes.
   If the daemon exits or times out, reads the captured output tail from the temporary file
   and raises `RenderDaemonError` with a detailed diagnostic report.

IPC Transport Support:
----------------------
- **Linux/macOS**: `socket_name` is typically an absolute path to a Unix domain socket
  (e.g., `/tmp/landweaver.sock`).
- **Windows**: `socket_name` is typically a named pipe identifier (e.g., `landweaver_socket`).

Usage Guide:
------------------------------
```python
try:
    result = ensure_render_daemon(
        socket_name="landweaver_socket",
        daemon_cmd=["lw-server", "--config", "config/settings.yml"],
        startup_timeout_s=12.0,
        working_dir="/path/to/project",
    )
    if result.already_running:
        print("Connected to existing daemon.")
    elif result.started:
        print(f"Launched new daemon process (PID {result.pid}).")
except RenderDaemonError as exc:
    print(f"Daemon startup failed:\n{exc}")
```
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import IO, Sequence

from PySide6.QtNetwork import QLocalSocket

# Default timing parameters for daemon readiness verification
DEFAULT_CONNECT_TIMEOUT_MS: int = 300
DEFAULT_STARTUP_TIMEOUT_S: float = 12.0
DEFAULT_POLL_INTERVAL_S: float = 0.10


class RenderDaemonError(RuntimeError):
    """Raised when the render daemon cannot be launched, fails during startup, or times out."""


@dataclass(frozen=True, slots=True)
class DaemonStartupResult:
    """Result container describing the operational state of the render daemon.

    Attributes:
        already_running (bool): True if an existing daemon instance was already accepting socket
        connections.
        started (bool): True if this invocation successfully launched a new background daemon
        process.
        socket_name (str): Local socket name or Unix socket filesystem path probed during startup.
        pid (int | None): Process ID of the newly spawned daemon, or None if an existing daemon
        was reused.
    """

    already_running: bool
    started: bool
    socket_name: str
    pid: int | None = None


@dataclass(slots=True)
class DaemonLauncher:
    """Container holding the spawned process handle and temporary log capture stream.

    Attributes:
        process (subprocess.Popen): Active subprocess handle for the detached daemon.
        output (IO[bytes]): Binary temporary file stream capturing combined stdout/stderr.
    """

    process: subprocess.Popen[bytes]
    output: IO[bytes]


def ensure_render_daemon(
        socket_name: str, daemon_cmd: Sequence[str],
        startup_timeout_s: float = DEFAULT_STARTUP_TIMEOUT_S,
        poll_interval_s: float = DEFAULT_POLL_INTERVAL_S,
        connect_timeout_ms: int = DEFAULT_CONNECT_TIMEOUT_MS,
        working_dir: str | None = None, ) -> DaemonStartupResult:
    """Ensure the render daemon is running and actively accepting IPC connections.

    First attempts a non-destructive `QLocalSocket` connection test. If an active server
    responds, returns a `DaemonStartupResult` with `already_running=True`. Otherwise, spawns a
    detached daemon process and blocks until the socket endpoint becomes ready or timeout occurs.

    Args:
        socket_name: Local socket identifier (named pipe name or Unix domain socket path).
        daemon_cmd: Execution command array (e.g., `["lw-server", "--config", "settings.yml"]`).
        startup_timeout_s: Maximum total seconds to wait for daemon socket readiness (default:
        12.0s).
        poll_interval_s: Sleep duration in seconds between readiness probe attempts (default:
        0.10s).
        connect_timeout_ms: Per-probe socket connection attempt timeout in milliseconds (default:
        300ms).
        working_dir: Optional filesystem working directory for the spawned daemon process.

    Returns:
        DaemonStartupResult: Object indicating whether the daemon was reused or freshly started.

    Raises:
        ValueError: If `socket_name` is whitespace or `daemon_cmd` is empty.
        RenderDaemonError: If the process fails to launch, exits prematurely, or fails socket
        probe before timeout.
    """
    if not socket_name.strip():
        raise ValueError("socket_name must not be empty.")

    if not daemon_cmd:
        raise ValueError("daemon_cmd must not be empty.")

    # Phase 1: Probe existing daemon connection
    if _can_connect(socket_name, connect_timeout_ms):
        return DaemonStartupResult(already_running=True, started=False, socket_name=socket_name,
            pid=None, )

    # Phase 2: Launch detached daemon process with output capture
    launched = _launch_detached(daemon_cmd=daemon_cmd, working_dir=working_dir)

    # Phase 3: Wait for socket readiness while holding temporary log stream open
    try:
        _wait_for_ready(socket_name=socket_name, startup_timeout_s=startup_timeout_s,
            poll_interval_s=poll_interval_s, connect_timeout_ms=connect_timeout_ms,
            launched=launched, )
    finally:
        # Ensure temporary diagnostic file is closed and cleaned up
        launched.output.close()

    return DaemonStartupResult(already_running=False, started=True, socket_name=socket_name,
        pid=launched.process.pid, )


def _can_connect(socket_name: str, timeout_ms: int) -> bool:
    """Probe the local socket endpoint to test if a daemon is actively listening.

    Creates an ephemeral `QLocalSocket`, attempts connection, and immediately disconnects
    if successful.

    Args:
        socket_name: Target local socket name or path.
        timeout_ms: Maximum connection wait time in milliseconds.

    Returns:
        True if the socket connected within `timeout_ms`; False otherwise.
    """
    socket = QLocalSocket()
    try:
        socket.connectToServer(socket_name)
        return socket.waitForConnected(timeout_ms)
    finally:
        if socket.state() == QLocalSocket.ConnectedState:
            socket.disconnectFromServer()


def _launch_detached(
        daemon_cmd: Sequence[str], working_dir: str | None = None, ) -> DaemonLauncher:
    """Spawn the daemon process in a new process group detached from the client session.

    Redirects combined stdout/stderr into an unlinked temporary binary file (`w+b`) to prevent
    pipe buffer deadlocks while preserving startup logs for diagnostics if launch fails.

    Args:
        daemon_cmd: Execution command array.
        working_dir: Optional filesystem working directory.

    Returns:
        DaemonLauncher: Container object holding the Popen handle and temporary log file.

    Raises:
        RenderDaemonError: If OS execution fails (e.g., binary not found on PATH).
    """
    output: IO[bytes] = tempfile.TemporaryFile(mode="w+b")

    try:
        process = subprocess.Popen(daemon_cmd, cwd=working_dir, stdin=subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
            # Detach process group from parent client
            close_fds=True, env=os.environ.copy(), )
    except OSError as exc:
        output.close()
        joined_cmd = " ".join(daemon_cmd)
        raise RenderDaemonError("Failed to launch render server.\n\n"
                                f"Command: {joined_cmd}\n"
                                f"Details: {exc}") from exc

    return DaemonLauncher(process=process, output=output)


def _wait_for_ready(
        socket_name: str, startup_timeout_s: float, poll_interval_s: float, connect_timeout_ms: int,
        launched: DaemonLauncher, ) -> None:
    """Poll the socket endpoint until ready, monitoring for early process termination or timeout.

    Args:
        socket_name: Target socket endpoint name or path.
        startup_timeout_s: Total wait timeout in seconds.
        poll_interval_s: Sleep interval between connection probes in seconds.
        connect_timeout_ms: Per-attempt socket connection timeout in milliseconds.
        launched: `DaemonLauncher` container holding process handle and log file.

    Raises:
        RenderDaemonError: If daemon exits prematurely or fails to accept connections before
        timeout.
    """
    deadline = time.monotonic() + startup_timeout_s

    while time.monotonic() < deadline:
        # Check if socket is accepting connections
        if _can_connect(socket_name, connect_timeout_ms):
            return

        # Check if process died prematurely during startup
        return_code = launched.process.poll()
        if return_code is not None:
            output = _captured_output(launched.output)
            raise RenderDaemonError(f"The render server exited with exit code: {return_code}\n"
                                    f"{_format_process_output(output)}")

        time.sleep(poll_interval_s)

    # Deadline exceeded: process timed out
    output = _captured_output(launched.output)
    process_state = (
        f"still running (PID {launched.process.pid})" if launched.process.poll() is None else
        f"exited with code {launched.process.returncode}")

    raise RenderDaemonError("The render server did not become ready in time.\n\n"
                            f"Process: {process_state}\n"
                            f"Socket: {socket_name}\n"
                            f"{_socket_hint(socket_name)}\n"
                            f"{_format_process_output(output)}")


def _captured_output(stream: IO[bytes], *, max_bytes: int = 32_000) -> str:
    """Read and decode the trailing tail of the combined stdout/stderr stream.

    Args:
        stream: Seekable binary temporary log file stream.
        max_bytes: Maximum number of trailing bytes to read (default: 32,000 bytes).

    Returns:
        UTF-8 decoded output string with non-decodable characters replaced.
    """
    try:
        stream.flush()
        stream.seek(0, os.SEEK_END)
        size = stream.tell()
        stream.seek(max(0, size - max_bytes))
        data = stream.read()
    except (OSError, ValueError):
        return ""

    return data.decode("utf-8", errors="replace").strip()


def _format_process_output(output: str) -> str:
    """Format captured process output into a formatted diagnostic block.

    Args:
        output: Raw decoded stdout/stderr string.

    Returns:
        Formatted multi-line log string.
    """
    if not output:
        return "\nProcess output: <none captured>\n"

    return f"\nProcess output:\n{output}\n"


def _socket_hint(socket_name: str) -> str:
    """Generate diagnostic hints regarding the socket configuration format.

    Args:
        socket_name: Target local socket string.

    Returns:
        Human-readable path diagnostic string.
    """
    socket_path = Path(socket_name)
    if socket_path.is_absolute():
        return f"Socket file exists: {'yes' if socket_path.exists() else 'no'}"
    return "Socket uses a server name rather than an absolute filesystem path."
