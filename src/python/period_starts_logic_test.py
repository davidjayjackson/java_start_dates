#!/usr/bin/env python3
"""Framework-free assertion test harness for period_starts_logic. Run with:
    python3 period_starts_logic_test.py
Exits with a non-zero status if any assertion fails.
"""

import sys
from datetime import date

import period_starts_logic as pl

_pass_count = 0
_fail_count = 0


def _pass(label):
    global _pass_count
    _pass_count += 1
    print("  OK  " + label)


def _fail(label):
    global _fail_count
    _fail_count += 1
    print("FAIL  " + label)


def expect(label, actual, expected):
    if actual == expected:
        _pass(label)
    else:
        _fail("%s -- expected <%s> but was <%s>" % (label, expected, actual))


def expect_raises(label, fn):
    try:
        fn()
        _fail(label)
    except ValueError:
        _pass(label)


# ---- week starts across year boundaries --------------------------------

def test_week_start_across_year_boundary():
    jan1 = date(2023, 1, 1)  # a Sunday
    expect("weekStart Sunday(1) on a Sunday returns itself", pl.week_start(jan1, 1), jan1)
    expect("weekStart Monday(2) rolls back across the year boundary",
           pl.week_start(jan1, 2), date(2022, 12, 26))

    jan3 = date(2022, 1, 3)  # a Monday
    expect("weekStart Sunday(1) rolls back one day into the new year",
           pl.week_start(jan3, 1), date(2022, 1, 2))


def test_week_start_idempotent_on_boundary_day():
    fri = date(2024, 3, 15)  # a Friday
    expect("a date already on the week-start day returns itself", pl.week_start(fri, 6), fri)


# ---- Feb 29 --------------------------------------------------------------

def test_feb29_leap_year():
    feb29 = date(2024, 2, 29)
    expect("monthStart(Feb 29) is Feb 1", pl.month_start(feb29), date(2024, 2, 1))
    expect("yearStart(Feb 29, calendar year) is Jan 1", pl.year_start(feb29, 1), date(2024, 1, 1))
    expect("weekStart Monday(2) on Feb 29 rolls back to Feb 26",
           pl.week_start(feb29, 2), date(2024, 2, 26))
    expect("quarterStart(Feb 29, calendar) is Jan 1", pl.quarter_start(feb29, 1), date(2024, 1, 1))


# ---- fiscal year offsets --------------------------------------------------

def test_fiscal_year_offsets():
    fy = 10  # fiscal year starts October

    expect("quarterStart fiscal Oct, Nov 2023 -> Oct 1 2023",
           pl.quarter_start(date(2023, 11, 15), fy), date(2023, 10, 1))
    expect("yearStart fiscal Oct, Nov 2023 -> Oct 1 2023",
           pl.year_start(date(2023, 11, 15), fy), date(2023, 10, 1))

    expect("quarterStart fiscal Oct, Feb 2024 -> Jan 1 2024",
           pl.quarter_start(date(2024, 2, 15), fy), date(2024, 1, 1))
    expect("yearStart fiscal Oct, Feb 2024 -> Oct 1 2023",
           pl.year_start(date(2024, 2, 15), fy), date(2023, 10, 1))

    expect("quarterStart fiscal Oct, Aug 2024 -> Jul 1 2024",
           pl.quarter_start(date(2024, 8, 10), fy), date(2024, 7, 1))


def test_fiscal_year_prior_year_q4():
    sep2023 = date(2023, 9, 20)
    expect("Sep 2023 belongs to prior fiscal year's Q4 (starts Jul 2023)",
           pl.quarter_start(sep2023, 10), date(2023, 7, 1))
    expect("Sep 2023's fiscal year started Oct 2022",
           pl.year_start(sep2023, 10), date(2022, 10, 1))


def test_calendar_quarters():
    expect("Q1 calendar quarter start", pl.quarter_start(date(2024, 2, 1), 1), date(2024, 1, 1))
    expect("Q2 calendar quarter start", pl.quarter_start(date(2024, 5, 1), 1), date(2024, 4, 1))
    expect("Q3 calendar quarter start", pl.quarter_start(date(2024, 8, 1), 1), date(2024, 7, 1))
    expect("Q4 calendar quarter start", pl.quarter_start(date(2024, 11, 1), 1), date(2024, 10, 1))


# ---- column-selector permutations -----------------------------------------

