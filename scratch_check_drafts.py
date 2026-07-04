import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
print("Unique values in 'الحالة' (Status):")
print(df['الحالة'].dropna().unique())

print("\nCounts of statuses:")
print(df['الحالة'].value_counts(dropna=False))
