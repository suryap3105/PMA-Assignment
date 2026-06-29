# Weather Trend Forecasting and Weather Risk Analysis

Data science project for a technical assessment.

## Project Objective
**PM Accelerator** helps aspiring and working product professionals build job-ready skills through practical product training, mentorship, community, and real-world product thinking.

This project analyzes the Kaggle **World Weather Repository / Global Weather Repository** dataset to forecast weather trends and demonstrate data cleaning, skewness analysis, class imbalance analysis, imbalance handling, exploratory data analysis, anomaly detection, ARIMA-family model comparison, logistic regression, ensemble forecasting, feature importance, PCA diagnostics, environmental analysis, and spatial/geographical analysis.

Dataset: <https://www.kaggle.com/datasets/nelgiriyewithana/global-weather-repository/code>

## Repository Structure

```text
.
|-- data/
|   `-- raw/
|       `-- GlobalWeatherRepository.csv
|-- outputs/
|   |-- figures/
|   `-- tables/
|-- reports/
|   |-- Weather_Trend_Forecasting_Report.docx
|   `-- weather_trend_report.md
|-- src/
|   `-- weather_trend_analysis.ipynb
|-- requirements.txt
`-- README.md
```

The raw dataset is ignored by Git because it is downloaded from Kaggle. Keep the CSV locally at `data/raw/GlobalWeatherRepository.csv` before running the notebook.

## How to Run

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Download the Kaggle dataset and place the CSV at:

```text
data/raw/GlobalWeatherRepository.csv
```

3. Open the notebook and run all cells:

```text
src/weather_trend_analysis.ipynb
```

4. Open the generated report:

```text
reports/Weather_Trend_Forecasting_Report.docx
```

## Methodology

The project uses `last_updated` as the time-series field, converts it to daily aggregates, and forecasts global average temperature. The cleaning pipeline parses dates, checks missing values, standardizes categorical weather conditions, measures skewness, and creates winsorized/log-transformed modeling copies so extreme observations do not dominate distance-based models.

The forecasting section compares:

- Moving Average
- EWMA
- Exponential smoothing
- ARIMA
- SARIMA
- ARIMAX
- SARIMAX
- Seasonal analog ensemble
- Regime-aware analog ensemble
- Adaptive stability ensemble

Advanced analysis includes:

- Skewness diagnostics and handling decisions
- Rain-risk class imbalance analysis
- Imbalance handling with prototype classifiers and logistic regression
- Binary rain-occurrence classification with macro F1 and ROC/AUC curves
- Robust z-score anomaly detection
- Feature importance using permutation RMSE increase
- PCA diagnostic analysis for correlated and duplicated-unit features
- Air quality correlation analysis
- Regional climate summaries from timezone-derived regions
- Spatial visualization using latitude and longitude

## Key Deliverables

- `src/weather_trend_analysis.ipynb` - main notebook with explanations and code.
- `reports/Weather_Trend_Forecasting_Report.docx` - final report for submission.
- `reports/weather_trend_report.md` - Markdown version of the report.
- `outputs/figures/` - generated visualizations.
- `outputs/tables/model_metrics.csv` - model evaluation metrics.
- `outputs/tables/future_30_day_forecast.csv` - 30-day temperature forecast.
- `outputs/tables/feature_importance.csv` - model explainability output.
- `outputs/tables/skewness_summary.csv` - skewness diagnostics.
- `outputs/tables/rain_class_imbalance.csv` - class imbalance diagnostics.
- `outputs/tables/imbalance_handling_metrics.csv` - imbalance handling results.
- `outputs/tables/rain_occurrence_metrics.csv` - binary rain occurrence macro F1 and ROC AUC.
- `outputs/tables/pca_explained_variance.csv` - PCA diagnostic output.
- `outputs/tables/top_weather_anomalies.csv` - anomaly detection output.
- `DEMO_VIDEO_SCRIPT.md` - short narration outline for the requested 1-2 minute demo video.

## Notes

This implementation is intentionally explainable and lightweight. It avoids overly complex deep learning and avoids simple regression, while still covering advanced assessment requirements in a realistic project style.
