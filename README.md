# LeadFlow Public Data Automation

A complete Python portfolio project that fetches public business-style data, cleans it, removes duplicates, exports it to CSV and Excel, and optionally syncs the final dataset to Google Sheets.

This project is designed to look and behave like a real client deliverable rather than a simple demo script.

## What this project does

- Fetches public business-style directory data from a live API
- Supports city/state filters and pagination
- Falls back to a bundled sample dataset if the live request fails
- Cleans and standardizes names, websites, phones, and addresses
- Removes duplicates
- Exports polished CSV and Excel files
- Saves raw and cleaned JSON snapshots
- Optionally uploads the final data to Google Sheets
- Writes a pipeline log for easy debugging

## Live public source used

The live adapter in this portfolio project uses **Open Brewery DB** as a stable public business-style dataset. Their official docs show the `/v1/breweries` endpoint and support filters such as `by_city`, `by_state`, plus pagination through `page` and `per_page`. citeturn661819search2turn371754view0

## Google Sheets sync

The optional Google Sheets uploader uses `gspread` with a **service account**. The official gspread docs describe `gspread.service_account()` and note that service accounts need access to the spreadsheet, and newly created sheets are visible to that service account unless shared. citeturn661819search1turn661819search7turn661819search11

## Project structure

```text
leadflow_public_data_automation_project/
├── app/
│   ├── cleaner.py
│   ├── config.py
│   ├── exporter.py
│   ├── logger.py
│   ├── reporting.py
│   ├── scraper.py
│   ├── sheets_sync.py
│   └── utils.py
├── credentials/
│   └── README.txt
├── data/
│   ├── cleaned/
│   ├── exports/
│   ├── raw/
│   └── samples/
│       └── demo_public_business_data.json
├── logs/
├── main.py
├── requirements.txt
├── run_demo.bat
└── run_live.bat
```

## Setup

### 1) Create and activate a virtual environment

#### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

#### macOS / Linux

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2) Install dependencies

```bash
pip install -r requirements.txt
```

## Run the project

### Offline demo mode

This is the safest mode for portfolio screenshots and local testing.

```bash
python main.py --offline --city san_diego --state california --output-prefix portfolio_demo
```

### Live mode

```bash
python main.py --city san_diego --state california --output-prefix live_demo
```

### Live mode with a different location

```bash
python main.py --city austin --state texas --output-prefix texas_businesses
```

### Sync to Google Sheets

1. Put your service account file inside `credentials/google-service-account.json`
2. Install dependencies from `requirements.txt`
3. Run:

```bash
python main.py --sync-sheets --sheet-name "LeadFlow Public Data Export" --worksheet-name "Cleaned Data"
```

### Sync to Google Sheets and share it with your own email

```bash
python main.py --sync-sheets --share-email your-email@example.com
```

## Output files

After each run, the project creates:

- `data/raw/...json` - raw API or sample snapshot
- `data/cleaned/...json` - cleaned normalized rows
- `data/exports/...csv` - final CSV delivery
- `data/exports/...xlsx` - final Excel delivery
- `data/exports/..._summary.json` - run summary
- `logs/pipeline.log` - execution log



## Notes

- The bundled sample dataset makes the project runnable even without internet access.
- Google Sheets sync is optional and gracefully skipped if credentials are missing.
