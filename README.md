# Bakery demand forecast and tray orders

Forecasts demand for every outlet, item and day of the four-week holdout and
orders trays (12 buns each). The pipeline reads `data/bakery.db` and writes
`submission.csv` with the columns date, outlet_id, item_id, predicted_demand and trays.

## How to run

1. Put the database at `data/bakery.db`. The `data/` folder is git-ignored, so a fresh clone does not have it.
2. From the top folder of the repository, run: `uv run bash run.sh`

This writes `submission.csv` (33,600 rows). From a fresh clone it took about
77 s on Windows 11 with 28 logical processors, and it needs no GPU.
On Windows, bash comes with Git for Windows:
`uv run "C:\Program Files\Git\bin\bash.exe" run.sh`

## Files

| File | What it is |
| --- | --- |
| `run.sh` | Runs the pipeline (`python -m src.make_submission`) |
| `src/` | Pipeline code: data loading, the demand method and the tray rule |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python packages and version, managed with uv |
| `eda.ipynb` | Read-only investigation of the database (data problems and checks) |
| `report.md` | The report |
| `submission.csv` | The pipeline's output |
| `step*.md`, `step*.csv`, `pass1_eda.ipynb` | Development records, scores and the working notebook behind the report |
