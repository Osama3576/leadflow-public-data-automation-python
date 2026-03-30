from __future__ import annotations

from dataclasses import dataclass
from logging import Logger
from pathlib import Path

import json

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from app.config import PipelineConfig
from app.utils import timestamp_for_filename


@dataclass(slots=True)
class ExportResult:
    """Container for local export file paths."""

    csv_path: Path
    excel_path: Path
    summary_path: Path


class DatasetExporter:
    """Export cleaned data to CSV, Excel, and a JSON summary file."""

    def __init__(self, config: PipelineConfig, logger: Logger) -> None:
        self.config = config
        self.logger = logger

    def build_base_name(self, prefix: str | None = None) -> str:
        """Build a timestamped base name for export files."""
        timestamp = timestamp_for_filename()
        safe_prefix = prefix or self.config.effective_output_prefix
        return f"{safe_prefix}_{timestamp}"

    def run(self, dataframe: pd.DataFrame, summary: dict, *, base_name: str | None = None) -> ExportResult:
        """Write all local output artifacts to the exports folder."""
        resolved_base_name = base_name or self.build_base_name()

        csv_path = self.config.exports_dir / f"{resolved_base_name}.csv"
        excel_path = self.config.exports_dir / f"{resolved_base_name}.xlsx"
        summary_path = self.config.exports_dir / f"{resolved_base_name}_summary.json"

        dataframe.to_csv(csv_path, index=False, encoding="utf-8-sig")
        dataframe.to_excel(excel_path, index=False)
        self._format_excel(excel_path)

        with summary_path.open("w", encoding="utf-8") as file:
            json.dump(summary, file, ensure_ascii=False, indent=2)

        self.logger.info("CSV exported to %s", csv_path)
        self.logger.info("Excel exported to %s", excel_path)
        self.logger.info("Summary exported to %s", summary_path)

        return ExportResult(csv_path=csv_path, excel_path=excel_path, summary_path=summary_path)

    def _format_excel(self, excel_path: Path) -> None:
        """Apply simple formatting to make the Excel export presentation-ready."""
        workbook = load_workbook(excel_path)
        worksheet = workbook.active
        worksheet.title = "Cleaned Data"
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        header_fill = PatternFill(fill_type="solid", fgColor="1F4E78")
        header_font = Font(color="FFFFFF", bold=True)

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font

        for column_cells in worksheet.columns:
            max_length = 0
            column_letter = get_column_letter(column_cells[0].column)
            for cell in column_cells:
                value_length = len(str(cell.value)) if cell.value is not None else 0
                max_length = max(max_length, value_length)
            worksheet.column_dimensions[column_letter].width = min(max(max_length + 2, 14), 42)

        workbook.save(excel_path)
