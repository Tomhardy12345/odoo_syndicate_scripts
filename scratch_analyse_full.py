import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f1 = os.path.join(folder, "Journal Entry (account.move).xlsx")
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df1 = pd.read_excel(f1)
df2 = pd.read_excel(f2)

# ffill grouped columns in df2
df2['عدد'] = df2['عدد'].ffill()
df2['اسم عرض شريك الفاتورة'] = df2['اسم عرض شريك الفاتورة'].ffill()

# Create lookup dict for graduation date from df1
# Column 'Number' is the invoice number, 'Partner/Graduation Date' is graduation date
grad_date_lookup = {}
for idx, row in df1.iterrows():
    num = row['Number']
    grad_val = row['Partner/Graduation Date']
    if pd.notnull(num) and pd.notnull(grad_val):
        # Extract year
        try:
            if isinstance(grad_val, pd.Timestamp):
                year = grad_val.year
            else:
                # Try parsing
                dt = pd.to_datetime(grad_val)
                year = dt.year
            grad_date_lookup[num] = year
        except Exception as e:
            pass

print(f"Total invoices in df1: {len(df1)}")
print(f"Invoices with graduation year: {len(grad_date_lookup)}")

# Now find year ranges in df2
pattern = r'(\d{4})\s*:\s*(\d{4})'
regex = re.compile(pattern)

invoice_years = {}
for idx, row in df2.iterrows():
    inv_num = row['عدد']
    line_desc = str(row['بنود الفاتورة'])
    
    if pd.isnull(inv_num) or pd.isnull(row['بنود الفاتورة']):
        continue
        
    match = regex.search(line_desc)
    if match:
        start_yr = int(match.group(1))
        end_yr = int(match.group(2))
        
        # In case there are multiple lines with ranges, keep the widest or last
        if inv_num not in invoice_years:
            invoice_years[inv_num] = (start_yr, end_yr)
        else:
            prev_start, prev_end = invoice_years[inv_num]
            invoice_years[inv_num] = (min(prev_start, start_yr), max(prev_end, end_yr))

print(f"Total invoices with year ranges: {len(invoice_years)}")

# Match them
matched = 0
not_matched_grad = 0
not_matched_years = 0

sample_matches = []

for inv_num in df1['Number'].dropna().unique():
    has_grad = inv_num in grad_date_lookup
    has_years = inv_num in invoice_years
    
    if has_grad and has_years:
        matched += 1
        if len(sample_matches) < 5:
            sample_matches.append({
                "invoice": inv_num,
                "grad_year": grad_date_lookup[inv_num],
                "years_paid": invoice_years[inv_num]
            })
    elif not has_grad and has_years:
        not_matched_grad += 1
    elif has_grad and not has_years:
        not_matched_years += 1

print(f"Matched (has both): {matched}")
print(f"Missing graduation year but has year range: {not_matched_grad}")
print(f"Has graduation year but missing year range: {not_matched_years}")

print("\n--- Sample Matched Invoices ---")
for sm in sample_matches:
    print(sm)
