# Standard library imports
from typing import TYPE_CHECKING

# Third party imports
from typer.testing import CliRunner

# First party imports
from timeclock_entry_processor.__main__ import app

if TYPE_CHECKING:
  # Standard library imports
  from pathlib import Path

USAGE_ERROR = 2  # click's exit code for a rejected argument
MISSING_FILE = 1  # the CLI body's own exit code when the CSV doesn't exist


def test_week_ending_that_is_not_a_sunday_is_a_usage_error(tmp_path: Path):
  result = CliRunner().invoke(app, [str(tmp_path / "missing.csv"), "--week-ending", "2026-11-28"])

  assert result.exit_code == USAGE_ERROR
  assert "must be a Sunday" in result.output  # not click's "No such option", which also exits 2


def test_sunday_week_ending_is_accepted(tmp_path: Path):
  result = CliRunner().invoke(app, [str(tmp_path / "missing.csv"), "--week-ending", "2026-11-29"])

  assert result.exit_code == MISSING_FILE  # parsing accepted the option and reached the file check
