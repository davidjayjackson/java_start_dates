# =====================================================================
# period_starts_logic.py
#
# Pure date coercion and period-start math for the PeriodStarts add-in.
# Deliberately free of any uno/unohelper imports so it can be exercised
# by period_starts_logic_test.py with plain `python3`, no LibreOffice
# needed. PeriodStartsAddIn.py imports this module for the actual UNO
# component glue.
#
# Stdlib only (datetime) -- no third-party dependencies.
# =====================================================================

import math
from datetime import date, timedelta

DEFAULT_NULL_DATE = date(1899, 12, 30)

_ISO_FORMAT = "%Y-%m-%d"
_US_SLASH_FORMAT = "%m/%d/%Y"

COLUMN_TOKENS = {
    "W": "WEEK", "WEEK": "WEEK",
    "M": "MONTH", "MONTH": "MONTH",
    "Q": "QUARTER", "QUARTER": "QUARTER",
    "Y": "YEAR", "YEAR": "YEAR",
}

HEADER_LABELS = {
    "WEEK": "Week Start",
    "MONTH": "Month Start",
    "QUARTER": "Quarter Start",
    "YEAR": "Year Start",
}


# ---- serial / coercion -------------------------------------------------

def to_serial(d, null_date):
    return (d - null_date).days


def parse_date(cell, null_date):
    """Coerces a single spreadsheet cell value into a date.

    Returns the parsed date, or None if the cell is empty or cannot be
    parsed as a date (both cases are treated the same way by callers: an
    empty output cell, never a thrown error).
    """
    if cell is None:
        return None
    if isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        return null_date + timedelta(days=int(math.floor(cell)))
    if isinstance(cell, str):
        s = cell.strip()
        if not s:
            return None
        for fmt in (_ISO_FORMAT, _US_SLASH_FORMAT):
            try:
                from datetime import datetime
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        return None
    return None


# ---- argument validation -------------------------------------------------

def validate_week_start(week_start):
    w = 2 if week_start is None else int(week_start)
    if w < 1 or w > 7:
        raise ValueError("weekStart must be between 1 and 7, was: %d" % w)
    return w


def validate_fiscal_year_start_month(month):
    m = 1 if month is None else int(month)
    if m < 1 or m > 12:
        raise ValueError("fiscalYearStartMonth must be between 1 and 12, was: %d" % m)
    return m


def parse_columns(columns):
    spec = columns if (columns is not None and columns.strip()) else "W,M,Q,Y"
    tokens = [t for t in spec.replace(",", " ").split() if t]
    result = []
    for t in tokens:
        key = t.strip().upper()
        if key not in COLUMN_TOKENS:
            raise ValueError("Unknown column token: '%s'" % t)
        result.append(COLUMN_TOKENS[key])
    return result


# ---- period math -------------------------------------------------------

def week_start(d, week_start_val):
    """Rolls back to the most recent occurrence of week_start_val's day,
    inclusive. week_start_val: 1 = Sunday, 2 = Monday, ..., 7 = Saturday."""
    target = (week_start_val - 2) % 7  # Python weekday(): Monday=0 .. Sunday=6
    diff = (d.weekday() - target) % 7
    return d - timedelta(days=diff)


def month_start(d):
    return d.replace(day=1)


def quarter_start(d, fiscal_year_start_month):
    m = fiscal_year_start_month
    fiscal_month_index = (d.month - m) % 12
    quarter_offset = (fiscal_month_index // 3) * 3
    start_month = ((m - 1 + quarter_offset) % 12) + 1

    in_fiscal_start_calendar_year = d.month >= m
    fiscal_year_start_calendar_year = d.year if in_fiscal_start_calendar_year else d.year - 1
    year = fiscal_year_start_calendar_year if start_month >= m else fiscal_year_start_calendar_year + 1

    return date(year, start_month, 1)


def year_start(d, fiscal_year_start_month):
    m = fiscal_year_start_month
    if d.month >= m:
        return date(d.year, m, 1)
    return date(d.year - 1, m, 1)


def period_start(column, d, week_start_val, fiscal_year_start_month):
    if column == "WEEK":
        return week_start(d, week_start_val)
    if column == "MONTH":
        return month_start(d)
    if column == "QUARTER":
        return quarter_start(d, fiscal_year_start_month)
    if column == "YEAR":
        return year_start(d, fiscal_year_start_month)
    raise ValueError("Unreachable: %s" % column)


# ---- PERIODSTARTS array computation ------------------------------------

def period_starts(dates, columns, week_start_val, fiscal_year_start_month, include_headers, null_date):
    """Computes the full PERIODSTARTS result grid.

    dates: row-major input grid; only column 0 of each row is read.
    Returns a grid sized [len(dates) + (1 if include_headers else 0)][len(columns)];
    a cell is a numeric serial for a parseable date, or "" for an empty/
    unparseable input cell.
    """
    n = len(dates)
    k = len(columns)
    header_rows = 1 if include_headers else 0
    result = [[None] * k for _ in range(n + header_rows)]

    if include_headers:
        for c in range(k):
            result[0][c] = HEADER_LABELS[columns[c]]

    for r in range(n):
        row = dates[r]
        cell = row[0] if row else None
        d = parse_date(cell, null_date)
        for c in range(k):
            if d is None:
                result[r + header_rows][c] = ""
            else:
                ps = period_start(columns[c], d, week_start_val, fiscal_year_start_month)
                result[r + header_rows][c] = to_serial(ps, null_date)

    return result
