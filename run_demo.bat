@echo off
REM Run the pipeline using the bundled offline dataset.
python main.py --offline --city san_diego --state california --output-prefix portfolio_demo
pause
