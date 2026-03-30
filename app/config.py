from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class PipelineConfig:
    """Central configuration for the data automation pipeline."""

    project_root: Path
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "United States"
    brewery_type: Optional[str] = None
    search_query: Optional[str] = None
    per_page: int = 50
    max_pages: int = 3
    timeout_seconds: int = 20
    offline_mode: bool = False
    sync_google_sheets: bool = False
    google_sheet_name: str = "LeadFlow Public Data Export"
    google_worksheet_name: str = "Cleaned Data"
    google_service_account_file: Optional[Path] = None
    share_google_sheet_with: Optional[str] = None
    output_prefix: Optional[str] = None

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def cleaned_dir(self) -> Path:
        return self.data_dir / "cleaned"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def samples_dir(self) -> Path:
        return self.data_dir / "samples"

    @property
    def logs_dir(self) -> Path:
        return self.project_root / "logs"

    @property
    def credentials_dir(self) -> Path:
        return self.project_root / "credentials"

    @property
    def log_file(self) -> Path:
        return self.logs_dir / "pipeline.log"

    @property
    def effective_output_prefix(self) -> str:
        if self.output_prefix:
            return self.output_prefix

        parts = ["leadflow"]
        if self.city:
            parts.append(self.city.replace(" ", "_").lower())
        if self.state:
            parts.append(self.state.replace(" ", "_").lower())
        return "_".join(parts)

    def ensure_directories(self) -> None:
        """Create required project directories if they are missing."""
        for path in (
            self.raw_dir,
            self.cleaned_dir,
            self.exports_dir,
            self.samples_dir,
            self.logs_dir,
            self.credentials_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
