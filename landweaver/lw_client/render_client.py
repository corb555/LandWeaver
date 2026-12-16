"""Asynchronous PySide6 local socket client for the LandWeaver render daemon.

Provides the `RenderClient` QObject, which manages inter-process communication (IPC)
between the LandWeaver client/GUI and the background `lw-server` render daemon via
a `QLocalSocket` transport.

"""

from __future__ import annotations

from enum import Enum, auto
import json
from pathlib import Path
import shutil
from typing import Any, Optional

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtNetwork import QLocalSocket

from landweaver.lw_client.daemon_launcher import RenderDaemonError, ensure_render_daemon
from landweaverserver.contract.protocol import (
    ClientMsgType, RenderRequest, ReportRequest, ProgressResponse, ServerMsgType, Severity, SERVER_CONFIG,
)


class RenderClientEvent(Enum):
    """Semantic lifecycle events emitted by RenderClient for presentation layers."""

    SERVER_CHECKING = auto()
    SERVER_ALREADY_RUNNING = auto()
    SERVER_STARTED = auto()
    SERVER_START_FAILED = auto()
    RENDER_SUBMITTED = auto()
    RENDER_SUBMIT_FAILED = auto()
    RENDER_COMPLETE = auto()


class RenderClient(QObject):
    """Qt local-socket client that manages communications with the LandWeaver render daemon.

    Translates IPC socket events into Qt signals, allowing GUI tabs or headless scripts
    to monitor rendering progress, logs, completion, and error states without blocking
    the main event loop.

    Qt Signals:
        status_event (Signal[RenderClientEvent]): Semantic server/render lifecycle event intended
        for presentation layers such as RenderTab. The event contains no user-facing text.
        progress_received (Signal[str, float, int]): Emitted with request ID, progress
        percentage (0.0 to 100.0), and estimated remaining seconds (-1 if unknown).
        message_event (Signal[str]): Human-readable diagnostic/log text. This is not authoritative
        application status.
        job_finished (Signal[bool, str]): Emitted upon job completion as `(success_flag,
        output_file_path)`.
        error_occurred (Signal[int, str]): Emitted on IPC or server error as `(Severity_enum_int,
        formatted_error_msg)`.
        connection_changed (Signal[bool]): Low-level socket transport observation. Connection
        state must not be interpreted as daemon availability.

    Attributes:
        socket_name (str): Endpoint identifier (named pipe or Unix socket file path).
        CONNECT_TIMEOUT_MS (int): Maximum time in milliseconds to wait for socket connection (
        1000ms).
        AUTH_TIMEOUT_MS (int): Reserved timeout for handshake operations (1000ms).
    """

    status_event = Signal(object)  # RenderClientEvent
    progress_received = Signal(str, float, int)  # (request_id, progress, remaining seconds)
    message_event = Signal(str)
    job_finished = Signal(str, bool, str)  # (request_id, success, output_path)
    error_occurred = Signal(str, int, str)  # (request_id, severity, details); empty for local errors
    connection_changed = Signal(bool)
    report_received = Signal(str, object)  # (request_id, structural report dictionary)
    report_failed = Signal(str, str)  # (request_id, failure message)

    CONNECT_TIMEOUT_MS = 1000
    AUTH_TIMEOUT_MS = 1000

    def __init__(self, socket_name: str, parent: Optional[QObject] = None) -> None:
        """Initialize the render client and bind socket signal handlers.

        Args:
            socket_name: Local server endpoint name or Unix domain socket path.
            parent: Optional parent QObject for Qt memory management.
        """
        super().__init__(parent)
        self.socket_name = socket_name
        self._request_counter = 0
        self.active_request_id: str | None = None
        self.active_report_request_id: str | None = None
        self._socket = QLocalSocket(self)

        # Internal socket event bindings
        self._socket.connected.connect(self._on_socket_connected_internal)
        self._socket.disconnected.connect(self._on_socket_disconnected_internal)
        self._socket.readyRead.connect(self._on_ready_read)
        self._socket.errorOccurred.connect(self._on_socket_error)

    def start_render_daemon(
            self, working_dir: str | Path | None = None, config_path: str | Path | None = None
    ) -> bool:
        """Ensure the `lw-server` daemon process is running and accepting connections.

        Checks if a server is already listening on `self.socket_name`. If not, spawns
        `lw-server --config <config_path>` as a background daemon process.

        Args:
            working_dir: Working directory for the daemon process. Defaults to `Path.cwd()`.
            config_path: Server configuration file path passed to `--config`. Defaults to
            `SERVER_CONFIG`.

        Returns:
            True if the daemon is reachable or successfully launched; False on launch/validation
            failure.

        Emits:
            status_event (RenderClientEvent): Reports checking, already-running, started, or
            startup-failed outcomes.
            message_event (str): Human-readable daemon diagnostics for logs.
            error_occurred (int, str): Emitted with `Severity.CANCEL` if daemon startup fails.
        """
        if working_dir is None:
            working_dir = Path.cwd()
        if config_path is None:
            config_path = SERVER_CONFIG

        working_dir = Path(working_dir).expanduser()
        config_path = Path(config_path).expanduser()
        daemon_cmd = ["lw-server", "--config", str(config_path)]

        diagnostics = self._daemon_launch_diagnostics(working_dir=working_dir,
            config_path=config_path, daemon_cmd=daemon_cmd, )

        # "Checking" is deliberately truthful for both outcomes: the daemon may already
        # be available, or ensure_render_daemon() may need to launch it.
        self.status_event.emit(RenderClientEvent.SERVER_CHECKING)

        try:
            result = ensure_render_daemon(socket_name=self.socket_name, daemon_cmd=daemon_cmd,
                working_dir=working_dir, startup_timeout_s=12.0, poll_interval_s=0.10,
                connect_timeout_ms=300, )
        except (ValueError, FileNotFoundError, NotADirectoryError, IsADirectoryError,
                RenderDaemonError,) as exc:
            self.status_event.emit(RenderClientEvent.SERVER_START_FAILED)
            self.error_occurred.emit("", Severity.CANCEL,
                f"{exc}\n\nLaunch diagnostics:\n{diagnostics}\n❌ Server Launch Failed", )
            return False

        if result.already_running:
            self.status_event.emit(RenderClientEvent.SERVER_ALREADY_RUNNING)
        else:
            self.status_event.emit(RenderClientEvent.SERVER_STARTED)

        return True

    def _daemon_launch_diagnostics(
            self, *, working_dir: Path, config_path: Path, daemon_cmd: list[str], ) -> str:
        """Generate client-side environment diagnostics for troubleshooting launch failures.

        Args:
            working_dir: Target daemon working directory.
            config_path: Target configuration file path.
            daemon_cmd: Full command invocation list (e.g., `["lw-server", "--config", ...]`).

        Returns:
            Formatted multi-line diagnostic string with status indicators (✅/❌).
        """
        executable = shutil.which(daemon_cmd[0])

        resolved_working_dir = working_dir.resolve(strict=False)
        resolved_config = (
            config_path if config_path.is_absolute() else resolved_working_dir /
                                                          config_path).resolve(
            strict=False)

        working_dir_status = "✅" if resolved_working_dir.is_dir() else "❌"
        config_status = "✅" if resolved_config.is_file() else "❌"

        lines = [f"Command: {' '.join(daemon_cmd)}",
            f"Executable: {executable or '❌ NOT FOUND ON PATH'}",
            f"Working directory: {resolved_working_dir} {working_dir_status}",
            f"Resolved config: {resolved_config} {config_status}", ]

        return "\n".join(lines)

    @Slot()
    def _on_socket_connected_internal(self) -> None:
        """Internal Qt slot connected to `QLocalSocket.connected`. Emits `connection_changed(
        True)`."""
        self.connection_changed.emit(True)

    @Slot()
    def _on_socket_disconnected_internal(self) -> None:
        """Internal Qt slot connected to `QLocalSocket.disconnected`. Emits `connection_changed(
        False)`.

        Note:
            Ignores `RuntimeError` during application teardown if Qt listeners are already
            destroyed.
        """
        try:
            self.connection_changed.emit(False)
        except RuntimeError:
            pass
        if self.active_report_request_id is not None:
            request_id = self.active_report_request_id
            self.active_report_request_id = None
            self.report_failed.emit(request_id, "Disconnected before the report was received.")

    def connect_to_daemon(self) -> bool:
        """Establish or verify a QLocalSocket connection to the daemon endpoint.

        Handles socket state checks:
        - If already `ConnectedState`, returns True immediately.
        - If `ConnectingState`, blocks up to `CONNECT_TIMEOUT_MS` waiting for connection.
        - Otherwise, resets the socket and initiates a fresh `connectToServer` call.

        Returns:
            True if connected and ready for I/O; False on connection failure or empty socket name.

        Emits:
            error_occurred (int, str): Emitted with `Severity.FATAL` if socket name is empty.
        """
        state = self._socket.state()

        if state == QLocalSocket.LocalSocketState.ConnectedState:
            return True

        if state == QLocalSocket.LocalSocketState.ConnectingState:
            return self._socket.waitForConnected(self.CONNECT_TIMEOUT_MS)

        self._socket.abort()

        clean_name = self.socket_name.strip()
        if not clean_name:
            self.error_occurred.emit("", Severity.FATAL, "Socket name is empty.")
            return False

        self._socket.connectToServer(clean_name)

        if not self._socket.waitForConnected(self.CONNECT_TIMEOUT_MS):
            return False

        return True

    def request_render(self, *, params: RenderRequest) -> bool:
        """Serialize and send a render request job over the local socket IPC.

        Ensures a daemon connection, increments the internal job ID, formats the payload
        as newline-delimited JSON, and flushes the socket buffer.

        Args:
            params: Validated `RenderRequest` dataclass instance containing render parameters.

        Returns:
            True if request payload bytes were successfully written and flushed; False otherwise.

        Emits:
            status_event (RenderClientEvent): Reports successful or failed request submission.
            message_event (str): Diagnostic request information for logs.
            error_occurred (int, str): Emitted with `Severity.CANCEL` if socket write/flush fails.
        """
        if self.active_request_id is not None or self.active_report_request_id is not None:
            self.status_event.emit(RenderClientEvent.RENDER_SUBMIT_FAILED)
            return False

        if not self.connect_to_daemon():
            self.status_event.emit(RenderClientEvent.RENDER_SUBMIT_FAILED)
            print("Unable to connect to LandWeaver Server.")
            return False

        self._request_counter += 1
        request_id = str(self._request_counter)
        payload = {
            "msg": "render_request", "request_id": request_id,
            "params": params.to_dict(),
        }

        # NDJSON framing: serialize JSON and append newline delimiter
        message = json.dumps(payload) + "\n"
        written = self._socket.write(message.encode("utf-8"))
        flushed = self._socket.flush()

        if written == -1 or not flushed:
            print("send error")
            self.status_event.emit(RenderClientEvent.RENDER_SUBMIT_FAILED)
            self.error_occurred.emit("", Severity.CANCEL,
                f"Failed to send request: {self._socket.errorString()}", )
            return False

        self.active_request_id = request_id
        self.status_event.emit(RenderClientEvent.RENDER_SUBMITTED)
        self.message_event.emit(f"\nRender {self._request_counter}: {params}")
        return True

    def request_report(self, *, params: ReportRequest) -> bool:
        """Submit a metadata report request without changing render job state.

        Args:
            params: Server-side render configuration identifier.

        Returns:
            Whether the request was written to the connected local socket.
        """
        if self.active_request_id is not None or self.active_report_request_id is not None:
            return False
        if not self.connect_to_daemon():
            self.report_failed.emit("", "Unable to connect to LandWeaver Server.")
            return False

        self._request_counter += 1
        request_id = str(self._request_counter)
        payload = {
            "msg": ClientMsgType.REPORT_REQUEST,
            "request_id": request_id,
            "params": params.to_dict(),
        }
        message = json.dumps(payload) + "\n"
        written = self._socket.write(message.encode("utf-8"))
        flushed = self._socket.flush()
        if written == -1 or not flushed:
            self.report_failed.emit("", f"Failed to send report request: {self._socket.errorString()}")
            return False

        self.active_report_request_id = request_id
        self.message_event.emit(f"Report {request_id}: {params.config_file}")
        return True

    def _on_ready_read(self) -> None:
        """Internal Qt slot triggered when incoming bytes are available on `QLocalSocket`.

        Reads complete newline-delimited JSON strings, parses them into Python dictionaries,
        and dispatches them to `_handle_message()`.
        """
        while self._socket.canReadLine():
            line = bytes(self._socket.readLine()).decode("utf-8").strip()
            if not line:
                continue

            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                self.error_occurred.emit("", Severity.WARNING, "Invalid JSON from Render Server.")
                continue

            self._handle_message(data)

    def _handle_message(self, message: dict[str, Any]) -> None:
        """Parse structured daemon response messages and emit appropriate Qt signals.

        Supported Message Schemas (`ServerMsgType`):
            - `PROGRESS`: Decodes a ProgressResponse and emits
              `progress_received(request_id, progress, remaining)`.
            - `COMPLETE`: Expects `{"path": str}` -> emits `job_finished(True, path)` & disconnects.
            - `ERROR`: Expects `{"severity": int, "message": str, "report": str}`
                       -> emits `error_occurred(severity, msg)` & disconnects.

        Args:
            message: Deserialized JSON response dictionary from the render daemon.
        """
        raw_type = message.get("msg")

        try:
            msg_type = ServerMsgType(raw_type)
        except ValueError:
            self.message_event.emit(f"⚠️ Unknown daemon message type: {raw_type}")
            return

        request_id = message.get("request_id")
        if request_id is None and msg_type != ServerMsgType.ERROR:
            self.message_event.emit("Ignoring server response missing RequestID.")
            return

        if msg_type == ServerMsgType.REPORT_COMPLETE:
            if request_id != self.active_report_request_id:
                self.message_event.emit(f"Ignoring response for inactive RequestID {request_id!r}.")
                return
            from landweaverserver.contract.protocol import ReportCompleteResponse
            try:
                report = ReportCompleteResponse.from_dict(message).report
            except ValueError as exc:
                self.report_failed.emit(request_id, f"Invalid report response: {exc}")
            else:
                self.report_received.emit(request_id, report)
            self.active_report_request_id = None
            self._socket.disconnectFromServer()
            return

        if msg_type == ServerMsgType.ERROR and (request_id == self.active_report_request_id
                or (request_id is None and self.active_report_request_id is not None
                    and self.active_request_id is None)):
            self.report_failed.emit(request_id or "", str(message.get("message", "Unknown report error")))
            self.active_report_request_id = None
            self._socket.disconnectFromServer()
            return

        if request_id is not None and request_id != self.active_request_id:
            self.message_event.emit(f"Ignoring response for inactive RequestID {request_id!r}.")
            return

        match msg_type:
            case ServerMsgType.PROGRESS:
                try:
                    response = ProgressResponse.from_dict(message)
                except ValueError as exc:
                    self.message_event.emit(f"Invalid progress response: {exc}")
                    return
                self.progress_received.emit(
                    response.request_id, float(response.progress), response.remaining
                )

            case ServerMsgType.COMPLETE:
                self.status_event.emit(RenderClientEvent.RENDER_COMPLETE)
                self.job_finished.emit(request_id, True, str(message.get("path", "")))
                self.active_request_id = None
                self._socket.disconnectFromServer()

            case ServerMsgType.ERROR:
                report = message.get("report", "")
                msg = message.get("message", "Unknown Error")
                err_rsp = f"{msg}\nDetails: {report}"
                print(err_rsp)
                self.error_occurred.emit(request_id or "", message.get("severity", Severity.WARNING), err_rsp)
                if request_id is not None:
                    self.active_request_id = None
                self._socket.disconnectFromServer()

    def _on_socket_error(self, socket_error: QLocalSocket.LocalSocketError) -> None:
        """Internal Qt slot connected to `QLocalSocket.errorOccurred`.

        Args:
            socket_error: Qt local socket error code enum.
        """
        message = self._friendly_socket_error_message(socket_error)
        if self.active_report_request_id is not None:
            request_id = self.active_report_request_id
            self.active_report_request_id = None
            self.report_failed.emit(request_id, message)
        else:
            self.error_occurred.emit("", Severity.CANCEL, message)

    def _friendly_socket_error_message(
            self, socket_error: QLocalSocket.LocalSocketError
    ) -> str:
        """Translate raw `QLocalSocketError` codes into detailed, actionable troubleshooting steps.

        Args:
            socket_error: Qt local socket error code enum.

        Returns:
            Human-readable, diagnostic error string with actionable fix instructions.
        """
        socket_name = self.socket_name or "<not set>"
        raw_error = self._socket.errorString()

        if socket_error == QLocalSocket.LocalSocketError.ServerNotFoundError:
            return ("Could not connect to the render server.\n\n"
                    f"Socket: {socket_name}\n"
                    "The server does not appear to be running, or the socket path/name is "
                    "wrong.\n\n"
                    "To fix:\n"
                    "1. Start the render daemon.\n"
                    "2. Verify the socket setting matches the daemon configuration.\n")

        if socket_error == QLocalSocket.LocalSocketError.ConnectionRefusedError:
            return ("The Render Server is unavailable.\n\n"
                    f"Socket: {socket_name}\n"
                    f"Details: {raw_error}")

        if socket_error == QLocalSocket.LocalSocketError.SocketAccessError:
            return ("Permission denied while connecting to the render server.\n\n"
                    f"Socket: {socket_name}\n"
                    "Check the socket file permissions and the user running the client.")

        if socket_error == QLocalSocket.LocalSocketError.SocketTimeoutError:
            return ("Timed out while connecting to the render server.\n\n"
                    f"Socket: {socket_name}\n"
                    "The server may be busy or unresponsive.")

        if socket_error == QLocalSocket.LocalSocketError.PeerClosedError:
            return ("The render server closed the connection.\n\n"
                    f"Socket: {socket_name}\n"
                    "The server may have shut down or restarted.")

        if socket_error == QLocalSocket.LocalSocketError.OperationError:
            return ("The render client could not complete the socket operation.\n\n"
                    f"Socket: {socket_name}\n"
                    f"Details: {raw_error}")

        if (socket_error == QLocalSocket.LocalSocketError.UnsupportedSocketOperationError):
            return ("This socket operation is not supported on this system.\n\n"
                    f"Socket: {socket_name}\n"
                    f"Details: {raw_error}")

        # Qt often reports an unhelpful "Invalid name" for malformed or missing sockets.
        if socket_error == QLocalSocket.LocalSocketError.UnknownSocketError:
            if not self.socket_name:
                return (
                    "Could not connect to the render server because the socket name is empty.\n\n"
                    "Check the client and daemon configuration.")

            socket_path = Path(self.socket_name)
            if socket_path.is_absolute() and not socket_path.exists():
                return ("Could not connect to the render server.\n\n"
                        f"Socket: {socket_name}\n"
                        "The socket file was not found. The server may not be running.\n\n"
                        "To fix:\n"
                        "1. Start the render daemon.\n"
                        "2. Verify the socket path in the configuration.\n")

            return ("Could not connect to the render server.\n\n"
                    f"Socket: {socket_name}\n"
                    "The socket name/path appears to be invalid, or the server is not running.\n\n"
                    f"Qt details: {raw_error}")

        return ("An unexpected socket error occurred while connecting to the render server.\n\n"
                f"Socket: {socket_name}\n"
                f"Qt details: {raw_error}")

    def shutdown(self) -> None:
        """Safely disconnect and tear down the underlying socket connection.

        Blocks Qt signals on the socket prior to aborting to prevent late teardown
        signal emissions or runtime errors during application destruction.
        """
        if self._socket:
            self._socket.blockSignals(True)
            self._socket.abort()
