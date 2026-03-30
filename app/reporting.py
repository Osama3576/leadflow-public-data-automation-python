from __future__ import annotations

from typing import Any

import pandas as pd


def build_summary(
    dataframe: pd.DataFrame,
    *,
    source_name: str,
    fallback_used: bool,
    total_input_rows: int,
    duplicate_rows_removed: int,
    csv_path: str,
    excel_path: str,
    cleaned_json_path: str,
    raw_json_path: str,
    google_sheets_message: str,
    google_sheets_url: str | None,
) -> dict[str, Any]:
    """Build a compact summary dictionary for logs and export metadata."""
    unique_cities = int(dataframe["city"].nunique()) if not dataframe.empty else 0
    rows_with_websites = int((dataframe["website"] != "").sum()) if not dataframe.empty else 0
    rows_with_phones = int((dataframe["phone"] != "").sum()) if not dataframe.empty else 0

    return {
        "source_name": source_name,
        "fallback_used": fallback_used,
        "total_input_rows": total_input_rows,
        "cleaned_rows": int(len(dataframe)),
        "duplicate_rows_removed": int(duplicate_rows_removed),
        "unique_cities": unique_cities,
        "rows_with_websites": rows_with_websites,
        "rows_with_phones": rows_with_phones,
        "csv_path": csv_path,
        "excel_path": excel_path,
        "cleaned_json_path": cleaned_json_path,
        "raw_json_path": raw_json_path,
        "google_sheets_message": google_sheets_message,
        "google_sheets_url": google_sheets_url or "",
    }
