"""Command-line client for sending render jobs to the Render Server."""

import argparse
from pathlib import Path
import sys
import time
from typing import Optional

from landweaverserver.contract.protocol import Severity, RenderRequest, SERVER_SOCKET_FILE
from PySide6.QtCore import QCoreApplication, QObject, Slot

from landweaver.lw_client.render_client import RenderClient, RenderClientEvent

PROGRESS_BAR_WIDTH = 20


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser.

    Returns:
        Configured argument parser.
    """
    parser = argparse.ArgumentParser(description="Send a render request to the  Render Server.")
    parser.add_argument("--render", help="LandWeaver render configuration YAML file.")
    parser.add_argument("--progress", action="store_true", help="Show progress")
    parser.add_argument("--manifest", default=None,
                        help="LiteBuild profile manifest under build/<region>/ (manifest mode).")
    parser.add_argument("--region", required=True, help="region to render.", )
    parser.add_argument("--output-suffix", default="_biome", help="Output file suffix ", )
    parser.add_argument("--output", default=None, help="IGNORED ", )
    return parser


def build_request_params(args: argparse.Namespace) -> RenderRequest:
    """Build  daemon request parameters from CLI arguments.

    Args:
        args: Parsed and validated arguments.

    Returns:
        Render request parameter dictionary.
    """
    if not args.render:
        raise ValueError("--render is required.")

    # The client path is used solely to identify the config directory. The
    # server receives only the configuration filename and compares directories.
    config_path = Path(args.render).expanduser().resolve()
    manifest_file = None
    if args.manifest is not None:
        manifest_path = Path(args.manifest).expanduser().resolve()
        # The server owns build/<region>. Reject a CLI path pointing anywhere
        # else rather than silently discarding a potentially important directory.
        expected_dir = (Path.cwd() / "build" / args.region).resolve()
        if manifest_path.parent != expected_dir:
            raise ValueError(
                f"--manifest must identify a file in '{expected_dir}'; "
                f"got '{manifest_path}'."
            )
        manifest_file = manifest_path.name

    return RenderRequest(
        config_file=config_path.name,
        config_dir=str(config_path.parent),
        region=args.region,
        output_suffix=args.output_suffix,
        manifest_file=manifest_file,
    )


class CliRunner(QObject):
    def __init__(self, client: RenderClient, app: QCoreApplication, progress) -> None:
        super().__init__()
        self.client = client
        self.app = app
        self.exit_code = 0
        self._last_pct = 0.0
        self._last_print_time = 0.0
        self._update_interval = 5.0  # Seconds between terminal updates
        self.progress = progress

        self.client.status_event.connect(self.on_status_event)
        self.client.progress_received.connect(self.on_progress)
        self.client.job_finished.connect(self.on_finished)
        self.client.error_occurred.connect(self.on_error)
        self.client.message_event.connect(self.on_log)

        # Ensure the renderer is available before the request is submitted.
        self.client.start_render_daemon()

    @Slot(object)
    def on_status_event(self, event: RenderClientEvent) -> None:
        """Translate semantic RenderClient events into concise CLI status output."""
        if event == RenderClientEvent.SERVER_CHECKING:
            pass
        elif event == RenderClientEvent.SERVER_STARTED:
            pass
        elif event == RenderClientEvent.SERVER_ALREADY_RUNNING:
            # Normal no-op path; avoid exposing server lifecycle details.
            pass
        elif event == RenderClientEvent.SERVER_START_FAILED:
            print("Renderer unavailable.")
        elif event == RenderClientEvent.RENDER_SUBMITTED:
            pass
        elif event == RenderClientEvent.RENDER_SUBMIT_FAILED:
            print("Unable to start render.")
        elif event == RenderClientEvent.RENDER_COMPLETE:
            # on_finished() reports the completed output path.
            pass

    @Slot(str, float)
    def on_progress(self, request_id: str, progress_pct: float, remaining: int) -> None:
        if not self.progress: return
        self._last_pct = progress_pct
        current_time = time.time()

        # Update terminal if:
        # 1. Enough time has passed OR
        # 2. This is the very first update OR
        # 3. The job is effectively finished (>= 99.9)
        if (current_time - self._last_print_time >= self._update_interval) or progress_pct >= 99.9:
            sys.stdout.write(f"\rProgress: {progress_pct:6.2f}% {_format_duration(remaining)} remaining")
            sys.stdout.flush()
            self._last_print_time = current_time

    @Slot(str, bool, str)
    def on_finished(self, request_id: str, success: bool, output_path: str) -> None:
        sys.stdout.write("\n")
        if success:
            print(f"Render Finished: {output_path}")
            self.exit_code = 0
        else:
            print("❌ Render failed.")
            self.exit_code = 1

        self.client.shutdown()
        self.app.quit()

    @Slot(str, int, str)
    def on_error(self, request_id: str, severity: int, error_message: str) -> None:
        sys.stdout.write("\n")
        print(f"❌  {error_message}")
        if severity != Severity.WARNING:
            self.exit_code = 1
            self.client.shutdown()
            self.app.quit()

    @Slot(str)
    def on_log(self, message: str) -> None:
        if len(message) > 3:
            print(f" '{message}'")


def _format_duration(seconds: float) -> str:
    if seconds >= 60:
        minutes = int(seconds // 60)
        remaining = int (seconds % 60)
        return f"{minutes}:{remaining:02d}"
    return f"{seconds:.1f}s"




def main(argv: Optional[list[str]] = None) -> int:
    """Run the render CLI.

    Args:
        argv: Optional argv override.

    Returns:
        Process exit code.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        params = build_request_params(args)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2

    app = QCoreApplication(sys.argv if argv is None else [sys.argv[0], *argv])

    client = RenderClient(SERVER_SOCKET_FILE)
    runner = CliRunner(client, app, args.progress)
    print(f"Render: {params.region} - {params.config_file}")

    if not client.request_render(params=params):
        return 1

    app.exec()
    return runner.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
