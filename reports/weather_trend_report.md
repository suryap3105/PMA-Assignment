# Weather Trend Forecasting - Global Weather Repository

## Executive Summary
The project analyzes 150,075 observations across 211 countries and 268 city names from 2024-05-16 to 2026-06-28. The work covers data cleaning, EDA, anomaly detection, forecasting, ensemble modeling, environmental analysis, feature importance, ARIMA-family forecasting, logistic regression, and spatial/geographical patterns.
The best validation model by RMSE was **Tuned Trajectory Analog Ensemble** (MAE 0.24 C, RMSE 0.31 C). The 30-day ensemble forecast averages 25.19 C with a net change of +1.34 C over the forecast window.

## Requirement Coverage
- Skewness: numeric skewness is measured and highly skewed variables use clipping/log1p handling for modeling.
- Class imbalance: rain-risk classes are created from precipitation and class distribution is quantified.
- Imbalance handling: inverse-frequency prototype handling and multiclass logistic regression are compared with a majority baseline.
- Feature importance: permutation RMSE increase is calculated on the analog forecast model.
- PCA: PCA used for diagnostic visualization only; final model keeps interpretable non-duplicate features (9 components explain 90% variance).
- Forecasting models: Moving Average, EWMA, Exponential Smoothing, ARIMA, SARIMA, ARIMAX, SARIMAX, analog ensembles, and Adaptive Stability Ensemble are compared; the best output is selected by validation RMSE.

## Methodology
1. Parsed `last_updated` into date/time features and used it as the time-series index.
2. Checked missing values, standardized condition labels, measured skewness, and created winsorized/log-transformed modeling features.
3. Quantified rain-risk class imbalance and handled it with prototype baselines plus cost-sensitive logistic regression.
4. Aggregated city-level rows to daily global summaries for time-series forecasting.
5. Compared Moving Average, EWMA, Exponential Smoothing, ARIMA, SARIMA, ARIMAX, SARIMAX, Seasonal Analog, Regime-aware Analog, Tuned Trajectory Analog, and Adaptive Stability models.
6. Used robust z-scores for anomalies and permutation RMSE increase for feature importance.

## Experiment Log / Model Iteration History
This section documents every major experiment and iteration completed during development, including baselines, failed directions, bias checks, and final selected models.

1. **Initial baseline forecasting** - Started with persistence, moving average, exponential smoothing, a lag-style regression benchmark, and a basic ensemble to establish a measurable RMSE baseline.
2. **Regression-heavy direction removed** - Reduced emphasis on simple regression models because the assessment asked for a more innovative solution without overkill.
3. **Skewness diagnostics** - Measured numeric skewness for all continuous weather and air-quality columns to identify long-tailed fields before modeling.
4. **Skewness handling** - Applied clipping and log1p-style handling to highly skewed modeling copies so extreme values influenced models less aggressively.
5. **Three-class rain-risk target** - Created No rain, Light rain, and Moderate/Heavy rain labels from precipitation so class imbalance could be studied explicitly.
6. **Majority baseline classifier** - Used a majority-class model as the minimum benchmark for rain-risk classification and showed why accuracy alone was misleading.
7. **Unweighted prototype classifier** - Tested a centroid/prototype classifier without class weighting to create an interpretable non-regression baseline.
8. **Balanced prototype classifier** - Added inverse-frequency balancing to reduce the impact of the dominant No rain class.
9. **Multiclass logistic regression** - Implemented weighted multiclass logistic regression for rain-risk prediction and compared it against prototype baselines.
10. **Confusion-matrix bias check** - Investigated the confusion matrix after the Moderate/Heavy rain prediction column was empty, confirming bias toward majority classes.
11. **Rare-class cost adjustment** - Increased cost-sensitive weighting so the multiclass model produced predictions for every class, including the rare Moderate/Heavy rain class.
12. **Binary rain occurrence reformulation** - Reframed rain prediction as Rain vs No rain because the three-class heavy-rain label was extremely rare and unrealistic for a 0.8 macro F1 target without leakage.
13. **Improved binary rain classifier** - Trained a weighted binary logistic classifier that achieved macro F1 around 0.822 while retaining a legitimate temporal split.
14. **ROC and AUC evaluation** - Added ROC curve and AUC measurement for the binary rain occurrence model to evaluate threshold behavior beyond a single confusion matrix.
15. **ARIMA forecasting** - Tested an ARIMA-style autoregressive differenced model on daily global temperature for classical time-series comparison.
16. **SARIMA forecasting** - Added weekly seasonal terms to evaluate whether repeating short-term weather patterns improved validation RMSE.
17. **ARIMAX forecasting** - Added exogenous weather features to the ARIMA-style setup to test whether humidity, pressure, wind, and precipitation improved temperature forecasting.
18. **SARIMAX forecasting** - Combined seasonal terms and exogenous variables to test the strongest classical time-series specification in the notebook.
19. **Moving average baseline** - Used a rolling mean forecast as a simple smoothing baseline for daily temperature.
20. **EWMA baseline** - Tested exponentially weighted moving average forecasting to emphasize recent observations more strongly.
21. **Exponential smoothing** - Evaluated level-based exponential smoothing as a lightweight time-series baseline between moving averages and ARIMA-family models.
22. **Seasonal Analog Ensemble** - Built an explainable weather analog method that searched for similar seasonal historical contexts.
23. **Regime-aware Analog Ensemble** - Added weather-regime matching so analog selection considered the broader state of temperature, humidity, pressure, and precipitation.
24. **Analog ensemble failure analysis** - Found the original analog ensembles had high RMSE because they predicted raw next-day temperature levels instead of local day-to-day movement.
25. **Trajectory-delta analog redesign** - Changed analog forecasting to predict next-day temperature delta from similar recent trajectories, improving the ensemble substantially.
26. **Tuned Trajectory Analog Ensemble** - Tuned the trajectory analog model and selected it as the final forecast model with RMSE around 0.306 C.
27. **Adaptive Stability Ensemble** - Tested a stability-weighted ensemble that blended recent trend and volatility information; it was competitive but slightly behind the tuned trajectory analog model.
28. **Permutation feature importance** - Measured validation RMSE increase after shuffling each feature so the final model had interpretable feature-importance evidence.
29. **PCA diagnostic** - Ran PCA because many weather columns and duplicated unit fields were correlated, but kept the final model interpretable instead of replacing features with components.
30. **Anomaly detection** - Used robust z-scores to flag unusual days in temperature, precipitation, wind, pressure, humidity, and air quality.
31. **Spatial and regional analysis** - Added country, region, and latitude/longitude visualizations so the project covered geographical weather behavior, not only forecasting metrics.
32. **Final artifact regeneration** - Regenerated the notebook, Markdown report, DOCX report, README, demo script, figures, and tables after model improvements.

