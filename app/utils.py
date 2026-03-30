from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def timestamp_for_filename() -> str:
    """Return a compact timestamp for filenames."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_json(data: Any, output_path: Path) -> None:
    """Save JSON data with UTF-8 encoding and pretty formatting."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def load_json(input_path: Path) -> Any:
    """Load JSON from disk using UTF-8 encoding."""
    with input_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def normalize_text(value: Any) -> str:
    """Normalize text values and collapse extra whitespace."""
    if value is None:
        return ""
    cleaned = str(value).strip()
    return " ".join(cleaned.split())


def normalize_url(url: Any) -> str:
    """Normalize website URLs for cleaner exports and deduplication."""
    text = normalize_text(url)
    if not text:
        return ""

    if not text.startswith(("http://", "https://")):
        text = f"https://{text}"

    parsed = urlparse(text)
    if not parsed.netloc:
        return ""

    normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
    return normalized


def normalize_phone(phone: Any) -> str:
    """Normalize phone numbers by keeping digits and a leading plus sign."""
    text = normalize_text(phone)
    if not text:
        return ""

    has_plus = text.startswith("+")
    digits = "".join(ch for ch in text if ch.isdigit())
    if not digits:
        return ""

    return f"+{digits}" if has_plus else digits
