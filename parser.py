import pandas as pd
import pdfplumber
from datetime import datetime
import re

print("LOADING UPDATED PARSER V3 (PDFPLUMBER)")

def extract_data(filepath: str) -> pd.DataFrame:
    all_rows = []
    
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            table = page.extract_table()
            if table:
                all_rows.extend(table)

    if not all_rows:
        return pd.DataFrame()

    # Convert to DataFrame
    df = pd.DataFrame(all_rows)
    
    # Auto-detect Header
    header_idx = -1
    for i, row in df.iterrows():
        # Check if row contains expected headers
        row_str = " ".join([str(x) for x in row.values]).lower()
        if "date" in row_str and "description" in row_str:
            header_idx = i
            break
            
    if header_idx != -1:
        df.columns = df.iloc[header_idx]
        df = df.iloc[header_idx+1:].reset_index(drop=True)
        
    # Standardize Columns
    # Expected: "Transaction Date", "Description", "Debit", "Credit", "Available Balance"
    # Map to: "Transaction Date", "Description", "Debit", "Credit", "Balance"
    
    col_map = {}
    for col in df.columns:
        c_lower = str(col).lower()
        if "date" in c_lower: col_map[col] = "Transaction Date"
        elif "description" in c_lower or "particulars" in c_lower: col_map[col] = "Description"
        elif "debit" in c_lower: col_map[col] = "Debit"
        elif "credit" in c_lower: col_map[col] = "Credit"
        elif "balance" in c_lower: col_map[col] = "Balance"
        
    df = df.rename(columns=col_map)
    
    # Cleanup Data
    def clean_currency(x):
        if not x or pd.isna(x) or str(x).strip() == "": return 0.0
        # Remove commas and non-numeric chars except dot
        s = str(x).replace(",", "").strip()
        try:
            return float(s)
        except:
            return 0.0

    df["Debit"] = df["Debit"].apply(clean_currency)
    df["Credit"] = df["Credit"].apply(clean_currency)
    df["Balance"] = df["Balance"].apply(clean_currency)
    
    # Clean Date (Year logic might still be needed if year is missing?)
    # "Mon Dec 01" -> Add Year.
    # We can reuse the year detection from before or default to 2025/2026.
    # Let's try to extract year from the PDF text if available, or infer it.
    
    # Re-reading text for year
    # Optimization: Just read first page text for "From Date"
    start_year = datetime.now().year
    with pdfplumber.open(filepath) as pdf:
         first_page_text = pdf.pages[0].extract_text()
         date_match = re.search(r"From Date\s*:\s*(\d{2})/(\d{2})/(\d{4})", first_page_text)
         if date_match:
             start_year = int(date_match.group(3))
             
    # Apply Year Logic
    # Assume chronological order.
    # If Month(i) < Month(i-1), Year++
    
    # Parse "Mon Dec 01"
    # Need to parse month name.
    month_map = {
        "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
        "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
    }
    
    final_dates = []
    prev_month = -1
    year_offset = 0
    
    for idx, row in df.iterrows():
        raw_date = str(row["Transaction Date"])
        # Format: "Mon Dec 01" or "01/12/2025" logic depending on PDF. 
        # The test output showed "Mon Dec 01".
        
        parts = raw_date.split()
        if len(parts) >= 3:
            # Mon, Dec, 01
            mon_str = parts[1]
            day_str = parts[2]
            mon_num = month_map.get(mon_str, 1)
            
            if prev_month != -1:
                if mon_num < prev_month:
                    year_offset += 1
            prev_month = mon_num
            
            curr_year = start_year + year_offset
            iso_date = f"{curr_year}-{mon_num:02d}-{int(day_str):02d}"
            final_dates.append(iso_date)
        else:
            # Fallback
            final_dates.append(raw_date)

    df["Transaction Date"] = final_dates
    
    # Drop empty rows
    df = df[(df["Debit"] != 0) | (df["Credit"] != 0)]
    
    return df
