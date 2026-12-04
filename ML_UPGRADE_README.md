# Retail Intelligence – ML Upgrade

This is an ML-focused update for the existing Streamlit project. It retains the current app pages and adds model comparison, daily sales forecasting, and anomaly detection.

## Files included

Replace these existing files in your project:
- `app.py`
- `auth.py`
- `model_performance.py`
- `train_model.py`
- `utils.py`
- `requirements.txt`

Add these new files:
- `model_comparison.py`
- `forecasting.py`
- `sales_forecast_page.py`
- `anomaly_detection.py`
- `anomaly_page.py`

Keep your existing `dashboard.py`, `prediction.py`, `reports.py`, `ui.py`, `retail_sales.csv`, and other application assets. The current prediction page remains compatible because the selected model is saved to `retail_sales_model.pkl` with the same input columns.

## Backup first
Copy your entire current project folder before replacing anything.

## Install dependencies (Windows PowerShell)
```powershell
py -3.13 -m pip install -r requirements.txt
```

## Retrain and compare models
Place `retail_sales.csv` in the same folder as `train_model.py`, then run:
```powershell
py -3.13 train_model.py
```

This trains Linear Regression, Random Forest, and Gradient Boosting using the same 80/20 random holdout. It saves:
- `retail_sales_model.pkl` – selected model with lowest MAE
- `model_comparison.csv` – comparison metrics
- `best_model_info.json` – selected model metadata

## Start the app
```powershell
streamlit run app.py
```

## New pages
- **Model Comparison**: Admin only; displays MAE/RMSE/R² comparison.
- **Sales Forecasting**: predicts daily total sales for 7 or 30 days, with chronological holdout metrics. Requires at least 45 calendar days in the dataset.
- **Anomaly Detection**: uses Isolation Forest to flag unusual daily totals. Requires at least 14 distinct sales days.

## Important limitations
- Your project dataset is synthetic educational data. Results demonstrate the workflow and should not be represented as production accuracy.
- Forecasting is a simple educational daily-total model. It does not include inventory, weather, competitor prices, or future promotion plans.
- Anomaly flags are investigation indicators, not proof of fraud or data errors.
- The app's current authentication remains the existing local/demo authentication. This update does not implement PostgreSQL registration, email notifications, or admin approval; those remain separate planned work.

## Troubleshooting
If Streamlit keeps using an old model in memory after retraining, stop the app with Ctrl+C and start it again. If your dataset has too few dates, forecasting/anomaly pages will display a clear data-coverage message instead of producing a misleading result.
