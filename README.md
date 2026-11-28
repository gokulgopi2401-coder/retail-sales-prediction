# Retail Sales Prediction (Beginner Project)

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

## Run Streamlit app
```bash
streamlit run app.py
```

Open the local URL printed in the terminal.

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
