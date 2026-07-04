import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f1 = os.path.join(folder, "Journal Entry (account.move).xlsx")
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

print("--- File 1: Journal Entry (account.move).xlsx ---")
try:
    xls1 = pd.ExcelFile(f1)
    print("Sheets in File 1:", xls1.sheet_names)
    df1 = pd.read_excel(xls1, sheet_name=xls1.sheet_names[0], nrows=5)
    print("Columns:", df1.columns.tolist())
    print("First 2 rows:")
    for idx, row in df1.iterrows():
        print(f"Row {idx}: {row.to_dict()}")
except Exception as e:
    print("Error reading File 1:", e)

print("\n--- File 2: الانشطة القديمة 2024.xlsx ---")
try:
    xls2 = pd.ExcelFile(f2)
    print("Sheets in File 2:", xls2.sheet_names)
    df2 = pd.read_excel(xls2, sheet_name=xls2.sheet_names[0], nrows=5)
    print("Columns:", df2.columns.tolist())
    print("First 2 rows:")
    for idx, row in df2.iterrows():
        print(f"Row {idx}: {row.to_dict()}")
except Exception as e:
    print("Error reading File 2:", e)
