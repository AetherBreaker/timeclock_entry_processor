"""Typer CLI entry point; connects to the parent's log queue when launched as a subprocess."""

# Standard library imports
from calendar import SUNDAY
from datetime import datetime  # noqa: TC003 -- typer reads cli()'s annotations at runtime to parse --week-ending
from multiprocessing import Queue
from multiprocessing.managers import BaseManager
from os import environ
from pathlib import Path
from sys import platform
from typing import TYPE_CHECKING, Annotated

# Third party imports
import typer
from rich.console import Console

environ["TYPER_USE_RICH "] = "0"

RICH_CONSOLE = Console(
  width=None if platform == "win32" else 165,
  log_time=platform == "win32",
)
PROJECT_NAME = "timeclock_entry_processor"
LOGGING_TYPE = "per_run"

CWD = Path.cwd()


class ClientQueueManager(BaseManager):
  """Client side of the parent process's queue manager; `get_shared_queue` is registered at import."""

  if TYPE_CHECKING:

    def get_shared_queue(self) -> Queue:
      """Proxy for the parent's shared log-record queue."""
      ...


ClientQueueManager.register("get_shared_queue")

app = typer.Typer()


@app.command()
def cli(
  csv_file: Path,
  manifest_file: Annotated[Path | None, typer.Argument()] = None,
  output_folder: Annotated[Path, typer.Argument()] = CWD / "timeclock_entry_processor_output",
  logging_queue_authkey: Annotated[str | None, typer.Argument()] = None,
  week_ending: Annotated[
    datetime | None,
    typer.Option(formats=["%Y-%m-%d"], help="Sunday ending the report's week; entries clocked in outside it are set aside."),
  ] = None,
):
  """Generate per-store-week timeline PDFs from `csv_file`, optionally writing a manifest of outputs."""
  if week_ending is not None and week_ending.weekday() != SUNDAY:
    raise typer.BadParameter("must be a Sunday: weeks run Monday through Sunday", param_hint="'--week-ending'")
  if not csv_file.exists():
    RICH_CONSOLE.print(f"[red]Error: File '{csv_file}' does not exist.[/red]")
    raise typer.Exit(code=1)
  output_folder.mkdir(parents=True, exist_ok=True)

  if logging_queue_authkey is not None:
    authkey = bytes.fromhex(logging_queue_authkey)
    manager = ClientQueueManager(address=("127.0.0.1", 50000), authkey=authkey)
    manager.connect()
    mp_queue = manager.get_shared_queue()
  else:
    mp_queue = Queue()

    # First party imports
  from aeth_ext import initialize

  initialize(mp_queue, logging="to_queue" if logging_queue_authkey is not None else True)

  # First party imports
  from timeclock_entry_processor import main

  main(mp_queue, csv_file, output_folder, manifest_file, week_ending.date() if week_ending is not None else None)


if __name__ == "__main__":
  app()
