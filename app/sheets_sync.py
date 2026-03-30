from __future__ import annotations

from dataclasses import dataclass
from logging import Logger
from pathlib import Path
from typing import Optional

import pandas as pd

from app.config import PipelineConfig


@dataclass(slots=True)
class GoogleSheetsResult:
    """Result for Google Sheets synchronization."""

    enabled: bool
    synced: bool
    spreadsheet_url: Optional[str]
    message: str


class GoogleSheetsSync:
    """Optional Google Sheets uploader using a service account."""

    def __init__(self, config: PipelineConfig, logger: Logger) -> None:
        self.config = config
        self.logger = logger

    def run(self, dataframe: pd.DataFrame) -> GoogleSheetsResult:
        """Push the cleaned dataset to Google Sheets when configured."""
        if not self.config.sync_google_sheets:
            return GoogleSheetsResult(
                enabled=False,
                synced=False,
                spreadsheet_url=None,
                message="Google Sheets sync is disabled.",
            )

        credentials_file = self.config.google_service_account_file
        if not credentials_file or not credentials_file.exists():
            return GoogleSheetsResult(
                enabled=True,
                synced=False,
                spreadsheet_url=None,
                message="Service account JSON file not found. Skipped Google Sheets sync.",
            )

        try:
            import gspread
        except ImportError as exc:  # pragma: no cover - optional dependency
            return GoogleSheetsResult(
                enabled=True,
                synced=False,
                spreadsheet_url=None,
                message=f"gspread is not installed. Skipped Google Sheets sync. Details: {exc}",
            )

        try:
            client = gspread.service_account(filename=str(credentials_file))
            spreadsheet = self._open_or_create_spreadsheet(client)
            worksheet = self._open_or_create_worksheet(spreadsheet, self.config.google_worksheet_name)
            worksheet.clear()

            values = [list(dataframe.columns)] + dataframe.fillna("").astype(str).values.tolist()
            worksheet.update(values, "A1")

            if self.config.share_google_sheet_with:
                spreadsheet.share(self.config.share_google_sheet_with, perm_type="user", role="writer")

            self.logger.info("Google Sheets sync completed: %s", spreadsheet.url)
            return GoogleSheetsResult(
                enabled=True,
                synced=True,
                spreadsheet_url=spreadsheet.url,
                message="Google Sheets sync completed successfully.",
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("Google Sheets sync failed: %s", exc)
            return GoogleSheetsResult(
                enabled=True,
                synced=False,
                spreadsheet_url=None,
                message=f"Google Sheets sync failed: {exc}",
            )

    def _open_or_create_spreadsheet(self, client):
        """Open a sheet by title or create one if it does not exist."""
        try:
            return client.open(self.config.google_sheet_name)
        except Exception:  # noqa: BLE001
            spreadsheet = client.create(self.config.google_sheet_name)
            return spreadsheet

    def _open_or_create_worksheet(self, spreadsheet, worksheet_name: str):
        """Open an existing worksheet or create a new one."""
        try:
            return spreadsheet.worksheet(worksheet_name)
        except Exception:  # noqa: BLE001
            first_sheet = spreadsheet.sheet1
            if first_sheet.title == "Sheet1":
                first_sheet.update_title(worksheet_name)
                return first_sheet
            return spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=20)
