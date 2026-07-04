import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
print("Total rows loaded:", len(df))

# Let's drop completely empty rows or clean them
print("\n--- Columns in File 2 ---")
print(df.columns.tolist())

print("\n--- Sample descriptions in 'بنود الفاتورة' (Invoice Lines) ---")
# Print non-null unique invoice line values containing numbers or years
lines_with_vals = df['بنود الفاتورة'].dropna().unique()
count = 0
for val in lines_with_vals:
    val_str = str(val)
    # Check if there is a number or year-like pattern (e.g. 2000, 1999)
    if re.search(r'\d{4}', val_str) or "سنة" in val_str or "عام" in val_str or "من" in val_str:
        print(repr(val_str))
        count += 1
        if count >= 30:
            break
