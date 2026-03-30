from __future__ import annotations

import argparse
from pathlib import Path

from app.cleaner import PublicBusinessDataCleaner
from app.config import PipelineConfig
from app.exporter import DatasetExporter
from app.logger import setup_logger
from app.reporting import build_summary
from app.scraper import PublicBusinessDataScraper
from app.sheets_sync import GoogleSheetsSync


def parse_args() -> argparse.Namespace:
    """Parse command line arguments for the pipeline."""
    parser = argparse.ArgumentParser(
        description="LeadFlow public business data scraper, cleaner, and exporter.",
    )
    parser.add_argument("--city", default="san_diego", help="Filter by city, for example san_diego")
    parser.add_argument("--state", default="california", help="Filter by full state name")
    parser.add_argument("--country", default="United States", help="Filter by country")
    parser.add_argument("--type", dest="brewery_type", default=None, help="Optional brewery type filter")
    parser.add_argument("--query", dest="search_query", default=None, help="Optional name search filter")
    parser.add_argument("--per-page", type=int, default=50, help="Rows per page. Max 200 for live API.")
    parser.add_argument("--max-pages", type=int, default=3, help="Maximum number of pages to fetch")
    parser.add_argument("--timeout", type=int, default=20, help="HTTP timeout in seconds")
    parser.add_argument("--offline", action="store_true", help="Use bundled sample data only")
    parser.add_argument("--sync-sheets", action="store_true", help="Enable Google Sheets sync")
    parser.add_argument(
        "--service-account-file",
        default="credentials/google-service-account.json",
        help="Path to the Google service account JSON file",
    )
    parser.add_argument(
        "--sheet-name",
        default="LeadFlow Public Data Export",
        help="Google spreadsheet title",
    )
    parser.add_argument(
        "--worksheet-name",
        default="Cleaned Data",
        help="Google worksheet title",
    )
    parser.add_argument(
        "--share-email",
        default=None,
        help="Optional email to share the created Google Sheet with",
    )
    parser.add_argument(
        "--output-prefix",
        default=None,
        help="Optional custom filename prefix for exports",
    )
    return parser.parse_args()


def main() -> None:
    """Run the full pipeline from scrape to export."""
    args = parse_args()
    project_root = Path(__file__).resolve().parent

    config = PipelineConfig(
        project_root=project_root,
        city=args.city,
        state=args.state,
        country=args.country,
        brewery_type=args.brewery_type,
        search_query=args.search_query,
        per_page=args.per_page,
        max_pages=args.max_pages,
        timeout_seconds=args.timeout,
        offline_mode=args.offline,
        sync_google_sheets=args.sync_sheets,
        google_sheet_name=args.sheet_name,
        google_worksheet_name=args.worksheet_name,
        google_service_account_file=(project_root / args.service_account_file).resolve(),
        share_google_sheet_with=args.share_email,
        output_prefix=args.output_prefix,
    )
    config.ensure_directories()

    logger = setup_logger(config.log_file)
    logger.info("Starting LeadFlow pipeline")

    scraper = PublicBusinessDataScraper(config, logger)
    scrape_result = scraper.run()

    cleaner = PublicBusinessDataCleaner(config, logger)
    clean_result = cleaner.run(scrape_result.records, scrape_result.source_label)

    sheets_sync = GoogleSheetsSync(config, logger)
    sheets_result = sheets_sync.run(clean_result.dataframe)

    exporter = DatasetExporter(config, logger)
    timestamp_base = config.effective_output_prefix

    # Export once with final file paths included in the summary.
    export_preview_base = exporter.build_base_name(timestamp_base)
    preview_csv_path = config.exports_dir / f"{export_preview_base}.csv"
    preview_excel_path = config.exports_dir / f"{export_preview_base}.xlsx"

    final_summary = build_summary(
        clean_result.dataframe,
        source_name=scrape_result.source_label,
        fallback_used=scrape_result.was_fallback_used,
        total_input_rows=clean_result.total_input_rows,
        duplicate_rows_removed=clean_result.duplicate_rows_removed,
        csv_path=str(preview_csv_path),
        excel_path=str(preview_excel_path),
        cleaned_json_path=str(clean_result.cleaned_json_path),
        raw_json_path=str(scrape_result.raw_output_path),
        google_sheets_message=sheets_result.message,
        google_sheets_url=sheets_result.spreadsheet_url,
    )

    export_result = exporter.run(clean_result.dataframe, final_summary, base_name=export_preview_base)

    print("\nLeadFlow pipeline completed successfully.")
    print(f"Source: {scrape_result.source_label}")
    print(f"Fallback used: {scrape_result.was_fallback_used}")
    print(f"Cleaned rows: {clean_result.cleaned_rows}")
    print(f"Duplicates removed: {clean_result.duplicate_rows_removed}")
    print(f"CSV: {export_result.csv_path}")
    print(f"Excel: {export_result.excel_path}")
    print(f"Summary: {export_result.summary_path}")
    print(f"Google Sheets: {sheets_result.message}")


if __name__ == "__main__":
    main()
