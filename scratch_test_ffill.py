import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)

# Forward fill grouped columns
df['عدد'] = df['عدد'].ffill()
df['اسم عرض شريك الفاتورة'] = df['اسم عرض شريك الفاتورة'].ffill()

# Search for year ranges
pattern = r'(\d{4})\s*:\s*(\d{4})'
matching_rows = df[df['بنود الفاتورة'].astype(str).str.contains(pattern, regex=True, na=False)]

print(f"Total rows in sheet: {len(df)}")
print(f"Total matching rows with year ranges: {len(matching_rows)}")

sample_invs = matching_rows['عدد'].dropna().unique()[:10]
print("\n--- Invoice Samples with ffill() ---")
for inv in sample_invs:
    print(f"\nInvoice: {inv}")
    rows = df[df['عدد'] == inv]
    for idx, row in rows.iterrows():
        clean_row = {k: v for k, v in row.to_dict().items() if pd.notnull(v)}
        print(f"  Line: {clean_row.get('بنود الفاتورة')} | Amount: {clean_row.get('المبلغ دون الضريبة غير موقّع') or clean_row.get('الإجمالي')}")
