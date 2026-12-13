
"""
Project: Trading Risk Monitoring & Limit Management System
Module: Excel Data Layer Builder

Imports SQL-generated CSV files into an Excel workbook.
Risk calculations remain in PostgreSQL.
"""

from pathlib import Path

import pandas as pd

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter


ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data" / "processed"
OUTPUT_DIR = ROOT_DIR / "excel"
OUTPUT_FILE = OUTPUT_DIR / "Daily_Risk_Report.xlsx"


DATASETS = [
    ("firm_report.csv", "Data_Firm", "tblFirm", 229),
    ("desk_report.csv", "Data_Desk", "tblDesk", 916),
    ("limit_monitoring.csv", "Data_Limits", "tblLimits", 10305),
    ("breach_events.csv", "Data_Breaches", "tblBreaches", 91),
    ("single_name_risk.csv", "Data_Positions", "tblPositions", 6870),
    ("sector_risk.csv", "Data_Sectors", "tblSectors", 1374),
    ("asset_class_exposure.csv", "Data_Assets", "tblAssets", 687),
]


REPORT_SHEETS = [
    "Dashboard",
    "Desk Risk",
    "Limit Monitor",
    "Breach Register",
    "Concentration",
    "Historical Trend",
]


def import_dataset(wb, filename, sheet_name, table_name, expected_rows):

    df = pd.read_csv(
        DATA_DIR / filename,
        dtype={"breach_event_id": str}
    )

    if len(df) != expected_rows:
        raise ValueError(
            f"Unexpected row count: {filename}"
        )

    # Convert date columns to Excel-compatible dates.

    date_columns = [
        col for col in df.columns
        if col.endswith("_date")
        or col in ("effective_from", "effective_to")
    ]

    for col in date_columns:

        df[col] = pd.to_datetime(
            df[col],
            errors="raise"
        )

    ws = wb.create_sheet(sheet_name)

    # Write column headers.

    ws.append(list(df.columns))

    # Write data without converting missing values to zero.

    for row in df.itertuples(index=False, name=None):

        values = [
            None if pd.isna(value) else value
            for value in row
        ]

        ws.append(values)

    # Create an Excel structured table.

    last_column = get_column_letter(ws.max_column)

    table = Table(
        displayName=table_name,
        ref=f"A1:{last_column}{ws.max_row}"
    )

    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )

    ws.add_table(table)

    # Freeze header row.

    ws.freeze_panes = "A2"

    ws.sheet_view.showGridLines = False

    ws.sheet_properties.tabColor = "8497B0"

    # Apply column-specific formatting.

    for index, column_name in enumerate(df.columns, start=1):

        column_letter = get_column_letter(index)

        width = max(
            15,
            min(len(column_name) + 4, 34)
        )

        ws.column_dimensions[column_letter].width = width

        for cell in ws[column_letter][1:]:

            if cell.value is None:
                continue

            if column_name in date_columns:

                cell.number_format = "yyyy-mm-dd"

            elif column_name.endswith("_pct"):

                # SQL percentages are already multiplied by 100.
                # Display a literal percentage symbol.

                cell.number_format = '0.00"%"'

            elif column_name == "hhi":

                cell.number_format = "0.000000"

            elif column_name == "close_price":

                cell.number_format = "#,##0.000000"

            elif isinstance(cell.value, float):

                cell.number_format = "#,##0.00"

    print(
        f"{sheet_name}: "
        f"{len(df):,} rows imported"
    )


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Protect manually created Excel reports.

    if OUTPUT_FILE.exists():

        raise FileExistsError(
            f"Workbook already exists: {OUTPUT_FILE}. "
            "Back up the existing workbook before rebuilding."
        )

    wb = Workbook()

    wb.remove(wb.active)

    # Create empty reporting sheets.

    for sheet_name in REPORT_SHEETS:

        ws = wb.create_sheet(sheet_name)

        ws.sheet_view.showGridLines = False
        ws.sheet_properties.tabColor = "17365D"

        ws["A1"] = sheet_name

        ws["A1"].font = Font(
            name="Arial",
            size=18,
            bold=True,
            color="FFFFFF"
        )

        ws["A1"].fill = PatternFill(
            fill_type="solid",
            fgColor="17365D"
        )

        ws["A1"].alignment = Alignment(
            vertical="center"
        )

        ws.row_dimensions[1].height = 32
        ws.column_dimensions["A"].width = 30

    # Import all SQL-generated datasets.

    for dataset in DATASETS:

        import_dataset(wb, *dataset)

    wb.active = 0

    wb.save(OUTPUT_FILE)

    print("\n" + "=" * 50)
    print("EXCEL DATA LAYER BUILD COMPLETE")
    print("=" * 50)

    print(f"Report sheets: {len(REPORT_SHEETS)}")
    print(f"Data sheets: {len(DATASETS)}")
    print(f"Total sheets: {len(wb.worksheets)}")

    print(
        f"Total data rows: "
        f"{sum(item[3] for item in DATASETS):,}"
    )

    print(f"\nSaved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
