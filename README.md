# Swiss public transport delays

**Group 34 · Colin Horat, Nils Fleisch and Dejan Rajkovic**

[Public repository](https://github.com/fleisnil/data-analytics-project) · [Executed final notebook](notebooks/01_Final_Analysis.ipynb) · [AI usage](docs/ai_usage.md)

[Analysis report and 20 charts](docs/group_34/results/analysis_summary.md) · [Presentation PDF](docs/group_34/presentation_group_34.pdf) · [Recording guide](docs/group_34/Recording_guide_group_34.md) · [VS Code slides](docs/group_34/VS_Code/01_Presentation.ipynb)

Open [Group_34.code-workspace](docs/group_34/Group_34.code-workspace) in VS Code after cloning. The published tables, plots, predictions and cluster assignments in [the frozen results](docs/group_34/results/) stay unchanged when you run a fresh analysis in `results/`. The archived manifest records the original run, including local databases and fitted models that you can rebuild using the instructions below.

Which operational, temporal and weather factors are associated with estimated departure delays, and how do patterns differ across eight Swiss hubs, transport modes and times of day?

## Findings from the 17 December 2026 freeze

Across 27,758 selected journey–stop observations the median estimate was 0.20 minutes late. Just 370 estimates reached five minutes. Buses averaged 1.04 minutes during the evening peak versus 0.52 in daytime. Rail averaged about 0.66 in both windows. The selected stops and uneven coverage limit generalisation.

| Later dates, 2–17 December | MAE (min) | RMSE (min) | R² |
|---|---:|---:|---:|
| Training median | 0.6325 | 1.596 | −0.086 |
| Median by hub, mode and period | 0.5832 | 1.576 | −0.059 |
| Linear regression | 0.6466 | 1.490 | 0.052 |
| Random forest | 0.6789 | 1.466 | 0.083 |
| Forest excluding weather | 0.6494 | 1.463 | 0.086 |
| Gradient boosting | 0.5757 | 1.585 | −0.072 |

Boosting reduced mean absolute error by 3.41 seconds relative to the overall median and only 0.45 seconds relative to the grouped median. Large misses remain. Negative R² means squared error exceeds that of predicting the test-set mean. Adding weather increased forest MAE by 0.0295 minutes on the same rows. These results describe the OJP estimate available before departure. Actual punctuality, causal effects and network-wide rankings are outside the study.

## Open the submission in VS Code

Open the folder containing this README. The submitted ZIP includes all inputs and generated outputs. The public code checkout needs the archive and a run to regenerate the ignored outputs. Use the Python and Jupyter extensions and [uv](https://docs.astral.sh/uv/getting-started/installation/). Choose **Terminal → Run Task** for each action.

| Action | Purpose |
|---|---|
| **Projekt einrichten** | Install the locked environment including the notebook kernel. Select Python from .venv in the notebook. |
| **Ergebnisse prüfen** | Validate 591 input, 18 code and 71 output hashes for the supplied run. No network or token required. |
| **Projekt testen** | Run all unit tests plus Ruff. Ctrl+Shift+B also runs this task. Negative tests deliberately print missing-file and unsafe-path examples. |
| **Startbereitschaft prüfen** | Check the local snapshots, SQL and reference files. |
| **Analyse starten** | Rebuild the databases, charts, tables and models from local files. This replaces the prior results. |
| **Daten von GitHub holen** | Fetch the latest archive for a new study. This can change the sample. Skip it for the submitted run. |

Open **notebooks/01_Final_Analysis.ipynb**. The saved outputs are ready to present. Run All replays the integration and verifies the SQL joins, statistics and model errors. Set `REBUILD = True` to execute the full pipeline inside the notebook. The notebook checks the frozen sample before displaying dated conclusions. An older pilot at the repository root is retained for provenance. Historical notes in docs/current_findings.md describe an earlier sample.

## Rebuild the submission from a clean checkout

Use the submitted source files, or a revision containing these changes. Start with empty snapshot directories except for the tracked pilot. Sync copies files and does not remove later snapshots. Use a separate folder for ongoing data collection.

```sh
uv sync --frozen
git fetch origin data-collection
uv run --frozen python -m src.project_workflow sync --ref fa0c53af8566b9f19a48c6c50b03a41ec2c981cd
uv run --frozen python -m src.project_workflow doctor
uv run --frozen python -m src.project_workflow test
uv run --frozen python -m src.project_workflow run
uv run --frozen python -m src.project_workflow verify
```

For the extracted materials ZIP, omit Git and sync. File hashes describe the exact local run. A fresh fit can produce different binary hashes. Verification uses the newly generated manifest. Only load joblib files from a trusted source. The notebook checks exported predictions without deserialising models.

## Collection and integration

- [OJP 2.0](https://api.opentransportdata.swiss/ojp20) returns estimated and scheduled departures. The team queried one rail stop and one local stop per hub. [SwissMetNet](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/) supplies ten-minute station observations. [Hub coordinates](data/reference/hub_coordinates.csv) identify the selected WGS84 reference stops.
- The collection workflow targets minutes 07 and 37 each hour. Delays and gaps occur. The [archive revision](https://github.com/fleisnil/data-analytics-project/tree/fa0c53af8566b9f19a48c6c50b03a41ec2c981cd) has 293 transport files including the pilot and 292 weather files. The selected observations span 80 local collection dates from 22 September through 17 December 2026.
- Of 138,454 rows, 104,766 have a live estimate and 27,867 have one inside the 5–15 minute window. Choose the row closest to ten minutes per operating day, journey reference and station. This removes another 109 rows. Missing estimates never count as on time. The cancellation field is empty in this sample.
- Match the latest same-city weather timestamp at or before OJP collection within 30 minutes in UTC. Of 2,332 unique weather readings, many serve multiple departures. The left join keeps all 27,758 departures, 26,388 matched and 1,370 unmatched. Reference timestamps cannot confirm when a measurement was published. Scheduled hours and collection dates use Europe/Zurich.
- **New collection only.** Supply `OJP_API_TOKEN` via the process environment or GitHub Actions secrets. Run `uv run python src/collect_all_stations.py` and `uv run python src/collect_weather.py` in a separate collection checkout. The scheduled workflow archives snapshots on data-collection. Keep credentials out of files, notebooks, logs and screenshots.

## Analysis and evidence

| Location | What to inspect |
|---|---|
| src/build_dataset.py and results/tables/data_integration_report.csv | Row accounting and timing constraints |
| sql/ and data/database/ | SQLite and DuckDB views, grouped queries from Python and read-only cross-checks |
| results/figures/01–11 and 20 | Distributions, sample balance, weather, time trends and hub geography |
| results/tables/stats_*.csv | Kruskal–Wallis, chi-square, Spearman, Mann–Whitney and threshold sensitivity |
| results/tables/model_*.csv and results/model/ | Three expanding development windows on 24,646 rows, predictions for 3,112 later rows, subgroup errors, permutation importance and 2,000 paired date bootstrap replicates |
| results/figures/17–19 | Standardised k-means with cyclic hour, weather and delay. Silhouette selected two overlapping profiles. Delay is included, so this is exploratory. |
| results/analysis_summary.md and results/run_manifest.json | Generated report and file provenance |

The legacy variable `predicted_delay_minutes` and the prediction export's `actual_delay` refer to OJP estimated departure minus scheduled departure. Weather tests use city–measurement groups to limit repeated readings. Dependence between batches, multiple tests and unequal service mixes limit interpretation. See [methodology](docs/methodology.md) and the [data dictionary](docs/data_dictionary.md) for background. The executed notebook documents the final run.
