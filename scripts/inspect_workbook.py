# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Inspect workbook formulas, literals and caches at explicit coordinates."""

import argparse
import sys
from pathlib import Path

from openpyxl.worksheet.cell_range import CellRange

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog


def main() -> None:
    """Read the requested sheet or list the workbook's sheet names."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--sheet")
    parser.add_argument("--range", dest="area", type=CellRange)
    parser.add_argument("--view", choices=("formulas", "values", "cached"))
    args = parser.parse_args()
    if args.sheet is None and (args.area is not None or args.view is not None):
        parser.error("--range and --view require --sheet")

    catalog = read_workbook_catalog(
        args.workbook,
        sheet_names=(args.sheet,) if args.sheet is not None else None,
    )
    if args.sheet is None:
        for sheet in catalog.sheets:
            sys.stdout.write(f"{sheet.name}\n")
        return

    view = args.view or "formulas"
    for cell in catalog.sheets[0].cells:
        if args.area is not None and cell.coordinate not in args.area:
            continue
        if view == "formulas" and cell.excel_type != "f":
            continue
        kind, value = (
            (cell.cached_type, cell.cached)
            if view == "cached"
            else (cell.excel_type, cell.value)
        )
        sys.stdout.write(f"{cell.coordinate}\t{kind}\t{value!r}\n")


if __name__ == "__main__":
    main()
