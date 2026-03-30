@echo off
REM Run the pipeline against the live public API.
python main.py --city san_diego --state california --output-prefix live_demo
pause
