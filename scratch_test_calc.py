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

# Create lookup dict for graduation date from df1
grad_date_lookup = {}
for idx, row in df1.iterrows():
    num = row['Number']
    grad_val = row['Partner/Graduation Date']
    if pd.notnull(num) and pd.notnull(grad_val):
        try:
            if isinstance(grad_val, pd.Timestamp):
                year = grad_val.year
            else:
                dt = pd.to_datetime(grad_val)
                year = dt.year
            grad_date_lookup[num] = year
        except:
            pass

# Find year ranges in df2 using the robust regex
inv_pattern = re.compile(r'INV/\d{4}/\d+')
year_pattern = re.compile(r'\b(19\d{2}|20\d{2})\b')

invoice_years = {}
for idx, row in df2.iterrows():
    inv_num = row['عدد']
    desc = str(row['بنود الفاتورة'])
    if pd.isnull(inv_num) or pd.isnull(row['بنود الفاتورة']):
        continue
    
    clean_desc = inv_pattern.sub('', desc)
    years = [int(y) for y in year_pattern.findall(clean_desc)]
    
    if len(years) == 1:
        yr = years[0]
        if inv_num not in invoice_years:
            invoice_years[inv_num] = (yr, yr)
        else:
            prev_s, prev_e = invoice_years[inv_num]
            invoice_years[inv_num] = (min(prev_s, yr), max(prev_e, yr))
    elif len(years) >= 2:
        start_yr = min(years)
        end_yr = max(years)
        if 0 < (end_yr - start_yr) <= 40:
            if inv_num not in invoice_years:
                invoice_years[inv_num] = (start_yr, end_yr)
            else:
                prev_s, prev_e = invoice_years[inv_num]
                invoice_years[inv_num] = (min(prev_s, start_yr), max(prev_e, end_yr))

# Run calculations and aggregate results
slab1_total_years = 0
slab2_total_years = 0
slab3_total_years = 0
slab4_total_years = 0
out_of_bounds_count = 0

sample_calculations = []

for inv_num, grad_year in grad_date_lookup.items():
    if inv_num not in invoice_years:
        continue
    
    start_yr, end_yr = invoice_years[inv_num]
    
    # Slabs for this invoice
    s1, s2, s3, s4 = 0, 0, 0, 0
    
    for yr in range(start_yr, end_yr + 1):
        membership_year = yr - grad_year + 1
        
        if membership_year <= 0:
            # Out of bounds (e.g. before graduation)
            out_of_bounds_count += 1
            s1 += 1 # Default to Slab 1 or keep track
        elif 1 <= membership_year <= 2:
            s1 += 1
        elif 3 <= membership_year <= 5:
            s2 += 1
        elif 6 <= membership_year <= 14:
            s3 += 1
        else:
            s4 += 1
            
    slab1_total_years += s1
    slab2_total_years += s2
    slab3_total_years += s3
    slab4_total_years += s4
    
    if len(sample_calculations) < 5:
        sample_calculations.append({
            "invoice": inv_num,
            "grad_year": grad_year,
            "range": (start_yr, end_yr),
            "slab1": s1,
            "slab2": s2,
            "slab3": s3,
            "slab4": s4,
            "total_computed_amount": s1*100 + s2*140 + s3*200 + s4*250
        })

print("\n--- Slab Sump Up ---")
print(f"Slab 1 (100 EGP) total years: {slab1_total_years}")
print(f"Slab 2 (140 EGP) total years: {slab2_total_years}")
print(f"Slab 3 (200 EGP) total years: {slab3_total_years}")
print(f"Slab 4 (250 EGP) total years: {slab4_total_years}")
print(f"Out of bounds years (<= 0): {out_of_bounds_count}")

print("\n--- Sample Calculations ---")
for sc in sample_calculations:
    print(sc)
