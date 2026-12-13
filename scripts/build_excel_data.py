"""Compatibility entry point for the complete Excel report builder.

The former intermediate data-layer builder used research-only row counts.
Use the maintained report builder for the public demo instead.
"""
from build_excel_report import main


if __name__ == "__main__":
    main()
