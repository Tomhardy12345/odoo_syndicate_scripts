import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
df['عدد'] = df['عدد'].ffill()

inv_pattern = re.compile(r'INV/\d{4}/\d+')
year_pattern = re.compile(r'\b(19\d{2}|20\d{2})\b')

results_single = []
results_range = []

for idx, row in df.iterrows():
    desc = str(row['بنود الفاتورة'])
    if pd.isnull(row['بنود الفاتورة']):
        continue
    
    clean_desc = inv_pattern.sub('', desc)
    years = [int(y) for y in year_pattern.findall(clean_desc)]
    
    if len(years) == 1:
        yr = years[0]
        results_single.append({
            "invoice": row['عدد'],
            "original_desc": desc,
            "extracted_range": (yr, yr)
        })
    elif len(years) >= 2:
        start_yr = min(years)
        end_yr = max(years)
        if 0 < (end_yr - start_yr) <= 40:
            results_range.append({
                "invoice": row['عدد'],
                "original_desc": desc,
                "extracted_range": (start_yr, end_yr)
            })

print(f"Total rows: {len(df)}")
print(f"Ranges extracted (2+ years): {len(results_range)}")
print(f"Single years extracted: {len(results_single)}")

print("\n--- Sample Single Years ---")
for r in results_single[:20]:
    print(f"Inv: {r['invoice']} | Desc: {repr(r['original_desc'])} -> Range: {r['extracted_range']}")
