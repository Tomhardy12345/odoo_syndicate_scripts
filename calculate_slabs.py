import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re

def main():
    folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
    f1 = os.path.join(folder, "Journal Entry (account.move).xlsx")
    f2 = os.path.join(folder, "الانشطة القديمة 2024.xlsx")
    output_file = os.path.join(folder, "calculated_invoice_lines_odoo_corrected.xlsx")

    print("Loading Excel files... This may take a moment.")
    try:
        df1 = pd.read_excel(f1)
        df2 = pd.read_excel(f2)
        print("Excel files loaded successfully!")
    except Exception as e:
        print(f"Error loading files: {e}")
        return

    # 1. Forward-fill invoice number (عدد) and partner name in df2
    df2['عدد'] = df2['عدد'].ffill()
    df2['اسم عرض شريك الفاتورة'] = df2['اسم عرض شريك الفاتورة'].ffill()

    # 2. Build graduation year lookup dictionary from df1
    grad_year_lookup = {}
    for idx, row in df1.iterrows():
        num = row['Number']
        grad_val = row['Partner/Graduation Date']
        if pd.notnull(num) and pd.notnull(grad_val):
            try:
                if isinstance(grad_val, pd.Timestamp):
                    year = grad_val.year
                else:
                    dt = pd.to_datetime(grad_val)
                    year = dt.year
                grad_year_lookup[num] = year
            except:
                pass

    # 3. Extract years paid from df2 descriptions
    inv_pattern = re.compile(r'INV/\d{4}/\d+')
    year_pattern = re.compile(r'\b(19\d{2}|20\d{2})\b')

    invoice_years = {}
    for idx, row in df2.iterrows():
        inv_num = row['عدد']
        desc = str(row['بنود الفاتورة'])
        if pd.isnull(inv_num) or pd.isnull(row['بنود الفاتورة']):
            continue
        
        # Clean description by removing invoice number
        clean_desc = inv_pattern.sub('', desc)
        # Find all 4-digit years in description
        years = [int(y) for y in year_pattern.findall(clean_desc)]
        
        if len(years) == 1:
            yr = years[0]
            if inv_num not in invoice_years:
                invoice_years[inv_num] = {yr}
            else:
                invoice_years[inv_num].add(yr)
        elif len(years) >= 2:
            start_yr = min(years)
            end_yr = max(years)
            # Verify range is reasonable (<= 40 years)
            if 0 < (end_yr - start_yr) <= 40:
                year_range_set = set(range(start_yr, end_yr + 1))
                if inv_num not in invoice_years:
                    invoice_years[inv_num] = year_range_set
                else:
                    invoice_years[inv_num].update(year_range_set)

    # 4. Generate Odoo invoice lines based on slabs
    odoo_lines = []
    skipped_no_grad = 0
    skipped_no_years = 0
    processed_count = 0

    # We iterate over df1 invoices
    for inv_num in df1['Number'].dropna().unique():
        grad_year = grad_year_lookup.get(inv_num)
        years_set = invoice_years.get(inv_num)

        if not grad_year:
            skipped_no_grad += 1
            continue
        
        if not years_set:
            skipped_no_years += 1
            continue

        # Sort years
        sorted_years = sorted(list(years_set))
        
        # Partition years into slabs
        slabs = {
            100: [], # Slab 1: years 1-2
            140: [], # Slab 2: years 3-5
            200: [], # Slab 3: years 6-14
            250: []  # Slab 4: years 15+
        }

        for yr in sorted_years:
            # Under new rule: subscription starts 1 year AFTER graduation
            # e.g., Graduation 2012 -> first subscription year is 2013 (membership_year = 1)
            membership_year = yr - grad_year
            
            if membership_year <= 0:
                # No subscription owed for graduation year or years prior
                continue
            elif 1 <= membership_year <= 2:
                slabs[100].append(yr)
            elif 3 <= membership_year <= 5:
                slabs[140].append(yr)
            elif 6 <= membership_year <= 14:
                slabs[200].append(yr)
            else:
                slabs[250].append(yr)

        # Create Odoo import lines
        for price, years_list in slabs.items():
            if len(years_list) > 0:
                years_str = ", ".join(map(str, sorted(years_list)))
                product_name = f"اشتراك نقابة عامة {price}"
                line_desc = f"{product_name} (السنوات: {years_str})"
                
                odoo_lines.append({
                    "move_id/name": inv_num,
                    "invoice_line_ids/product_id/name": product_name,
                    "invoice_line_ids/quantity": len(years_list),
                    "invoice_line_ids/price_unit": price,
                    "invoice_line_ids/name": line_desc
                })

        processed_count += 1

    # 5. Export to Excel
    print(f"\nProcessing Statistics:")
    print(f"Total Unique Invoices Evaluated: {len(df1['Number'].dropna().unique())}")
    print(f"Successfully Processed: {processed_count}")
    print(f"Skipped (No Graduation Date): {skipped_no_grad}")
    print(f"Skipped (No Years Paid Range found): {skipped_no_years}")
    print(f"Total Invoice Lines Generated: {len(odoo_lines)}")

    if len(odoo_lines) > 0:
        df_out = pd.DataFrame(odoo_lines)
        df_out.to_excel(output_file, index=False)
        print(f"\nCalculated Odoo invoice lines successfully written to:\n{output_file}")
    else:
        print("\nWarning: No invoice lines were generated.")

if __name__ == '__main__':
    main()
