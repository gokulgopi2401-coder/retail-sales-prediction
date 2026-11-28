# Retail Store Sales Prediction

## Project objective
Build a beginner-friendly machine-learning model that estimates retail sales from store, product category, unit price, promotion, season, and date-related inputs.

## Dataset
`retail_sales.csv` contains 2,500 **synthetic educational records**. It is generated for this project and is not real business data. Target column: `Sales`.

Columns:
- Date: transaction date
- Store: store identifier
- Product_Category: category of product
- Unit_Price: item price
- Promotion: 1 if a promotion is active, otherwise 0
- Holiday_Season: 1 for Oct-Dec in this sample, otherwise 0
- Weekend: 1 for Saturday/Sunday, otherwise 0
- Units_Sold: sample quantity sold
- Sales: target value to predict

## Setup
Use Python 3.10 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run model training
Keep `retail_sales.csv` and `train_model.py` in the same folder:

```bash
python train_model.py
```

This prints MAE, RMSE, and R-squared, and creates `retail_sales_model.pkl`.

## Run the Streamlit app
```bash
streamlit run app.py
```

Open the local URL printed in the terminal and log in.

| Account | Username | Password | Access |
|---------|----------|----------|--------|
| Admin | `admin` | `admin123` | All pages |
| User | `user` | `user123` | Dashboard, Prediction, Reports (own history) |

Passwords are stored as SHA-256 hashes in `auth.py`. Change them before sharing the project (instructions are at the top of `auth.py`).

## App features
1. **Login and logout** with Admin and User roles.
2. **Sales Analytics Dashboard**: filters by store, category and date, key figures, and charts of sales by category, store, month, promotion, weekend and season.
3. **Interactive Sales Prediction**: choose a store, category, price, date and promotion; get an estimate, a comparison with historical averages and a promotion what-if. Each prediction is saved to `prediction_history.csv`.
4. **Model Performance** (Admin only): R-squared, MAE, RMSE, actual vs predicted chart and input importance.
5. **Download Reports** as CSV and PDF: sales summary, prediction history, and model performance (Admin only).

## Project files
- `app.py`: Streamlit pages
- `auth.py`: login and roles
- `helpers.py`: data loading, metrics, history and PDF/CSV export
- `train_model.py`: trains and saves the model
- `retail_sales.csv`, `retail_sales_model.pkl`: dataset and trained model

## Notebook
Open `Retail_Sales_Prediction.ipynb` in Jupyter and run the cells from top to bottom. It includes loading, cleaning, EDA, training, evaluation, and saving the model.

## One-week suggested schedule
Day 1: Understand objective and dataset.
Day 2: Data cleaning and exploratory analysis.
Day 3: Train/test split and baseline model.
Day 4: Random Forest model and evaluation.
Day 5: Streamlit application.
Day 6: Report, screenshots, and PPT.
Day 7: Test everything and prepare viva answers.

## Important academic note
This dataset is synthetic and suitable for learning/testing the complete workflow. If your institution requires a real-world dataset, replace it with an approved public retail dataset and retrain the model. Do not describe synthetic records as collected real-world data.
