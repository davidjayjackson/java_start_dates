#!/bin/sh
# build.sh - builds PeriodStarts.oxt: compiles the IDL type registry with
# the LibreOffice SDK's unoidl-write, runs the pure-Python test suite, and
# zips the Python UNO component + registry + configuration into an .oxt.
# No Ant/Maven, no compiled bytecode step -- Python components ship as
# source and are loaded directly by LibreOffice's bundled interpreter.
#
# Usage:
#   ./build.sh [--office <LibreOffice install dir>] [--sdk <SDK dir>] [--skip-tests]
#
# LibreOffice install dir is the one containing program/soffice
# (e.g. /usr/lib64/libreoffice). Detected via OO_SDK_URE_HOME/URE_HOME,
# or by locating the soffice binary on PATH, if not given explicitly.
#
# SDK dir is the one containing bin/unoidl-write (e.g.
# /usr/lib64/libreoffice/sdk). Detected via OO_SDK_HOME, or as
# <office dir>/sdk, if not given explicitly.
set -eu

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
BUILD_DIR="$SCRIPT_DIR/build"
SKIP_TESTS=0
OFFICE_HOME="${OO_SDK_URE_HOME:-${URE_HOME:-}}"
SDK_HOME="${OO_SDK_HOME:-}"

while [ $# -gt 0 ]; do
    case "$1" in
        --office) OFFICE_HOME="$2"; shift 2 ;;
        --sdk) SDK_HOME="$2"; shift 2 ;;
        --skip-tests) SKIP_TESTS=1; shift ;;
        *) echo "Unknown argument: $1" >&2; exit 1 ;;
    esac
done

# ---- locate LibreOffice install dir ---------------------------------------

if [ -z "$OFFICE_HOME" ]; then
    for candidate in /usr/lib64/libreoffice /usr/lib/libreoffice /opt/libreoffice*; do
        if [ -f "$candidate/program/types.rdb" ]; then
            OFFICE_HOME="$candidate"
            break
        fi
    done
fi
if [ -z "$OFFICE_HOME" ] && command -v soffice >/dev/null 2>&1; then
    SOFFICE_BIN=$(command -v soffice)
    PROGRAM_LINE=$(grep -oE '/[^"]*program/soffice(\.bin)?' "$SOFFICE_BIN" 2>/dev/null | head -1 || true)
    if [ -n "$PROGRAM_LINE" ]; then
        OFFICE_HOME=$(cd "$(dirname "$PROGRAM_LINE")/.." && pwd)
    fi
fi
if [ -z "$OFFICE_HOME" ] || [ ! -f "$OFFICE_HOME/program/types.rdb" ]; then
    echo "ERROR: could not locate a LibreOffice install (looked for program/types.rdb)." >&2
    echo "       pass --office <dir>, or set OO_SDK_URE_HOME / URE_HOME." >&2
    exit 1
fi
echo "Using LibreOffice install: $OFFICE_HOME"

# ---- locate SDK ------------------------------------------------------------

if [ -z "$SDK_HOME" ]; then
    for candidate in "$OFFICE_HOME/sdk" /usr/lib64/libreoffice/sdk /usr/lib/libreoffice/sdk; do
        if [ -x "$candidate/bin/unoidl-write" ]; then
            SDK_HOME="$candidate"
            break
        fi
    done
fi
if [ -z "$SDK_HOME" ] || [ ! -x "$SDK_HOME/bin/unoidl-write" ]; then
    echo "ERROR: could not locate the LibreOffice SDK (looked for bin/unoidl-write)." >&2
    echo "       pass --sdk <dir>, or set OO_SDK_HOME. Install your distro's libreoffice-sdk package." >&2
    exit 1
fi
echo "Using LibreOffice SDK: $SDK_HOME"

UNOIDLWRITE="$SDK_HOME/bin/unoidl-write"
URE_TYPES="$OFFICE_HOME/program/types.rdb"
OFFICE_TYPES="$OFFICE_HOME/program/types/offapi.rdb"

# ---- locate python3 ---------------------------------------------------------

PYTHON3="${PYTHON3:-python3}"
if ! command -v "$PYTHON3" >/dev/null 2>&1; then
    echo "ERROR: python3 not found. Set PYTHON3 to a Python 3 interpreter." >&2
    exit 1
fi
echo "Using python3: $(command -v "$PYTHON3")"

# ---- clean + layout ---------------------------------------------------------

rm -rf "$BUILD_DIR"
GEN_DIR="$BUILD_DIR/gen"
OXT_STAGE="$BUILD_DIR/oxt"
mkdir -p "$GEN_DIR" "$OXT_STAGE"

IDL_FILE="$SCRIPT_DIR/src/idl/org/libreoffice/calc/periodstarts/XPeriodStarts.idl"
COMP_RDB="$GEN_DIR/PeriodStarts.uno.rdb"

# ---- 1. compile IDL -> type registry ---------------------------------------

echo "Compiling IDL..."
"$UNOIDLWRITE" "$URE_TYPES" "$OFFICE_TYPES" "$IDL_FILE" "$COMP_RDB"

# ---- 2. run the test harness ------------------------------------------------

if [ "$SKIP_TESTS" -eq 0 ]; then
    echo "Running period_starts_logic_test.py..."
    ( cd "$SCRIPT_DIR/src/python" && "$PYTHON3" period_starts_logic_test.py )
fi

# ---- 3. assemble the .oxt ---------------------------------------------------

echo "Assembling PeriodStarts.oxt..."
cp "$COMP_RDB" "$OXT_STAGE/PeriodStarts.uno.rdb"
cp "$SCRIPT_DIR/src/python/PeriodStartsAddIn.py" "$OXT_STAGE/"
cp "$SCRIPT_DIR/src/python/period_starts_logic.py" "$OXT_STAGE/"
cp "$SCRIPT_DIR/CalcAddIn.xcu" "$OXT_STAGE/"
cp "$SCRIPT_DIR/description.xml" "$OXT_STAGE/"
cp "$SCRIPT_DIR/description.txt" "$OXT_STAGE/"
mkdir -p "$OXT_STAGE/META-INF" "$OXT_STAGE/assets"
cp "$SCRIPT_DIR/META-INF/manifest.xml" "$OXT_STAGE/META-INF/"
cp "$SCRIPT_DIR/assets/icon.png" "$OXT_STAGE/assets/"

OXT_FILE="$BUILD_DIR/PeriodStarts.oxt"
rm -f "$OXT_FILE"
( cd "$OXT_STAGE" && zip -qr "$OXT_FILE" . )

echo
echo "Built: $OXT_FILE"
echo "Install with:   unopkg add \"$OXT_FILE\""
echo "Reinstall with: unopkg add --force \"$OXT_FILE\""
echo "Remove with:    unopkg remove org.libreoffice.calc.periodstarts"
