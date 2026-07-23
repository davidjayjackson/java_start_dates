<p align="center">
  <img src="assets/banner.png" alt="PeriodStarts — Week · Month · Quarter · Year start dates for LibreOffice Calc" width="100%">
</p>

# PeriodStarts — LibreOffice Calc Add-In

A UNO Calc Add-In, written in pure Python, that computes period start dates
(week, month, quarter, year — including fiscal-year offsets) from a column
of input dates. Zero third-party dependencies (stdlib only), MIT licensed,
cross-platform (Linux, Windows) — anywhere LibreOffice's bundled Python runs.

Built with [Claude Code](https://claude.com/claude-code).

See [TUTORIAL.md](TUTORIAL.md) for a walkthrough with a real sample dataset
and screenshots.

## Functions

| Function | Signature | Returns |
|---|---|---|
| `PERIODSTARTS` | `PERIODSTARTS(dates; [columns]; [weekStart]; [fiscalYearStartMonth]; [includeHeaders])` | 2-D array of date serials, one column per selected period |
| `WEEKSTART` | `WEEKSTART(date; [weekStart])` | Date serial |
| `MONTHSTART` | `MONTHSTART(date)` | Date serial |
| `QUARTERSTART` | `QUARTERSTART(date; [fiscalYearStartMonth])` | Date serial |
| `YEARSTART` | `YEARSTART(date; [fiscalYearStartMonth])` | Date serial |

Parameters:

| Param | Type | Default | Description |
|---|---|---|---|
| `dates` | range | — | Column of date serials, date-formatted cells, or `yyyy-MM-dd` / `M/d/yyyy` strings |
| `columns` | string | `"W,M,Q,Y"` | Comma/space-separated tokens: `W`/`WEEK`, `M`/`MONTH`, `Q`/`QUARTER`, `Y`/`YEAR` (case-insensitive), in the order you want them returned |
| `weekStart` | integer | `2` | Day the week begins: `1` = Sunday, `2` = Monday, up to `7` = Saturday |
| `fiscalYearStartMonth` | integer | `1` | `1`-`12`; affects `QUARTERSTART`/`YEARSTART` (and the `Q`/`Y` columns of `PERIODSTARTS`) |
| `includeHeaders` | boolean | `FALSE` | `PERIODSTARTS` only — prepend a label row ("Week Start", "Month Start", ...) |

Every returned value is a full date serial for a specific calendar day, not a
label: week → the actual date of that week's start day; month → the 1st of
the month; quarter → the 1st of the quarter's first month; year → the 1st of
January, or of the fiscal start month. **Format the output cells as dates**
to read them as dates rather than raw numbers.

Empty or unparseable input cells produce an empty output cell (`""`), never
an error. Structurally invalid arguments — an unrecognized `columns` token,
or `weekStart`/`fiscalYearStartMonth` out of range — produce a descriptive
error string in the cell (e.g. `"WEEKSTART error: weekStart must be between
1 and 7, was: 9"`) rather than crashing the whole formula.

### Fiscal logic

- `MONTHSTART` is always the 1st of the calendar month.
- `QUARTERSTART` with `fiscalYearStartMonth = m`: quarters begin at months
  `m, m+3, m+6, m+9` (mod 12). A date in the month before `m` belongs to the
  *prior* fiscal year's Q4.
- `YEARSTART` with `fiscalYearStartMonth = m`: if the date's month ≥ `m`, the
  year starts `m`/1 of the same calendar year; otherwise `m`/1 of the prior
  calendar year.
- `WEEKSTART` rolls back to the most recent occurrence of the `weekStart`
  day, inclusive — a date already on that day returns itself.

## Examples

```
=PERIODSTARTS(A2:A366)                    -> 4 columns: week, month, quarter, year
=PERIODSTARTS(A2:A366; "Q,Y")             -> 2 columns: quarter, year
=PERIODSTARTS(A2:A366; "W"; 1)            -> 1 column, weeks starting Sunday
=PERIODSTARTS(A2:A366; "Y,Q"; 2; 10)      -> fiscal year starting October
=PERIODSTARTS(A2:A100; "M,Q"; ; ; TRUE()) -> 2 columns + a header row, spilling
                                              into B2:C101 with "Month Start"
                                              and "Quarter Start" in row 1
=MONTHSTART(A2)                           -> single date serial
```

`PERIODSTARTS` is an array function: select a range as wide as `columns` has
tokens and as tall as the input range (plus one row if `includeHeaders` is
`TRUE()`), type the formula, and confirm with Ctrl+Shift+Enter (or let modern
Calc auto-spill).

**Always type formulas directly** rather than relying on a spreadsheet's
pre-saved/cached formula results and a bulk recalculate — see
[Known limitations](#known-limitations) below.

## Building

Requires Python 3 (LibreOffice's bundled interpreter is used at runtime; a
system `python3` is only needed to run the build/tests) and a LibreOffice
install with its SDK's `unoidl-write` tool available — install your
distro's `libreoffice-sdk` / `libreoffice-dev` package if
`bin/unoidl-write` isn't already present under `<office>/sdk`.

```sh
./build.sh                                    # auto-detects office + SDK
./build.sh --office /path/to/libreoffice --sdk /path/to/sdk
./build.sh --skip-tests                       # skip the test run
```

This compiles `src/idl/.../XPeriodStarts.idl` with `unoidl-write` into a
UNO type registry (`PeriodStarts.uno.rdb`), runs
`period_starts_logic_test.py`, and zips the Python source + registry +
configuration into `build/PeriodStarts.oxt`. No compiled bytecode step —
Python UNO components ship as source and are loaded directly by
LibreOffice's bundled interpreter (PyUNO).

Note on `XPeriodStarts.idl`: even though the Python component is loaded
directly from source with no generated stub class, the interface still has
to be compiled into a UNO type registry — cross-language (Python ↔ Calc's
C++ core) argument marshalling needs that type information, so hand-waving
the IDL step isn't an option.

## Installing

```sh
unopkg add build/PeriodStarts.oxt            # per-user install
unopkg add --force build/PeriodStarts.oxt    # reinstall over an existing copy
unopkg remove org.libreoffice.calc.periodstarts
```

Restart Calc (or any open documents) after installing so the new functions
are picked up.

## Testing

`src/python/period_starts_logic_test.py` is a framework-free, assertion-based
harness covering week starts across year boundaries, Feb 29, fiscal-year
offsets (including the "date in the month before `m` belongs to the prior
year's Q4" case), all column-selector token permutations, and empty/invalid
cells. `src/python/period_starts_logic.py` (the module it tests) has no
`uno`/`unohelper` imports, so it runs standalone with a plain interpreter —
no LibreOffice needed:

```sh
cd src/python && python3 period_starts_logic_test.py
```

`build.sh` runs it automatically unless `--skip-tests` is given.

## The NullDate assumption

LibreOffice lets a document override its "null date" (spreadsheet day 0) —
the default is `1899-12-30`. A fully general add-in would read the calling
document's `NullDate` from its `NumberFormatsSupplier`. Classic UNO Calc
Add-In calls, however, are stateless: `WEEKSTART()` and friends are never
handed a reference to the calling document or sheet, so there is no reliable
document to look that setting up on. This add-in therefore always serializes
against the documented default, `1899-12-30`. If you work with documents
that have a non-default null date, the returned serials will be offset by
the difference between that document's null date and `1899-12-30`.

## Why Python, not Java

The original design target for this add-in was a Java 8 UNO component (see
git history for that implementation — it's fully written, unit-tested, and
correctly registered). In the sandboxed environment this project was
developed and tested in, however, live testing surfaced a reproducible
failure calling *any* Java-based Calc Add-In: even LibreOffice's own,
unmodified SDK example add-in hit the identical error there. Four
pre-existing, actively-used Python-based Calc add-ins on that same system
worked fine, so the add-in was ported to Python to get a version that's
actually verifiable end-to-end in that environment. If you're building on a
normal desktop LibreOffice install, the Java version very likely works fine
too — this is believed to be an artifact of that specific sandbox, not a
general LibreOffice limitation.

## Known limitations

- **Bulk-recalculating a file full of pre-existing formulas is unreliable
  in some environments.** A freshly *typed* formula always calculates
  correctly and immediately. A formula that was already saved in a file
  (e.g. this repo's example workbook) can appear stuck at a stale/placeholder
  value, or even `#NAME?`, after opening the file or pressing
  Ctrl+Shift+F9 — this was observed to be specific to *bulk* recalculation
  of many pre-existing add-in formulas at once (hundreds of rows), likely a
  threading interaction between LibreOffice's batch recalculation and the
  Python interpreter, not a defect in the formulas themselves. If you hit
  this: select the affected cell(s) and press F2 then Enter (or delete and
  retype the formula) to force a fresh, individual calculation.

## License

MIT — see [LICENSE](LICENSE).
