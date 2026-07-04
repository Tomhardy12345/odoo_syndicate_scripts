import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)
df['عدد'] = df['عدد'].ffill()

unique_descs = df['بنود الفاتورة'].dropna().unique()

print("Total unique descriptions:", len(unique_descs))

# Let's count different patterns
pattern_range = r'\d{4}\s*:\s*\d{4}'
pattern_dash = r'\d{4}\s*-\s*\d{4}'
pattern_single_year = r'(?<!\d)\d{4}(?!\d)'

count_range = 0
count_dash = 0
count_single = 0

sample_range = []
sample_dash = []
sample_single = []

for d in unique_descs:
    d_str = str(d)
    if re.search(pattern_range, d_str):
        count_range += 1
        if len(sample_range) < 10:
            sample_range.append(d_str)
    elif re.search(pattern_dash, d_str):
        count_dash += 1
        if len(sample_dash) < 10:
            sample_dash.append(d_str)
    elif re.search(pattern_single_year, d_str):
        count_single += 1
        if len(sample_single) < 10:
            sample_single.append(d_str)

print(f"\nPattern YYYY : YYYY count: {count_range}")
print("Samples:", sample_range)

print(f"\nPattern YYYY - YYYY count: {count_dash}")
print("Samples:", sample_dash)

print(f"\nPattern Single YYYY count: {count_single}")
print("Samples:", sample_single)
