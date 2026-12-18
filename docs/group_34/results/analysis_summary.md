# Swiss public transport delays — analysis brief

Generated: 2026-12-17T11:51:23.915603+00:00. Rebuild with **Analyse starten**.

## Research question

Which operational, temporal and weather-related factors are associated with public transport delays in Switzerland, and how do these associations differ by city, mode and time period?

## Data and unresolved limitations

- **27,758 observations** selected from 138,454 raw OJP rows.
- **80 observed operating days** (2026-09-22 to 2026-12-17), **16 transport stops** across **8 cities**. The date range can contain gaps.
- Modes in the analysed sample: bus, rail, tram.
- **Weather match: 95.06%** (26,388 matched; 1,370 unmatched).

OJP reports **estimated departure delays 5–15 minutes before departure**, not final realised delays. Weather is linked by city and observation time. The sampled hubs are not representative of the whole Swiss network; associations are not causal.

## Held-out model comparison

Split: `collection_date`. Training: **24,646** observations; test: **3,112** observations (16 collection dates).

**Gradient boosting** was selected by MAE on earlier validation windows. The final holdout was not used to choose the model.

| Model | MAE (min) | RMSE (min) | R² | Bias (min) |
| --- | --- | --- | --- | --- |
| Global median | 0.6325 | 1.5956 | -0.0865 | -0.4501 |
| Linear regression | 0.6466 | 1.4901 | 0.0525 | -0.1164 |
| Random forest | 0.6789 | 1.4660 | 0.0828 | 0.0210 |
| Gradient boosting | 0.5757 | 1.5852 | -0.0723 | -0.4522 |
| City / mode / time median | 0.5832 | 1.5756 | -0.0594 | -0.4379 |
| Random forest without weather | 0.6494 | 1.4635 | 0.0860 | -0.0980 |

Lower MAE and RMSE are better. Negative bias means underprediction; R² can be negative.

![Holdout model MAE](figures/12_regression_model_mae.png)

### Against the baselines

Differences are model minus reference: negative favours the model. An interval crossing zero does not establish a clear difference. Intervals resample whole collection dates, are exploratory and are omitted below five test dates.

| Model | Reference | Metric | Difference (min) | 95% interval | Test dates |
| --- | --- | --- | --- | --- | --- |
| Gradient boosting | City / mode / time median | MAE | -0.0075 | -0.0147 to -0.0000 | 16 |
| Gradient boosting | City / mode / time median | RMSE | 0.0096 | -0.0017 to 0.0253 | 16 |
| Gradient boosting | Global median | MAE | -0.0568 | -0.0641 to -0.0498 | 16 |
| Gradient boosting | Global median | RMSE | -0.0104 | -0.0174 to -0.0018 | 16 |

## Does weather add predictive information?

The random forests use the same test rows and settings. One model omits the MeteoSwiss features. This compares predictive usefulness, not the causal effect of weather.

| Model | Reference | Metric | Difference (min) | 95% interval | Test dates |
| --- | --- | --- | --- | --- | --- |
| Random forest | Random forest without weather | MAE | 0.0295 | 0.0067 to 0.0515 | 16 |
| Random forest | Random forest without weather | RMSE | 0.0026 | -0.0309 to 0.0506 | 16 |

## Stability across later periods

Expanding windows use earlier data only. The final holdout is separate.

| Window | Training through | Validation dates | Rows | Gradient boosting MAE | Group median MAE |
| --- | --- | --- | --- | --- | --- |
| 1 | 2026-10-30 | 2026-10-31 to 2026-11-09 | 3,776 | 0.5327 | 0.5348 |
| 2 | 2026-11-09 | 2026-11-10 to 2026-11-20 | 3,383 | 0.6784 | 0.6732 |
| 3 | 2026-11-20 | 2026-11-21 to 2026-12-01 | 2,796 | 0.5601 | 0.5626 |

## What the data can tell us

- **City and mode:** Rank differences by transport mode and hub. Kruskal-Wallis epsilon^2=0.090; city epsilon^2=0.061.
- **Weather associations:** Strongest within-city weather correlation: precipitation_mm_10min (rho=0.136). Precipitation rho=0.136; p=0.000; wet-vs-dry p=0.715.

These are exploratory comparisons. A weather correlation need not improve prediction, and a subgroup's prediction error is not a measure of an effect in that subgroup.

## Evidence and graphics

- [Presentation summary](model/final_results_summary.md)
- [Data integration audit](tables/data_integration_report.csv)
- [Full holdout metrics](tables/model_holdout_benchmarks.csv)
- [Full paired comparisons](tables/model_paired_comparisons.csv)
- [All temporal validation results](tables/model_temporal_validation.csv)
- [Prediction errors by city](tables/model_metrics_by_city.csv)
- [Prediction errors by mode](tables/model_metrics_by_mode.csv)
- [Prediction errors by time of day](tables/model_metrics_by_day_period.csv)
- [Holdout coverage and unseen categories](tables/model_holdout_coverage.csv)
- [Group tests and effect sizes](tables/stats_group_tests.csv)
- [Weather correlations](tables/stats_weather_correlations.csv)
- [Run manifest](run_manifest.json)

### Geographic overview

![Predicted delays by hub](figures/20_geographic_delay_map.png)


### All graphics from this run

- [01 delay distribution](figures/01_delay_distribution.png)
- [02 delay rate by mode](figures/02_delay_rate_by_mode.png)
- [03 average delay by city](figures/03_average_delay_by_city.png)
- [04 delay boxplot by mode](figures/04_delay_boxplot_by_mode.png)
- [05 weekday city delay heatmap](figures/05_weekday_city_delay_heatmap.png)
- [06 hourly delay pattern](figures/06_hourly_delay_pattern.png)
- [07 temperature vs delay](figures/07_temperature_vs_delay.png)
- [08 precipitation vs delay](figures/08_precipitation_vs_delay.png)
- [09 observations over time](figures/09_observations_over_time.png)
- [10 daily average delay](figures/10_daily_average_delay.png)
- [11 sample balance city mode](figures/11_sample_balance_city_mode.png)
- [12 regression model mae](figures/12_regression_model_mae.png)
- [13 best model predicted vs observed](figures/13_best_model_predicted_vs_observed.png)
- [14 best model residuals](figures/14_best_model_residuals.png)
- [15 best model permutation importance](figures/15_best_model_permutation_importance.png)
- [16 mae improvement by city and mode](figures/16_mae_improvement_by_city_and_mode.png)
- [17 kmeans silhouette](figures/17_kmeans_silhouette.png)
- [18 kmeans pca clusters](figures/18_kmeans_pca_clusters.png)
- [19 kmeans cluster delay profiles](figures/19_kmeans_cluster_delay_profiles.png)
- [20 geographic delay map](figures/20_geographic_delay_map.png)
