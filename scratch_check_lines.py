import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df = pd.read_excel(f2)

# Find the exact rows for INV/2024/10072, INV/2024/10071, INV/2024/10070
target_invs = ["INV/2024/10072", "INV/2024/10071", "INV/2024/10070"]

# We will search for where the ffill would assign the invoice numbers
df['عدد_filled'] = df['عدد'].ffill()

for inv in target_invs:
    print(f"\n=====================================")
    print(f"RAW LINES FOR {inv}")
    print(f"=====================================")
    sub_df = df[df['عدد_filled'] == inv]
    
    # Print each column that has at least one non-null value in the group
    cols_to_print = []
    for col in sub_df.columns:
        if sub_df[col].notnull().any():
            cols_to_print.append(col)
            
    print("Relevant Columns:", cols_to_print)
    print(sub_df[cols_to_print].to_string())
