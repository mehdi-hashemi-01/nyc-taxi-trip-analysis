# NYC Taxi Trip Analysis — Running steps 02–10

These scripts match the existing repository layout. Copy the contents of this
archive into the repository root. Importantly, keep your existing step 01,
README, requirements.txt and .gitignore. None of those files are in the archive.

## Layout

```text
nyc-taxi-trip-analysis/
├── assets/                 # Eight generated PNG charts
├── data/
│   ├── train.csv           # Or raw/train.csv
│   └── processed/          # Created automatically; row-level intermediates
├── docs/
│   └── analysis_pipeline.md
├── reports/                # Aggregate CSV tables and final_report.md
├── scripts/
│   ├── 01_*.py             # Your existing first script
│   ├── 02_check_data_quality.py
│   ├── 03_prepare_trips.py
│   ├── 04_build_time_features.py
│   ├── 05_analyze_observed_demand.py
│   ├── 06_summarize_durations.py
│   ├── 07_investigate_outliers.py
│   ├── 08_explore_trip_relationships.py
│   ├── 09_plot_operations_patterns.py
│   ├── 10_generate_report.py
│   ├── settings.py
│   └── utils.py
├── .gitignore
├── README.md
└── requirements.txt
```

Place Kaggle's training file at `data/train.csv`, or `data/raw/train.csv`.
When both exist, the first is preferred. Use train.csv rather than test.csv.
No dataset is redistributed with this archive.

## Dependencies

Install or add the following packages to your existing requirements.txt if missing:

```text
pandas>=2.0,<3
numpy>=1.24,<3
matplotlib>=3.7,<4
seaborn>=0.13,<1
scipy>=1.10,<2
```

Run scripts 02–10 in numeric order from PyCharm. Alternatively, run e.g.:

```bash
python scripts/02_check_data_quality.py
```

All paths are resolved relative to the project root from `scripts/settings.py`,
so the IDE working directory does not matter. Intermediate data and output
folders are created automatically.

## Output locations

| Step | Small summary tables / reports | Large or row-level data |
| --- | --- | --- |
| 02 | reports/02_quality_summary.csv, 02_quality_overview.csv | data/processed/02_flagged_rows.csv.gz |
| 03 | reports/03_preparation_summary.csv, 03_exclusion_reasons.csv | data/processed/03_clean_trips.csv.gz, 03_excluded_trips.csv.gz |
| 04 | reports/04_time_feature_summary.csv | data/processed/04_time_features.csv.gz |
| 05 | reports/05_daily_demand.csv and hourly, weekday, coverage tables | |
| 06 | reports/06_duration_overall.csv and grouped tables | |
| 07 | reports/07_outlier_thresholds.csv, 07_duration_sensitivity.csv | data/processed/07_outlier_trips.csv.gz |
| 08 | reports/08_correlations.csv, 08_passenger_groups.csv, 08_distance_summary.csv | data/processed/08_relationship_plot_sample.csv |
| 09 | assets/09_*.png (8 charts) | |
| 10 | reports/final_report.md, managed results section of README.md | |

Step 10 preserves the rest of the existing README. It writes or updates only
the section between `<!-- ANALYSIS_RESULTS_START -->` and
`<!-- ANALYSIS_RESULTS_END -->`, or appends that section if it is not present.

## Git

Add the following patterns to your existing .gitignore if they are not already
covered, so original and processed row-level data are not committed:

```gitignore
data/train.csv
data/raw/
data/processed/
__pycache__/
.idea/
.venv/
```

The small aggregate tables, plots, and final report can be version-controlled.