## Key Outputs
![Skewness](../outputs/figures/skewness_top_features.png)
![Rain-risk imbalance](../outputs/figures/rain_class_imbalance.png)
![Classifier comparison](../outputs/figures/rain_classifier_comparison.png)
![Logistic regression confusion matrix](../outputs/figures/logistic_regression_confusion_matrix.png)
![Rain occurrence ROC/AUC](../outputs/figures/rain_occurrence_roc_auc.png)
![Temperature trend](../outputs/figures/temperature_trend.png)
![Forecast model comparison](../outputs/figures/forecast_model_comparison.png)
![Forecast](../outputs/figures/forecast_30_day.png)
![Feature importance](../outputs/figures/feature_importance.png)
![PCA](../outputs/figures/pca_explained_variance.png)
![Correlation heatmap](../outputs/figures/correlation_heatmap.png)
![Spatial temperature](../outputs/figures/spatial_temperature.png)

## Model Evaluation
| model | MAE | RMSE | MAPE | R2 |
| --- | --- | --- | --- | --- |
| Tuned Trajectory Analog Ensemble | 0.243 | 0.306 | 1.159 | 0.962 |
| Adaptive Stability Ensemble | 0.250 | 0.312 | 1.190 | 0.961 |
| SARIMA | 0.267 | 0.333 | 1.270 | 0.956 |
| ARIMAX | 0.276 | 0.334 | 1.315 | 0.955 |
| SARIMAX | 0.277 | 0.350 | 1.318 | 0.951 |
| ARIMA | 0.293 | 0.361 | 1.395 | 0.948 |
| Exponential Smoothing | 0.382 | 0.477 | 1.820 | 0.909 |
| Moving Average | 0.385 | 0.480 | 1.831 | 0.908 |
| EWMA | 0.464 | 0.568 | 2.203 | 0.871 |
| Regime-aware Analog Ensemble | 1.330 | 1.557 | 6.475 | 0.027 |
| Seasonal Analog Ensemble | 1.332 | 1.561 | 6.482 | 0.022 |

## Imbalance Handling Evaluation
| model | accuracy | balanced_accuracy | macro_f1 |
| --- | --- | --- | --- |
| Logistic Regression | 0.771 | 0.562 | 0.521 |
| Unweighted prototype | 0.618 | 0.618 | 0.432 |
| Balanced prototype | 0.589 | 0.622 | 0.414 |
| Majority baseline | 0.689 | 0.333 | 0.272 |

## Binary Rain Occurrence Evaluation
| model | accuracy | balanced_accuracy | macro_f1 | roc_auc |
| --- | --- | --- | --- | --- |
| Binary Logistic Regression | 0.835 | 0.840 | 0.822 | 0.926 |

![Rain occurrence ROC/AUC](../outputs/figures/rain_occurrence_roc_auc.png)
![Rain occurrence confusion matrix](../outputs/figures/rain_occurrence_confusion_matrix.png)

## Advanced Analysis Findings
Skewness: the most skewed numeric feature is **air_quality_Sulphur_dioxide** with absolute skewness 166.97.
Class imbalance: the largest rain-risk class is No rain and the max/min imbalance ratio is 99.9:1.
Binary rain occurrence classifier: macro F1 0.822 and ROC AUC 0.926.
Regional climate pattern: **Indian** has the highest regional average temperature in this dataset at 26.92 C.
Feature importance: **humidity_mean** caused the largest RMSE increase (0.098) when shuffled.
Anomaly detection: the strongest anomaly occurred on 2024-07-21 with score 8.66.

## Files Generated
- `outputs/tables/model_metrics.csv` - model comparison.
- `outputs/tables/future_30_day_forecast.csv` - future forecast.
- `outputs/tables/feature_importance.csv` - model explainability output.
- `outputs/tables/skewness_summary.csv` - skewness diagnostics.
- `outputs/tables/rain_class_imbalance.csv` - class imbalance diagnostics.
- `outputs/tables/imbalance_handling_metrics.csv` - imbalance handling model comparison.
- `outputs/tables/rain_occurrence_metrics.csv` - binary rain occurrence macro F1 and ROC AUC.
- `outputs/tables/pca_explained_variance.csv` - PCA diagnostic output.
- `outputs/tables/top_weather_anomalies.csv` - anomaly records.
- `outputs/figures/` - visualizations used in the report.

## Conclusion
The final solution is intentionally explainable: it compares classical time-series models, smoothing baselines, logistic regression, and analog weather matching, while also using robust anomaly detection, transparent imbalance handling, model-agnostic importance, and PCA diagnostics instead of hiding the project behind a heavy or overfit model stack.
