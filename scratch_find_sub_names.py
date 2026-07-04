import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
unique_lines = df['بنود الفاتورة'].dropna().unique()

print("--- Unique subscription lines found ---")
sub_lines = [l for l in unique_lines if "اشتراك" in str(l) or "Subscription" in str(l) or "شريحة" in str(l) or "شريحه" in str(l)]
for sl in sub_lines[:40]:
    print(repr(sl))
