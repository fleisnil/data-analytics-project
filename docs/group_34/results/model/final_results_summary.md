# Final Results Summary

## Research question

Which operational, temporal and weather-related factors are associated with public transport delays in Switzerland, and how do these associations differ across regions and transport modes?

## Key evidence

- **sample**: 27758 selected journey/stop observations. Weather match rate 95.06%.
- **delay_distribution**: Mean estimated departure delay 0.594 min; median 0.2 min. Only 1.33% of observations are >=5 min.
- **operational_factors**: Rank differences by transport mode and hub. Kruskal-Wallis epsilon^2=0.090; city epsilon^2=0.061.
- **weather**: Strongest within-city weather correlation: precipitation_mm_10min (rho=0.136). Precipitation rho=0.136; p=0.000; wet-vs-dry p=0.715.
- **model**: gradient_boosting_mae holdout MAE: 0.5757 min. 8.98% MAE improvement vs baseline; R2=-0.0723, baseline RMSE=1.5956, selected-model RMSE=1.5852.

## Model interpretation

The reported model is **gradient_boosting_mae**, selected by MAE on earlier expanding-date validation windows. See the key evidence for its
actual performance on later data. A model selected earlier need not have the lowest holdout error.

Largest regional MAE improvements: Lugano (19.6%), Zürich (15.8%), St. Gallen (15.6%), Bern (8.9%).

MAE improvement by transport mode: rail (16.2%), bus (7.9%), tram (0.8%).

Top permutation-importance features: transport_mode (0.03842), city (0.02361), product_category (0.01785), station_type (0.00634).

## Presentation conclusion

Use the group effect sizes and the held-out metrics above to assess operational
and regional patterns. MAE, RMSE and R² measure different aspects of performance.
Subgroup error differences do not estimate differences in the effects of predictors.

Use the paired weather ablation in the analysis overview to assess whether weather
improved the random forest on the same test rows. This comparison is distinct from
weather correlations and does not show that weather causes delays.

Results describe associations in the observed central-hub sample. They do not establish causal effects, and OJP EstimatedTime is a real-time estimate rather than a realised final delay.
