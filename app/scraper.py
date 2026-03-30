from __future__ import annotations

from dataclasses import dataclass
from logging import Logger
from pathlib import Path
from typing import Any

import requests

from app.config import PipelineConfig
from app.utils import load_json, save_json, timestamp_for_filename


@dataclass(slots=True)
class ScrapeResult:
    """Container for raw records and metadata about the scrape source."""

    records: list[dict[str, Any]]
    raw_output_path: Path
    source_label: str
    was_fallback_used: bool


class PublicBusinessDataScraper:
    """Fetch public business-style data from Open Brewery DB with offline fallback."""

    BASE_URL = "https://api.openbrewerydb.org/v1/breweries"

    def __init__(self, config: PipelineConfig, logger: Logger) -> None:
        self.config = config
        self.logger = logger

    def run(self) -> ScrapeResult:
        """Run the live scrape or fallback to bundled sample data."""
        timestamp = timestamp_for_filename()
        raw_output_path = self.config.raw_dir / f"{self.config.effective_output_prefix}_raw_{timestamp}.json"

        if self.config.offline_mode:
            self.logger.info("Offline mode enabled. Loading bundled sample dataset.")
            records = self._load_sample_records()
            save_json(records, raw_output_path)
            return ScrapeResult(records, raw_output_path, "Bundled sample dataset", True)

        try:
            records = self._fetch_live_records()
            if not records:
                raise ValueError("Live source returned zero records.")

            save_json(records, raw_output_path)
            self.logger.info("Saved %s raw records to %s", len(records), raw_output_path)
            return ScrapeResult(records, raw_output_path, "Open Brewery DB API", False)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("Live scrape failed: %s", exc)
            self.logger.info("Using bundled sample dataset as a safe fallback.")
            records = self._load_sample_records()
            save_json(records, raw_output_path)
            return ScrapeResult(records, raw_output_path, "Bundled sample dataset", True)

    def _fetch_live_records(self) -> list[dict[str, Any]]:
        """Fetch records from the public API with pagination support."""
        session = requests.Session()
        all_records: list[dict[str, Any]] = []

        for page in range(1, self.config.max_pages + 1):
            params = self._build_query_params(page)
            self.logger.info("Fetching page %s with params: %s", page, params)
            response = session.get(self.BASE_URL, params=params, timeout=self.config.timeout_seconds)
            response.raise_for_status()
            page_records = response.json()

            if not isinstance(page_records, list):
                raise TypeError("Unexpected API response format. Expected a list of records.")

            if not page_records:
                self.logger.info("Stopping pagination because page %s returned no rows.", page)
                break

            all_records.extend(page_records)

            if len(page_records) < self.config.per_page:
                self.logger.info("Stopping pagination because page %s returned less than per_page rows.", page)
                break

        return all_records

    def _build_query_params(self, page: int) -> dict[str, Any]:
        """Build query parameters for the Open Brewery DB endpoint."""
        params: dict[str, Any] = {
            "page": page,
            "per_page": min(max(self.config.per_page, 1), 200),
        }

        if self.config.city:
            params["by_city"] = self.config.city
        if self.config.state:
            params["by_state"] = self.config.state
        if self.config.country:
            params["by_country"] = self.config.country
        if self.config.brewery_type:
            params["by_type"] = self.config.brewery_type
        if self.config.search_query:
            params["by_name"] = self.config.search_query

        return params

    def _load_sample_records(self) -> list[dict[str, Any]]:
        """Load bundled sample data for offline or fallback runs."""
        sample_file = self.config.samples_dir / "demo_public_business_data.json"
        records = load_json(sample_file)
        if not isinstance(records, list):
            raise TypeError("Sample dataset is invalid. Expected a list of records.")
        self.logger.info("Loaded %s sample records from %s", len(records), sample_file)
        return records
