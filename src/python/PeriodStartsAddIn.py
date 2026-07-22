# =====================================================================
# PeriodStartsAddIn.py
#
# A LibreOffice Calc Add-In (UNO component) implementing PERIODSTARTS /
# WEEKSTART / MONTHSTART / QUARTERSTART / YEARSTART in pure Python.
#
# All date math and coercion lives in period_starts_logic.py (stdlib
# only, no uno/unohelper imports, unit-testable standalone). This file
# only handles UNO plumbing: unwrapping cell/range arguments into plain
# Python values, and turning a structural validation error into a
# descriptive string returned into the cell (rather than raising a UNO
# exception type whose Python marshalling isn't exercised by any of the
# other add-ins already installed in this profile). Display names,
# descriptions, categories and CompatibilityName all come from
# CalcAddIn.xcu -- no XAddIn implementation is needed here, matching
# those other Python add-ins (MOVAVG, STOCKDATA, LIST).
#
# NullDate caveat: LibreOffice lets a document override its null date
# (the default is 1899-12-30). A fully general add-in would read the
# calling document's NullDate from its NumberFormatsSupplier. Classic
# UNO Add-In calls, however, are stateless -- a function call is never
# handed a reference to the calling document or sheet -- so there is no
# reliable way to look that document up from inside a synchronous
# function call. We therefore use the documented default (1899-12-30)
# unconditionally; see README.md.
#
# Dependencies: none beyond LibreOffice's bundled Python + UNO bridge.
# =====================================================================

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import unohelper

from com.sun.star.lang import XServiceInfo, XServiceName
from org.libreoffice.calc.periodstarts import XPeriodStarts

import period_starts_logic as logic

IMPL_NAME = "org.libreoffice.calc.periodstarts.PeriodStartsAddIn.python"
OWN_SERVICE = "org.libreoffice.calc.periodstarts.PeriodStarts"
ADDIN_SERVICE = "com.sun.star.sheet.AddIn"

NULL_DATE = logic.DEFAULT_NULL_DATE


def _is_omitted(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _to_optional_int(value):
    if _is_omitted(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _to_optional_str(value):
    if _is_omitted(value):
        return None
    try:
        return str(value)
    except Exception:
        return None


def _to_optional_bool(value, default):
    if _is_omitted(value):
        return default
    try:
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes")
        return bool(value)
    except Exception:
        return default


def _flatten_grid(dates):
    if dates is None:
        return []
    return [list(row) if isinstance(row, (list, tuple)) else [row] for row in dates]


class PeriodStartsAddIn(unohelper.Base, XPeriodStarts, XServiceInfo, XServiceName):
    def __init__(self, ctx):
        self.ctx = ctx

    # ---- XPeriodStarts (the spreadsheet functions) ---------------------
    #
    # Each public method is a thin try/except wrapper around a private
    # _impl -- matching the pattern already proven to work for the other
    # Python add-ins in this profile (see STOCKDATA): catch everything and
    # surface it as a returned string, rather than raise a UNO exception
    # type whose marshalling from Python isn't exercised anywhere else.

    def PERIODSTARTS(self, dates, columns, weekStart, fiscalYearStartMonth, includeHeaders):
        try:
            return self._periodstarts_impl(dates, columns, weekStart, fiscalYearStartMonth, includeHeaders)
        except Exception as e:
            return ((("PERIODSTARTS error: %s" % e,),))

    def _periodstarts_impl(self, dates, columns, weekStart, fiscalYearStartMonth, includeHeaders):
        columns_spec = _to_optional_str(columns)
        week_start_val = _to_optional_int(weekStart)
        fiscal_year_val = _to_optional_int(fiscalYearStartMonth)
        headers = _to_optional_bool(includeHeaders, False)

        cols = logic.parse_columns(columns_spec)
        week_start_resolved = logic.validate_week_start(week_start_val)
        fiscal_year_resolved = logic.validate_fiscal_year_start_month(fiscal_year_val)

        safe_dates = _flatten_grid(dates)
        return tuple(
            tuple(row) for row in
            logic.period_starts(safe_dates, cols, week_start_resolved, fiscal_year_resolved, headers, NULL_DATE)
        )

    def WEEKSTART(self, date, weekStart):
        try:
            resolved = logic.validate_week_start(_to_optional_int(weekStart))
            d = logic.parse_date(date, NULL_DATE)
            if d is None:
                return ""
            return logic.to_serial(logic.week_start(d, resolved), NULL_DATE)
        except Exception as e:
            return "WEEKSTART error: %s" % e

    def MONTHSTART(self, date):
        try:
            d = logic.parse_date(date, NULL_DATE)
            if d is None:
                return ""
            return logic.to_serial(logic.month_start(d), NULL_DATE)
        except Exception as e:
            return "MONTHSTART error: %s" % e

    def QUARTERSTART(self, date, fiscalYearStartMonth):
        try:
            resolved = logic.validate_fiscal_year_start_month(_to_optional_int(fiscalYearStartMonth))
            d = logic.parse_date(date, NULL_DATE)
            if d is None:
                return ""
            return logic.to_serial(logic.quarter_start(d, resolved), NULL_DATE)
        except Exception as e:
            return "QUARTERSTART error: %s" % e

    def YEARSTART(self, date, fiscalYearStartMonth):
        try:
            resolved = logic.validate_fiscal_year_start_month(_to_optional_int(fiscalYearStartMonth))
            d = logic.parse_date(date, NULL_DATE)
            if d is None:
                return ""
            return logic.to_serial(logic.year_start(d, resolved), NULL_DATE)
        except Exception as e:
            return "YEARSTART error: %s" % e

    # ---- XServiceName ---------------------------------------------------

    def getServiceName(self):
        return OWN_SERVICE

    # ---- XServiceInfo -----------------------------------------------------

    def getImplementationName(self):
        return IMPL_NAME

    def supportsService(self, name):
        return name in (ADDIN_SERVICE, OWN_SERVICE)

    def getSupportedServiceNames(self):
        return (ADDIN_SERVICE, OWN_SERVICE)


# Passive registration: LibreOffice imports this module and reads
# g_ImplementationHelper to learn what this component provides.
g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(
    PeriodStartsAddIn, IMPL_NAME, (ADDIN_SERVICE, OWN_SERVICE),
)
