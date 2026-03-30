from __future__ import annotations

from dataclasses import dataclass
from logging import Logger
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import PipelineConfig
from app.utils import normalize_phone, normalize_text, normalize_url, save_json, timestamp_for_filename


@dataclass(slots=True)
class CleanResult:
    """Container for cleaned dataframe and cleanup metrics."""

    dataframe: pd.DataFrame
    cleaned_json_path: Path
    total_input_rows: int
    cleaned_rows: int
    duplicate_rows_removed: int


class PublicBusinessDataCleaner:
    """Clean, normalize, and deduplicate scraped business-style records."""

    OUTPUT_COLUMNS = [
        "record_id",
        "business_name",
        "business_type",
        "city",
        "state",
        "country",
        "postal_code",
        "full_address",
        "website",
        "phone",
        "email",
        "source_name",
        "source_url",
        "latitude",
        "longitude",
        "notes",
    ]

    def __init__(self, config: PipelineConfig, logger: Logger) -> None:
        self.config = config
        self.logger = logger

    def run(self, records: list[dict[str, Any]], source_name: str) -> CleanResult:
        """Transform raw records into a portfolio-ready dataset."""
        total_input_rows = len(records)
        normalized_rows = [self._normalize_record(record, source_name) for record in records]
        dataframe = pd.DataFrame(normalized_rows, columns=self.OUTPUT_COLUMNS)

        dataframe = self._remove_empty_rows(dataframe)
        rows_before_deduplication = len(dataframe)
        dataframe = self._deduplicate(dataframe)
        duplicate_rows_removed = rows_before_deduplication - len(dataframe)
        dataframe = dataframe.sort_values(by=["city", "business_name"], kind="stable").reset_index(drop=True)

        cleaned_json_path = self.config.cleaned_dir / (
            f"{self.config.effective_output_prefix}_cleaned_{timestamp_for_filename()}.json"
        )
        save_json(dataframe.to_dict(orient="records"), cleaned_json_path)
        self.logger.info("Saved %s cleaned rows to %s", len(dataframe), cleaned_json_path)

        return CleanResult(
            dataframe=dataframe,
            cleaned_json_path=cleaned_json_path,
            total_input_rows=total_input_rows,
            cleaned_rows=len(dataframe),
            duplicate_rows_removed=duplicate_rows_removed,
        )

    def _normalize_record(self, record: dict[str, Any], source_name: str) -> dict[str, Any]:
        """Normalize a single record into the project output schema."""
        address_parts = [
            normalize_text(record.get("address_1")),
            normalize_text(record.get("address_2")),
            normalize_text(record.get("address_3")),
        ]
        full_address = ", ".join(part for part in address_parts if part)

        city = normalize_text(record.get("city"))
        state = normalize_text(record.get("state_province") or record.get("state"))
        country = normalize_text(record.get("country"))
        postal_code = normalize_text(record.get("postal_code"))
        business_name = normalize_text(record.get("name"))
        website = normalize_url(record.get("website_url"))
        phone = normalize_phone(record.get("phone"))

        notes = []
        if not website:
            notes.append("Website missing")
        if not phone:
            notes.append("Phone missing")
        if not full_address:
            notes.append("Address missing")

        return {
            "record_id": normalize_text(record.get("id")),
            "business_name": business_name,
            "business_type": normalize_text(record.get("brewery_type")),
            "city": city,
            "state": state,
            "country": country,
            "postal_code": postal_code,
            "full_address": full_address,
            "website": website,
            "phone": phone,
            "email": "",
            "source_name": source_name,
            "source_url": website,
            "latitude": normalize_text(record.get("latitude")),
            "longitude": normalize_text(record.get("longitude")),
            "notes": "; ".join(notes),
        }

    def _remove_empty_rows(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Drop rows that do not have enough usable identifying data."""
        filtered = dataframe[
            (dataframe["business_name"] != "")
            & (
                (dataframe["website"] != "")
                | (dataframe["phone"] != "")
                | (dataframe["full_address"] != "")
            )
        ].copy()
        return filtered

    def _deduplicate(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicates using stable business identity keys."""
        dataframe = dataframe.copy()
        dataframe["_dedupe_key"] = (
            dataframe["business_name"].str.lower().fillna("")
            + "|"
            + dataframe["city"].str.lower().fillna("")
            + "|"
            + dataframe["website"].str.lower().fillna("")
            + "|"
            + dataframe["phone"].str.lower().fillna("")
        )
        dataframe = dataframe.drop_duplicates(subset=["_dedupe_key"], keep="first")
        return dataframe.drop(columns=["_dedupe_key"])
