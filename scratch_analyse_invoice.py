import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os

folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
f1 = os.path.join(folder, "Journal Entry (account.move).xlsx")
f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")

df1 = pd.read_excel(f1)
df2 = pd.read_excel(f2)

# Print info for INV/2024/10072
inv_num = "INV/2024/10072"
print(f"=== Details for {inv_num} in Journal Entry ===")
print(df1[df1['Number'] == inv_num].to_dict(orient="records"))

print(f"\n=== Details for {inv_num} in Activities Sheet ===")
sub_df2 = df2[df2['عدد'] == inv_num]
for idx, row in sub_df2.iterrows():
    # Only keep fields with actual values
    clean_row = {k: v for k, v in row.to_dict().items() if pd.notnull(v)}
    print(f"Row {idx}: {clean_row}")

# Let's find other invoices to see how many have the year pattern in their lines
print("\n=== Sample of invoices with Year Ranges in 'بنود الفاتورة' ===")
pattern = r'(\d{4})\s*:\s*(\d{4})'
matching_rows = df2[df2['بنود الفاتورة'].astype(str).str.contains(pattern, regex=True, na=False)]
print(f"Found {len(matching_rows)} lines with year ranges.")
sample_invs = matching_rows['عدد'].dropna().unique()[:5]
for inv in sample_invs:
    print(f"\nInvoice: {inv}")
    rows = df2[df2['عدد'] == inv]
    for idx, row in rows.iterrows():
        clean_row = {k: v for k, v in row.to_dict().items() if pd.notnull(v)}
        print(f"  Line: {clean_row.get('بنود الفاتورة')} | Amount: {clean_row.get('الإجمالي') or clean_row.get('المجموع بالعملة الموقّع عليها')}")
