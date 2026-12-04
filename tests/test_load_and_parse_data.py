# Standard library imports
from typing import TYPE_CHECKING

# First party imports
from timeclock_entry_processor import RejectReason, load_and_parse_data

if TYPE_CHECKING:
  # Standard library imports
  from pathlib import Path

HEADER = 'Store,"Employee Name","In Time","Out Time","Biometric In","Biometric Out","Change History","Time Worked",Manual,Edited,"Entry Type"'
STORE = "15 - Sweet Fire Tobacco 015"
EMPLOYEE = "0100001 - JANE DOE"


def write_report(path: Path, *rows: tuple[str, str, str]) -> Path:
  """Write `(in_time, out_time, time_worked)` rows in the vendor report's exact CSV shape."""
  lines = [HEADER]
  lines.extend(f'"{STORE}","{EMPLOYEE}","{in_t}","{out_t}",Yes,Yes,No,"{worked}",No,No,Standard' for in_t, out_t, worked in rows)
  path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  return path


NORMAL_SHIFT = ("11/23/2026 01:58 PM", "11/23/2026 08:09 PM", "6.18 Hours")


def test_entry_with_out_before_in_is_set_aside(tmp_path: Path):
  # The 2026-12-01 production row: an orphaned Saturday clock-out whose In Time was filled by Monday's clock-in.
  report = write_report(tmp_path / "r.csv", NORMAL_SHIFT, ("11/30/2026 12:58 PM", "11/28/2026 09:11 PM", "-39.79 Hours"))

  df, rejected = load_and_parse_data(report)

  assert df["In Time"].dt.strftime("%m/%d/%Y %I:%M %p").tolist() == ["11/23/2026 01:58 PM"]
  assert rejected == [
    {
      "store_number": 15,
      "employee": EMPLOYEE,
      "in_time": "11/30/2026 12:58 PM",
      "out_time": "11/28/2026 09:11 PM",
      "time_worked": "-39.79 Hours",
      "reasons": [RejectReason.OUT_BEFORE_IN, RejectReason.NEGATIVE_HOURS],
    }
  ]


def test_negative_hours_with_ordered_times_is_set_aside(tmp_path: Path):
  report = write_report(tmp_path / "r.csv", ("11/24/2026 02:00 PM", "11/24/2026 08:00 PM", "-6.00 Hours"))

  df, rejected = load_and_parse_data(report)

  assert df.empty
  assert [r["reasons"] for r in rejected] == [[RejectReason.NEGATIVE_HOURS]]


def test_missing_out_time_is_kept_even_when_clocked_in_after_the_default_out_time(tmp_path: Path):
  # A missing Out Time is filled with 9 PM on the In date; clocking in at 9:30 PM must not then read as Out-before-In.
  report = write_report(tmp_path / "r.csv", ("11/24/2026 09:30 PM", "N/A", "0 Hours"))

  df, rejected = load_and_parse_data(report)

  assert len(df) == 1
  assert rejected == []


def test_kept_rows_keep_the_column_order_the_aggregator_reads_positionally(tmp_path: Path):
  # ScheduledReportAggregator reads each week CSV with fixed positional `names=`, so column order is a contract.
  report = write_report(tmp_path / "r.csv", NORMAL_SHIFT)

  df, _ = load_and_parse_data(report)

  assert list(df.columns) == ["Store", "Employee Name", "In Time", "Out Time", "Time Worked", "Hours Worked", "Date", "Store Number"]