def test_column_selector_permutations():
    expect("default", pl.parse_columns(None), ["WEEK", "MONTH", "QUARTER", "YEAR"])
    expect("empty string defaults", pl.parse_columns("   "), ["WEEK", "MONTH", "QUARTER", "YEAR"])
    expect("single letter tokens", pl.parse_columns("w,m,q,y"), ["WEEK", "MONTH", "QUARTER", "YEAR"])
    expect("full-word tokens, mixed case", pl.parse_columns("Year,Quarter"), ["YEAR", "QUARTER"])
    expect("space-separated", pl.parse_columns("M Q"), ["MONTH", "QUARTER"])
    expect("single column", pl.parse_columns("W"), ["WEEK"])
    expect("order is preserved, not normalized", pl.parse_columns("Y,W,Q,M"),
           ["YEAR", "WEEK", "QUARTER", "MONTH"])


# ---- empty / invalid cells -------------------------------------------------

def test_empty_and_invalid_cells():
    dates = [["2024-01-15"], [""], [None], ["not-a-date"], [45500.0]]
    result = pl.period_starts(dates, ["MONTH"], 2, 1, False, pl.DEFAULT_NULL_DATE)

    expect("row count matches input", len(result), len(dates))
    _pass("valid ISO date row produces a numeric serial") if isinstance(result[0][0], int) \
        else _fail("valid ISO date row produces a numeric serial -- was %r" % (result[0][0],))
    expect("empty string cell produces empty output", result[1][0], "")
    expect("null cell produces empty output", result[2][0], "")
    expect("unparseable string produces empty output, not an error", result[3][0], "")
    _pass("numeric serial cell produces a numeric serial") if isinstance(result[4][0], int) \
        else _fail("numeric serial cell produces a numeric serial -- was %r" % (result[4][0],))


# ---- string parsing --------------------------------------------------

def test_date_string_parsing():
    expect("ISO yyyy-MM-dd", pl.parse_date("2024-07-04", pl.DEFAULT_NULL_DATE), date(2024, 7, 4))
    expect("US M/d/yyyy", pl.parse_date("7/4/2024", pl.DEFAULT_NULL_DATE), date(2024, 7, 4))
    expect("US MM/dd/yyyy", pl.parse_date("07/04/2024", pl.DEFAULT_NULL_DATE), date(2024, 7, 4))
    expect("empty string is None (not an error)", pl.parse_date("", pl.DEFAULT_NULL_DATE), None)
    expect("garbage string is None (not an error)", pl.parse_date("banana", pl.DEFAULT_NULL_DATE), None)
    expect("None cell is None", pl.parse_date(None, pl.DEFAULT_NULL_DATE), None)


# ---- serial round trip -------------------------------------------------

def test_serial_round_trip():
    d = date(2024, 3, 15)
    serial = pl.to_serial(d, pl.DEFAULT_NULL_DATE)
    back = pl.parse_date(serial, pl.DEFAULT_NULL_DATE)
    expect("serial round-trips back to the same date", back, d)
    expect("1900-01-01 is serial 2 under the default null date",
           pl.to_serial(date(1900, 1, 1), pl.DEFAULT_NULL_DATE), 2)


# ---- includeHeaders -----------------------------------------------------

def test_include_headers():
    dates = [["2024-01-15"]]
    result = pl.period_starts(dates, ["WEEK", "MONTH"], 2, 1, True, pl.DEFAULT_NULL_DATE)
    expect("header row added", len(result), 2)
    expect("header label for WEEK", result[0][0], "Week Start")
    expect("header label for MONTH", result[0][1], "Month Start")
    _pass("data row follows header") if isinstance(result[1][1], int) \
        else _fail("data row follows header -- was %r" % (result[1][1],))


# ---- structural validation errors --------------------------------------

def test_invalid_week_start_rejected():
    expect_raises("weekStart=0 rejected", lambda: pl.validate_week_start(0))
    expect_raises("weekStart=8 rejected", lambda: pl.validate_week_start(8))


def test_invalid_fiscal_month_rejected():
    expect_raises("fiscalYearStartMonth=0 rejected", lambda: pl.validate_fiscal_year_start_month(0))
    expect_raises("fiscalYearStartMonth=13 rejected", lambda: pl.validate_fiscal_year_start_month(13))


def test_unknown_column_token_rejected():
    expect_raises("unknown column token rejected", lambda: pl.parse_columns("X"))


def main():
    test_week_start_across_year_boundary()
    test_week_start_idempotent_on_boundary_day()
    test_feb29_leap_year()
    test_fiscal_year_offsets()
    test_fiscal_year_prior_year_q4()
    test_calendar_quarters()
    test_column_selector_permutations()
    test_empty_and_invalid_cells()
    test_date_string_parsing()
    test_serial_round_trip()
    test_include_headers()
    test_invalid_week_start_rejected()
    test_invalid_fiscal_month_rejected()
    test_unknown_column_token_rejected()

    print()
    print("%d passed, %d failed" % (_pass_count, _fail_count))
    if _fail_count > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
