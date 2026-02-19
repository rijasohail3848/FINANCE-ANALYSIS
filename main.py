from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
from .parser import extract_data
from .analytics import categorize_transactions, calculate_monthly_summary, predict_investments, calculate_daily_trends, generate_insights, calculate_metrics, generate_alerts, forecast_cashflow, calculate_health_score, find_recurring, detect_anomalies
import pandas as pd

app = FastAPI()

origins = [
    "http://localhost:5173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Finance Analyzer Backend API"}

@app.post("/analyze")
async def analyze_statement(
    file: UploadFile = File(...),
    base_investment: float = Form(0.0),
    monthly_investment: float = Form(50000.0),
    fixed_income: float = Form(70000.0)
):
    temp_file = f"temp_{file.filename}"
    with open(temp_file, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # 1. Parse PDF
        df = extract_data(temp_file)
        
        # 2. Categorize
        df = categorize_transactions(df)
        
        # 3. Monthly Summary (Pass Fixed Income)
        monthly_summary = calculate_monthly_summary(df, fixed_income=fixed_income)
        
        # 4. Spending by Category
        category_spending = df.groupby("Category")["Debit"].sum().to_dict()
        
        # 5. Daily Trends (for detailed graph)
        daily_trends = calculate_daily_trends(df)
        daily_data = daily_trends.to_dict(orient="records")
        
        # 6. Detailed Predictions (Pass Inv Params)
        prediction = predict_investments(base_investment, monthly_investment)
        
        # 7. Insights
        insights = generate_insights(df, monthly_summary)
        
        # 8. Advanced Metrics
        metrics = calculate_metrics(df)
        
        # 9. Smart Alerts
        alerts = generate_alerts(df, monthly_summary)
        
        # 10. Phase 6: Advanced Analytics
        cashflow_forecast = forecast_cashflow(df, fixed_income)
        health_score = calculate_health_score(df, monthly_summary, fixed_income)
        recurring_payments = find_recurring(df)
        anomalies = detect_anomalies(df)
        
        # Format response
        monthly_data = monthly_summary.to_dict(orient="records")
        for record in monthly_data:
            if "Month" in record:
                record["Month"] = str(record["Month"])
                
        # Raw Transactions (for People Explorer)
        # Convert NaNs to None/Null for JSON safety
        df_clean = df.where(pd.notnull(df), None)
        transactions = df_clean.to_dict(orient="records")
        
        return {
            "monthly_summary": monthly_data,
            "category_spending": category_spending,
            "daily_trends": daily_data,
            "prediction": prediction,
            "insights": insights,
            "transactions": transactions,
            "metrics": metrics,
            "alerts": alerts,
            "cashflow_forecast": cashflow_forecast,
            "health_score": health_score,
            "recurring_payments": recurring_payments,
            "anomalies": anomalies
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)
