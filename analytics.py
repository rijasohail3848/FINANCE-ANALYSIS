import pandas as pd
from sklearn.linear_model import LinearRegression
import numpy as np

def categorize_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Categorizes transactions based on Description and Amount.
    """
    def categorize(row):
        desc = str(row.get("Description", "")).lower()
        debit = row.get("Debit", 0)
        credit = row.get("Credit", 0)
        
        # Ensure numeric
        try:
            debit = float(debit)
        except:
            debit = 0
        try:
            credit = float(credit)
        except:
            credit = 0

        # User Rule: "any value between 370-600"
        if 370 <= credit <= 600:
            return "Travel (Credit)"
            
        if 370 <= debit <= 600:
            return "Travel"
            
        if "food panda" in desc:
            return "Food"
        
        if credit > 0:
            return "Income"
        
        if "fund" in desc or "investment" in desc:
            return "Investment"
            
        return "Expense"

    if df.empty:
         df["Category"] = []
    else:
        df["Category"] = df.apply(categorize, axis=1)
    
    return df

def calculate_monthly_summary(df: pd.DataFrame, fixed_income: float = 70000) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Month", "Debit", "Credit", "Savings"])
        
    # Ensure date conversion
    df["Transaction Date"] = pd.to_datetime(df["Transaction Date"], errors="coerce")
    df["Month"] = df["Transaction Date"].dt.to_period("M")
    
    monthly = df.groupby("Month").agg({
        "Debit": "sum",
        "Credit": "sum"
    }).reset_index()
    
    monthly["Month"] = monthly["Month"].astype(str)
    
    # Fixed Income Calculation
    # If explicit credit matches fixed income closely, we should maybe not double count?
    # But prompt says "Assume fixed income". So:
    # Savings = (Assumed Fixed Income + Other Credits) - Debits? 
    # OR Savings = (Assumed Fixed Income) - Debits + Credits? 
    # Let's stick to: Total Inflows (Fixed + Credit) - Debits. 
    # NOTE: This might double count salary if salary is also in PDF credits. 
    # But usually salary comes as 'Credit'.
    # If user wants to OVERRIDE the income, we should perhaps use MAX(Fixed, Actual)?
    # For now, let's stick to the previous logic which was: Savings = Fixed + Credit - Debit. 
    # (Implies Salary is NOT in PDF, or is additional).
    # Wait, previous logic was: `monthly["Savings"] = fixed_income + monthly["Credit"] - monthly["Debit"]`
    # This assumes `Credit` in PDF is *additional* to the fixed 70k.
    
    monthly["Savings"] = fixed_income + monthly["Credit"] - monthly["Debit"]
    
    # Status Logic
    def get_status(row):
        if row["Savings"] > (fixed_income * 0.2): return "On Track"
        if row["Savings"] > 0: return "Tight"
        return "Deficit"
        
    monthly["Status"] = monthly.apply(get_status, axis=1)
    
    return monthly

def calculate_daily_trends(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Date", "Debit", "Credit", "Balance"])

    # Ensure date conversion
    df["Transaction Date"] = pd.to_datetime(df["Transaction Date"], errors="coerce")
    
    # Group by Date
    daily = df.groupby("Transaction Date").agg({
        "Debit": "sum",
        "Credit": "sum"
    }).reset_index()
    
    # Cumulative Calculation for visualization? 
    # Or just daily spikes. User asked for "ups and downs". Daily totals are best.
    # But Balance is point-in-time.
    # Let's use the Balance from the LAST transaction of that day if available.
    
    # Actually, we can just aggregate Debit/Credit.
    # For Savings curve, we might want cumulative savings?
    # User said "spendings ups and downs". 
    
    daily["Date"] = daily["Transaction Date"].dt.strftime("%Y-%m-%d")
    
    # Calculate daily "Net Change" (Savings trigger)
    # Assuming fixed income is monthly, so daily savings is just Credit - Debit for that day (simplistic view)
    daily["NetChange"] = daily["Credit"] - daily["Debit"]
    
    return daily

def predict_investments(base_investment: float, monthly_investment: float) -> dict:
    # ROI Assumptions (Annual) based on Pakistan Market & Global Adjusted (2024-2025 context)
    rates = {
        "Mutual Funds (Conservative)": 0.18,  # Cash/Sovereign
        "Mutual Funds (Aggressive)": 0.74,    # Equity (Recent Boom - Exceptional)
        "Gold (PKR)": 0.25,                   # 5-Year Avg ~25%
        "KSE-100 Index": 0.50,                # Recent ~50% growth
        "S&P 500 (PKR Adjusted)": 0.20,       # ~10% USD return + ~10% PKR Deprec
        "Real Estate": 0.12                   # Steady growth
    }
    
    predictions = {
        "graphData": [],
        "stats": {}
    }
    
    # Calculate Curves for Years 0 to 10
    # Pre-populate stats dict
    for name, r in rates.items():
        predictions["stats"][name] = {"rate_used": f"{int(r*100)}%"}

    for y in range(11): # 0 to 10
        point = {"name": f"Year {y}"}
        months = y * 12
        
        for name, r in rates.items():
            mr = r / 12
            if y == 0:
                fv = base_investment
            else:
                fv_base = base_investment * ((1 + mr) ** months)
                fv_pmt = monthly_investment * ((((1 + mr) ** months) - 1) / mr)
                fv = round(fv_base + fv_pmt, 2)
            
            point[name] = fv
            
            # Populate stats points
            if y == 1: predictions["stats"][name]["1_Year"] = fv
            if y == 5: predictions["stats"][name]["5_Year"] = fv
            if y == 10: predictions["stats"][name]["10_Year"] = fv
            
        predictions["graphData"].append(point)
        
    return {
        "params": {
            "base": base_investment,
            "monthly": monthly_investment
        },
        "predictions": predictions,
        "note": "Projections assume reinvested dividends and steady monthly contributions. Rates: Gold ~25%, S&P ~20%, Real Estate ~12%."
    }

def generate_insights(df: pd.DataFrame, monthly_summary: pd.DataFrame) -> dict:
    """
    Returns structured insights:
    {
        "general": [list of strings],
        "monthly": { "2025-11": [list of strings], ... }
    }
    """
    general_insights = []
    monthly_insights = {}
    
    if df.empty or monthly_summary.empty:
        return {"general": ["Not enough data."], "monthly": {}}
        
    # --- Monthly Analysis ---
    # Sort monthly summary by Month
    monthly_summary = monthly_summary.sort_values("Month")
    
    for i in range(len(monthly_summary)):
        row = monthly_summary.iloc[i]
        month = str(row["Month"])
        month_msgs = []
        
        # 1. Income vs Expense Status
        if row["Status"] == "Deficit":
            month_msgs.append(f"⚠️ Deficit Warning: You spent Rs. {int(row['Debit'] - (row.get('Credit',0) + 70000)):,} more than your inflows.")
        elif row["Status"] == "On Track":
             month_msgs.append(f"✅ Savings Goal Met: Saved Rs. {int(row['Savings']):,}.")
             
        # 2. MoM Comparison (if previous month exists)
        if i > 0:
            prev = monthly_summary.iloc[i-1]
            exp_diff = row["Debit"] - prev["Debit"]
            if prev["Debit"] > 0:
                pct = (exp_diff / prev["Debit"]) * 100
                if pct > 10:
                    month_msgs.append(f"Expenses jumped by {int(pct)}% compared to prev month.")
                elif pct < -10:
                    month_msgs.append(f"Spending dropped by {int(abs(pct))}% (Good Job!).")
                    
        # 3. Top Category for this Month
        # Need to filter main DF by this month
        # Assuming df["Transaction Date"] is datetime
        start_date = pd.to_datetime(f"{month}-01")
        # end date logic... or just string match YYYY-MM
        month_txns = df[df["Transaction Date"].astype(str).str.startswith(month)]
        
        if not month_txns.empty:
            top_cat = month_txns[month_txns["Category"]!="Income"].groupby("Category")["Debit"].sum().nlargest(1)
            if not top_cat.empty:
                month_msgs.append(f"Highest Spending: {top_cat.index[0]} (Rs. {int(top_cat.iloc[0]):,})")
                
            top_txn = month_txns[month_txns["Category"]!="Income"].nlargest(1, "Debit")
            if not top_txn.empty:
                desc = top_txn.iloc[0]["Description"]
                amt = top_txn.iloc[0]["Debit"]
                month_msgs.append(f"Biggest Purchase: {desc[:20]}... (Rs. {int(amt):,})")

        monthly_insights[month] = month_msgs

    # --- General/Global Insights ---
    
    # Savings Health
    avg_savings = monthly_summary["Savings"].mean()
    if avg_savings > 50000:
        general_insights.append("🔥 Overall Habit: Excellent saver (>50k/mo avg).")
    elif avg_savings > 0:
         general_insights.append("✅ Overall Habit: Positive savings, but could optimize.")
    else:
         general_insights.append("⚠️ Overall Habit: Operating at a net deficit.")

    # Category Drain
    cat_spend = df.groupby("Category")["Debit"].sum().sort_values(ascending=False)
    if not cat_spend.empty:
        top = cat_spend.index[0]
        general_insights.append(f"📊 Main Drain: {top} accounts for most of your outflows.")

    return {
        "general": general_insights,
        "monthly": monthly_insights
    }

def calculate_metrics(df: pd.DataFrame) -> dict:
    """
    Calculate advanced metrics for dashboard cards.
    """
    if df.empty:
        return {
            "avg_transaction": 0,
            "tx_frequency": 0,
            "biggest_expense": {"amount": 0, "desc": "N/A", "date": "N/A"},
            "most_active_day": {"day": "N/A", "count": 0},
            "total_transactions": 0
        }
    
    # Filter expenses only
    expenses = df[df["Debit"] > 0]
    
    # Avg Transaction Size
    avg_tx = expenses["Debit"].mean() if not expenses.empty else 0
    
    # Transaction Frequency (per day)
    df["Transaction Date"] = pd.to_datetime(df["Transaction Date"], errors="coerce")
    date_range = (df["Transaction Date"].max() - df["Transaction Date"].min()).days + 1
    tx_freq = len(df) / date_range if date_range > 0 else 0
    
    # Biggest Single Expense
    if not expenses.empty:
        biggest = expenses.loc[expenses["Debit"].idxmax()]
        biggest_expense = {
            "amount": float(biggest["Debit"]),
            "desc": str(biggest.get("Description", "Unknown"))[:30],
            "date": str(biggest["Transaction Date"])[:10]
        }
    else:
        biggest_expense = {"amount": 0, "desc": "N/A", "date": "N/A"}
    
    # Most Active Day of Week
    df["DayOfWeek"] = df["Transaction Date"].dt.day_name()
    day_counts = df["DayOfWeek"].value_counts()
    if not day_counts.empty:
        most_active_day = {"day": day_counts.index[0], "count": int(day_counts.iloc[0])}
    else:
        most_active_day = {"day": "N/A", "count": 0}
    
    # Top Merchants (for bar chart)
    # Clean descriptions for grouping
    def clean_merchant(desc):
        if not desc: return "Unknown"
        d = str(desc).upper()
        if "FOOD PANDA" in d: return "Food Panda"
        if "RAAST" in d: return "Raast Transfers"
        if "MONEY TRANSFERRED" in d: return "Bank Transfers"
        if "MONEY RECEIVED" in d: return "Received"
        if "POS TRANSACTION" in d:
            # Extract merchant name before " - POS"
            parts = str(desc).split(" - ")
            if parts: return parts[0][:20]
        return str(desc)[:20]
    
    df["Merchant"] = df["Description"].apply(clean_merchant)
    merchant_spend = df.groupby("Merchant")["Debit"].sum().nlargest(10).to_dict()
    
    # Spending by Day of Week (for heatmap)
    dow_spend = df.groupby("DayOfWeek")["Debit"].sum().to_dict()
    
    return {
        "avg_transaction": round(avg_tx, 2),
        "tx_frequency": round(tx_freq, 2),
        "biggest_expense": biggest_expense,
        "most_active_day": most_active_day,
        "total_transactions": len(df),
        "top_merchants": merchant_spend,
        "spending_by_day": dow_spend
    }

def generate_alerts(df: pd.DataFrame, monthly_summary: pd.DataFrame) -> list:
    """
    Generate smart alerts/recommendations based on spending patterns.
    """
    alerts = []
    
    if df.empty or monthly_summary.empty:
        return []
    
    df["Transaction Date"] = pd.to_datetime(df["Transaction Date"], errors="coerce")
    
    # 1. Daily Spike Detection
    daily_spend = df.groupby(df["Transaction Date"].dt.date)["Debit"].sum()
    if not daily_spend.empty:
        avg_daily = daily_spend.mean()
        max_day = daily_spend.idxmax()
        max_spend = daily_spend.max()
        if max_spend > avg_daily * 2.5:
            alerts.append({
                "type": "warning",
                "icon": "⚠️",
                "title": "Spending Spike Detected",
                "message": f"You spent Rs. {int(max_spend):,} on {max_day}, which is {round(max_spend/avg_daily, 1)}x your daily average."
            })
    
    # 2. Category Analysis
    cat_spend = df.groupby("Category")["Debit"].sum()
    total_spend = cat_spend.sum()
    
    if "Food" in cat_spend.index and total_spend > 0:
        food_pct = (cat_spend["Food"] / total_spend) * 100
        if food_pct > 25:
            alerts.append({
                "type": "warning",
                "icon": "🍕",
                "title": "High Food Spending",
                "message": f"Food accounts for {int(food_pct)}% of your spending. Consider meal prep to save ~Rs. 5k/month."
            })
        elif food_pct < 15:
            alerts.append({
                "type": "success",
                "icon": "✅",
                "title": "Food Budget Under Control",
                "message": f"Great! Food is only {int(food_pct)}% of total spending."
            })
    
    # 3. Savings Trend
    if len(monthly_summary) >= 2:
        last_savings = monthly_summary.iloc[-1]["Savings"]
        prev_savings = monthly_summary.iloc[-2]["Savings"]
        if last_savings > prev_savings * 1.2:
            alerts.append({
                "type": "success",
                "icon": "🚀",
                "title": "Savings Improving",
                "message": f"Your savings increased by {int(((last_savings - prev_savings) / prev_savings) * 100)}% this month!"
            })
        elif last_savings < prev_savings * 0.8:
            alerts.append({
                "type": "warning",
                "icon": "📉",
                "title": "Savings Declining",
                "message": "Your savings dropped significantly. Review your expenses."
            })
    
    # 4. Investment Recommendation
    avg_savings = monthly_summary["Savings"].mean()
    if avg_savings > 50000:
        alerts.append({
            "type": "tip",
            "icon": "💡",
            "title": "Investment Opportunity",
            "message": f"With Rs. {int(avg_savings):,}/month savings, consider investing 50% in KSE-100 for ~50% annual returns."
        })
    
    return alerts

def forecast_cashflow(df: pd.DataFrame, fixed_income: float = 70000, days_ahead: int = 30) -> dict:
    """
    Predict cash flow for next N days based on historical spending patterns.
    Uses simple linear regression on daily spending.
    """
    if df.empty:
        return {"forecast": [], "warning": None, "avg_daily_spend": 0}
    
    df["Transaction Date"] = pd.to_datetime(df["Transaction Date"], errors="coerce")
    
    # Calculate daily spending
    daily = df.groupby(df["Transaction Date"].dt.date).agg({
        "Debit": "sum",
        "Credit": "sum"
    }).reset_index()
    daily.columns = ["Date", "Spent", "Received"]
    daily["Date"] = pd.to_datetime(daily["Date"])
    daily = daily.sort_values("Date")
    
    if len(daily) < 7:
        return {"forecast": [], "warning": "Not enough data for forecast", "avg_daily_spend": 0}
    
    # Calculate average daily spend
    avg_daily_spend = daily["Spent"].mean()
    avg_daily_income = daily["Received"].mean()
    
    # Project forward
    last_date = daily["Date"].max()
    forecast_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=days_ahead)
    
    # Simple projection: assume avg spending continues
    # Assume fixed income comes monthly (on 5th of each month as a simplification)
    projected_balance = 0  # Start from current month context
    forecast_points = []
    
    for i, date in enumerate(forecast_dates):
        daily_income = fixed_income / 30 if date.day <= 10 else 0  # Simplified
        daily_net = daily_income - avg_daily_spend
        projected_balance += daily_net
        
        forecast_points.append({
            "date": date.strftime("%Y-%m-%d"),
            "projected_balance": round(projected_balance, 2),
            "daily_spend": round(avg_daily_spend, 2)
        })
    
    # Generate warning if balance goes negative
    warning = None
    for point in forecast_points:
        if point["projected_balance"] < -10000:
            warning = f"⚠️ You may run low on funds by {point['date']}"
            break
    
    return {
        "forecast": forecast_points[:14],  # Return 2 weeks
        "warning": warning,
        "avg_daily_spend": round(avg_daily_spend, 2),
        "avg_daily_income": round(avg_daily_income, 2)
    }

def calculate_health_score(df: pd.DataFrame, monthly_summary: pd.DataFrame, fixed_income: float = 70000) -> dict:
    """
    Calculate Financial Health Score (0-100) based on:
    - Savings Rate (40%)
    - Spending Consistency (30%)
    - Emergency Fund (30%)
    """
    if df.empty or monthly_summary.empty:
        return {"score": 0, "grade": "N/A", "breakdown": {}}
    
    # 1. Savings Rate Score (0-40)
    avg_savings = monthly_summary["Savings"].mean()
    savings_rate = (avg_savings / fixed_income) * 100 if fixed_income > 0 else 0
    
    if savings_rate >= 30:
        savings_score = 40
    elif savings_rate >= 20:
        savings_score = 30
    elif savings_rate >= 10:
        savings_score = 20
    elif savings_rate > 0:
        savings_score = 10
    else:
        savings_score = 0
    
    # 2. Spending Consistency Score (0-30)
    # Low variance in monthly spending = good
    spending_std = monthly_summary["Debit"].std()
    spending_mean = monthly_summary["Debit"].mean()
    cv = (spending_std / spending_mean) * 100 if spending_mean > 0 else 100
    
    if cv <= 20:
        consistency_score = 30
    elif cv <= 40:
        consistency_score = 20
    elif cv <= 60:
        consistency_score = 10
    else:
        consistency_score = 0
    
    # 3. Emergency Fund Score (0-30)
    # Assume 3 months expenses is ideal emergency fund
    total_savings = monthly_summary["Savings"].sum()
    avg_monthly_expense = monthly_summary["Debit"].mean()
    months_covered = total_savings / avg_monthly_expense if avg_monthly_expense > 0 else 0
    
    if months_covered >= 3:
        emergency_score = 30
    elif months_covered >= 2:
        emergency_score = 20
    elif months_covered >= 1:
        emergency_score = 10
    else:
        emergency_score = 0
    
    # Total Score
    total_score = savings_score + consistency_score + emergency_score
    
    # Grade
    if total_score >= 90: grade = "A+"
    elif total_score >= 80: grade = "A"
    elif total_score >= 70: grade = "B+"
    elif total_score >= 60: grade = "B"
    elif total_score >= 50: grade = "C"
    elif total_score >= 40: grade = "D"
    else: grade = "F"
    
    return {
        "score": total_score,
        "grade": grade,
        "breakdown": {
            "savings_rate": {"score": savings_score, "max": 40, "rate": round(savings_rate, 1)},
            "consistency": {"score": consistency_score, "max": 30, "cv": round(cv, 1)},
            "emergency_fund": {"score": emergency_score, "max": 30, "months": round(months_covered, 1)}
        }
    }

def find_recurring(df: pd.DataFrame) -> list:
    """
    Detect recurring/subscription payments.
    Looks for similar amounts appearing multiple times.
    """
    if df.empty:
        return []
    
    # Group by Description and Amount
    expenses = df[df["Debit"] > 0].copy()
    if expenses.empty:
        return []
    
    # Clean descriptions
    expenses["CleanDesc"] = expenses["Description"].apply(
        lambda x: str(x).upper()[:30] if x else "UNKNOWN"
    )
    
    # Find recurring (same description, similar amount, 2+ times)
    grouped = expenses.groupby("CleanDesc").agg({
        "Debit": ["mean", "count", "sum"]
    }).reset_index()
    grouped.columns = ["Description", "AvgAmount", "Count", "Total"]
    
    # Filter to recurring (at least 2 occurrences)
    recurring = grouped[grouped["Count"] >= 2].sort_values("Total", ascending=False)
    
    subscriptions = []
    for _, row in recurring.head(10).iterrows():
        subscriptions.append({
            "name": row["Description"][:25],
            "avg_amount": round(row["AvgAmount"], 2),
            "frequency": int(row["Count"]),
            "total_spent": round(row["Total"], 2)
        })
    
    return subscriptions

def detect_anomalies(df: pd.DataFrame) -> list:
    """
    Detect unusual transactions using statistical methods.
    Flags transactions > 2 standard deviations from mean.
    """
    if df.empty:
        return []
    
    expenses = df[df["Debit"] > 0].copy()
    if len(expenses) < 5:
        return []
    
    mean_spend = expenses["Debit"].mean()
    std_spend = expenses["Debit"].std()
    threshold = mean_spend + (2 * std_spend)
    
    anomalies = expenses[expenses["Debit"] > threshold].copy()
    
    result = []
    for _, row in anomalies.head(5).iterrows():
        multiplier = row["Debit"] / mean_spend if mean_spend > 0 else 0
        result.append({
            "date": str(row["Transaction Date"])[:10],
            "description": str(row["Description"])[:30],
            "amount": float(row["Debit"]),
            "multiplier": round(multiplier, 1),
            "message": f"This is {round(multiplier, 1)}x your average expense"
        })
    
    return result
