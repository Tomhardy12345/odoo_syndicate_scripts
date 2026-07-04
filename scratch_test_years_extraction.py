import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
df['عدد'] = df['عدد'].ffill()

# Regex to strip invoice numbers
inv_pattern = re.compile(r'INV/\d{4}/\d+')
# Regex to find 4-digit years
year_pattern = re.compile(r'\b(19\d{2}|20\d{2})\b')

results = []
for idx, row in df.iterrows():
    desc = str(row['بنود الفاتورة'])
    if pd.isnull(row['بنود الفاتورة']):
        continue
    
    # Strip invoice number
    clean_desc = inv_pattern.sub('', desc)
    
    # Find all 4-digit years
    years = [int(y) for y in year_pattern.findall(clean_desc)]
    
    if len(years) >= 2:
        start_yr = min(years)
        end_yr = max(years)
        # Verify it looks like a range (end_yr > start_yr and range is reasonable, e.g. <= 40 years)
        if 0 < (end_yr - start_yr) <= 40:
            results.append({
                "invoice": row['عدد'],
                "original_desc": desc,
                "clean_desc": clean_desc.strip(),
                "extracted_range": (start_yr, end_yr),
                "years_count": end_yr - start_yr + 1
            })

print(f"Extracted {len(results)} year ranges using robust logic.")
print("\n--- Sample Extractions ---")
for r in results[:20]:
    print(f"Inv: {r['invoice']} | Desc: {repr(r['original_desc'])} -> Range: {r['extracted_range']} ({r['years_count']} years)")
