<p align="center">
  <img src="assets/banner.png" alt="PeriodStarts — Week · Month · Quarter · Year start dates for LibreOffice Calc" width="100%">
</p>

# Tutorial: PeriodStarts in LibreOffice Calc

A walkthrough of `PERIODSTARTS`, `WEEKSTART`, `MONTHSTART`, `QUARTERSTART`, and
`YEARSTART` using a real daily dataset, from install to a fiscal-year rollup.

## 1. Install

```sh
./build.sh
unopkg add build/PeriodStarts.oxt
```

Restart Calc (or any open documents) afterward so the new functions are
picked up. See [README.md](README.md) for the full function reference.

## 2. The sample data

The example workbook (`assets/tutorial/PeriodStarts-Tutorial.ods`) is a real
column of daily dates — 365 days of 1945 — with the add-in's functions
applied directly in the columns beside it:

<p align="center">
  <img src="assets/tutorial/screenshots/01-sample-workbook.png" alt="The tutorial workbook open in LibreOffice Calc, showing the Date/Ra input columns" width="100%">
</p>

This is a good stand-in for the kind of column PERIODSTARTS is built for:
one row per day, and a need to roll it up to week/month/quarter/year
boundaries for aggregation (`SUMIF`, pivot tables, charts, etc.).

## 3. The scalar functions

Each takes a single date and returns the start of the containing period.
Typed directly into a cell:

```
=WEEKSTART(A2)
=MONTHSTART(A2)
=QUARTERSTART(A2)
=YEARSTART(A2)
```

`WEEKSTART` defaults to weeks starting Monday; `QUARTERSTART`/`YEARSTART`
default to the calendar year. Format the output cell as a date to read it
as one rather than a raw serial number. Applied to the full 1945 column
(plus a fiscal-year-October comparison in the last two columns):

<p align="center">
  <img src="assets/tutorial/screenshots/02-scalar-functions.png" alt="The Demo sheet with Week Start, Month Start, Quarter Start, Year Start, and fiscal-year columns computed for every row" width="100%">
</p>

Reading down the `Week Start` column: it holds at `1945-01-01` for the first
week, then steps to `1945-01-08`, `1945-01-15`, `1945-01-22` — a new Monday
every 7 rows, since 1945-01-01 is itself a Monday. `Month Start`/`Quarter
Start`/`Year Start` all hold at `1945-01-01` throughout January, as
expected. The last two columns repeat the same math with
`fiscalYearStartMonth = 10`: `Year Start (FY=Oct)` correctly reads
`1944-10-01` for every January row, since a fiscal year that starts in
October of the *previous* calendar year is still running through January.

## 4. PERIODSTARTS: the array function

For a whole column at once, `PERIODSTARTS` returns a 2-D block instead of
one cell per formula:

```
=PERIODSTARTS(A2:A366)
=PERIODSTARTS(A2:A366; "Q,Y")
=PERIODSTARTS(A2:A366; "W"; 1)
=PERIODSTARTS(A2:A366; "M,Q"; ; ; TRUE())
```

Select a range as wide as the `columns` token count and as tall as the
input (plus one row if `includeHeaders` is `TRUE()`), type the formula in
the top-left cell, and it spills automatically — no
Ctrl+Shift+Enter needed in a modern Calc.

## 5. Fiscal years

Every period function after `MONTHSTART` takes an optional
`fiscalYearStartMonth`. With `10` (October), the fiscal year runs
October→September, and — per the spec's rule that "a date in the month
preceding the fiscal start belongs to the prior fiscal year's Q4" —
September dates roll back into the *previous* fiscal year:

```
=QUARTERSTART(A2; 10)
=YEARSTART(A2; 10)
```

| Date | QUARTERSTART (FY=Oct) | YEARSTART (FY=Oct) |
|---|---|---|
| 1945-01-01 | 1945-01-01 | 1944-10-01 |
| 1945-04-01 | 1945-04-01 | 1944-10-01 |
| 1945-09-20 | 1945-07-01 | 1944-10-01 |

1945-09-20 lands in the fiscal year that started 1944-10-01, in its Q4
(1945-07-01 through 1945-09-30) — exactly the "prior year's Q4" case.

## 6. Verifying it yourself

```sh
cd src/python && python3 period_starts_logic_test.py
```

runs the full logic test suite standalone — 49 assertions, no LibreOffice
needed — covering week/fiscal boundaries, Feb 29, empty and invalid cells,
and every column-selector permutation.

To try it live: install the extension, open a new Calc document, and type
any of the formulas from this tutorial into a cell.

> **Tip:** always *type* a formula rather than opening a file that already
> has one saved and expecting a bulk recalculate (Ctrl+Shift+F9) to refresh
> it — see [README.md § Known limitations](README.md#known-limitations) for
> why, and the one-step fix if you hit it.
