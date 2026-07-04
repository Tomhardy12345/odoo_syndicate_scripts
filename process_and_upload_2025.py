import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import re
import xmlrpc.client
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def main():
    folder_2025 = r"C:\Users\Video Editor\Downloads\New folder (4)"
    f1 = os.path.join(folder_2025, "Journal Entry (account.move) (1).xlsx")
    f2 = os.path.join(folder_2025, "الانشطة  القديمة 2025.xlsx")
    output_excel = os.path.join(folder_2025, "calculated_invoice_lines_odoo_2025.xlsx")

    print("Step 1: Loading 2025 Excel files...")
    try:
        df1 = pd.read_excel(f1)
        xl2 = pd.ExcelFile(f2)
        print("Excel files loaded successfully!")
        print("Sheets found in activities file:", xl2.sheet_names)
    except Exception as e:
        print(f"Error loading files: {e}")
        return

    # Parse and combine sheets that have the description column
    sheets_to_parse = ['Sheet1 (5)', 'Sheet1 (4)', 'Sheet1 (3)']
    df2_list = []
    for sh_name in sheets_to_parse:
        print(f"Parsing sheet: {sh_name}...")
        df_sh = xl2.parse(sh_name)
        
        # Forward fill invoice number (عدد) and partner name on each sheet individually
        df_sh['عدد'] = df_sh['عدد'].ffill()
        df_sh['اسم عرض شريك الفاتورة'] = df_sh['اسم عرض شريك الفاتورة'].ffill()
        
        df2_list.append(df_sh)
    
    df2 = pd.concat(df2_list, ignore_index=True)
    print(f"Combined data size: {len(df2)} rows.")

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
            if 0 < (end_yr - start_yr) <= 40:
                year_range_set = set(range(start_yr, end_yr + 1))
                if inv_num not in invoice_years:
                    invoice_years[inv_num] = year_range_set
                else:
                    invoice_years[inv_num].update(year_range_set)

    # 4. Generate calculated invoice lines
    calculated_lines = []
    processed_count = 0
    skipped_no_grad = 0
    skipped_no_years = 0

    unique_invoices = df1['Number'].dropna().unique()
    print(f"\nProcessing {len(unique_invoices)} unique invoices...")

    for inv_num in unique_invoices:
        grad_year = grad_year_lookup.get(inv_num)
        years_set = invoice_years.get(inv_num)

        if not grad_year:
            skipped_no_grad += 1
            continue
        
        if not years_set:
            skipped_no_years += 1
            continue

        sorted_years = sorted(list(years_set))
        
        # Partition into slabs (offset of 1 year after graduation)
        slabs = {
            100: [], # Slab 1
            140: [], # Slab 2
            200: [], # Slab 3
            250: []  # Slab 4
        }

        total_years_sum = 0
        for yr in sorted_years:
            membership_year = yr - grad_year
            if membership_year <= 0:
                continue
            elif 1 <= membership_year <= 2:
                slabs[100].append(yr)
                total_years_sum += 1
            elif 3 <= membership_year <= 5:
                slabs[140].append(yr)
                total_years_sum += 1
            elif 6 <= membership_year <= 14:
                slabs[200].append(yr)
                total_years_sum += 1
            else:
                slabs[250].append(yr)
                total_years_sum += 1

        # We only output lines if total_years_sum > 0
        if total_years_sum > 0:
            # 1. Add General Syndicate Subscription lines (with price unit = 0.0 directly)
            for price, years_list in slabs.items():
                if len(years_list) > 0:
                    years_str = ", ".join(map(str, sorted(years_list)))
                    product_name = f"اشتراك نقابة عامة {price}"
                    line_desc = f"{product_name} (السنوات: {years_str})"
                    
                    calculated_lines.append({
                        "move_id/name": inv_num,
                        "product_name": product_name,
                        "quantity": len(years_list),
                        "price_unit": 0.0,
                        "description": line_desc
                    })
            
            # 2. Add Alexandria Branch line (with quantity = total_years_sum and price unit = 0.0!)
            calculated_lines.append({
                "move_id/name": inv_num,
                "product_name": "اشتراك نقابة فرعية 50",
                "quantity": total_years_sum,
                "price_unit": 0.0,
                "description": "اشتراك نقابة صيادلة الإسكندرية 50"
            })

        processed_count += 1

    print(f"Calculation Statistics:")
    print(f"Total Unique Invoices Evaluated: {len(unique_invoices)}")
    print(f"Successfully Calculated: {processed_count}")
    print(f"Skipped (No Graduation Date): {skipped_no_grad}")
    print(f"Skipped (No Years Paid Range found): {skipped_no_years}")
    print(f"Total Invoice Lines Generated: {len(calculated_lines)}")

    if len(calculated_lines) > 0:
        df_out = pd.DataFrame(calculated_lines)
        df_out.to_excel(output_excel, index=False)
        print(f"Calculated Excel file saved to: {output_excel}")
    else:
        print("Warning: No lines were generated.")
        return

    # Step 2: Upload to Odoo
    print("\nStep 2: Connecting to Odoo for Upload...")
    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

    # Product IDs mapping in Odoo
    PRODUCT_IDS = {
        "اشتراك نقابة فرعية 50": 11,
        "اشتراك نقابة عامة 100": 12,
        "اشتراك نقابة عامة 140": 13,
        "اشتراك نقابة عامة 200": 14,
        "اشتراك نقابة عامة 250": 15
    }
    sub_product_ids = set(PRODUCT_IDS.values())

    try:
        common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        uid = common.authenticate(db, username, password, {})
        if not uid:
            print("Authentication failed!")
            return
        print(f"Successfully authenticated (UID: {uid})")
        models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    except Exception as e:
        print(f"Connection error: {e}")
        return

    # Group lines by invoice number
    grouped_lines = {name: grp for name, grp in df_out.groupby('move_id/name')}
    invoice_names = list(grouped_lines.keys())
    print(f"Total unique invoices to upload: {len(invoice_names)}")

    print("\nPreparing invoice update packages in batches of 500...")
    invoices_to_update = []
    skipped_not_found = 0
    skipped_not_draft = 0

    batch_size = 500
    for i in range(0, len(invoice_names), batch_size):
        batch_names = invoice_names[i:i+batch_size]
        try:
            invoices = models.execute_kw(db, uid, password,
                'account.move', 'search_read',
                [[['name', 'in', batch_names]]],
                {'fields': ['id', 'name', 'state', 'invoice_line_ids']}
            )
        except Exception as e:
            print(f"Error fetching invoices starting at {i}: {e}")
            continue

        inv_map = {inv['name']: inv for inv in invoices}
        all_line_ids = []
        inv_lines_map = {}

        for name in batch_names:
            inv = inv_map.get(name)
            if not inv:
                skipped_not_found += 1
                continue
            if inv['state'] != 'draft':
                skipped_not_draft += 1
                continue
            
            line_ids = inv.get('invoice_line_ids', [])
            if line_ids:
                all_line_ids.extend(line_ids)
                inv_lines_map[inv['id']] = line_ids

        # Read line details to identify existing subscription lines to delete
        existing_sub_lines_by_inv = {}
        if all_line_ids:
            try:
                lines_details = models.execute_kw(db, uid, password,
                    'account.move.line', 'read',
                    [all_line_ids],
                    {'fields': ['id', 'move_id', 'product_id']}
                )
                for line in lines_details:
                    move = line.get('move_id')
                    prod = line.get('product_id')
                    if move and isinstance(move, list) and len(move) > 0:
                        move_id = move[0]
                        if prod and isinstance(prod, list) and len(prod) > 0:
                            prod_id = prod[0]
                            if prod_id in sub_product_ids:
                                if move_id not in existing_sub_lines_by_inv:
                                    existing_sub_lines_by_inv[move_id] = []
                                existing_sub_lines_by_inv[move_id].append(line['id'])
            except Exception as e:
                print(f"Error reading batch lines: {e}")

        # Build update commands
        for name in batch_names:
            inv = inv_map.get(name)
            if not inv or inv['state'] != 'draft':
                continue
            
            inv_id = inv['id']
            lines_df = grouped_lines[name]

            # Delete old subscription lines
            delete_ids = existing_sub_lines_by_inv.get(inv_id, [])

            # Create new ones directly with price_unit = 0.0!
            lines_to_create = []
            for _, row in lines_df.iterrows():
                prod_name = row['product_name']
                qty = int(row['quantity'])
                price = float(row['price_unit'])
                line_desc = str(row['description'])

                prod_id = PRODUCT_IDS.get(prod_name)
                if not prod_id:
                    continue

                lines_to_create.append({
                    'product_id': prod_id,
                    'quantity': qty,
                    'price_unit': price,
                    'name': line_desc
                })

            invoices_to_update.append((inv_id, name, delete_ids, lines_to_create))

    print(f"Preparation finished. Ready to upload: {len(invoices_to_update)}")
    print(f"Skipped (Not Found in Odoo): {skipped_not_found}")
    print(f"Skipped (Not Draft in Odoo): {skipped_not_draft}")

    if not invoices_to_update:
        print("No invoices to update in Odoo. Exiting.")
        return

    # Parallelized Odoo writes
    print(f"\nUploading to Odoo using 25 concurrent threads...")
    write_start = time.time()
    success_count = 0
    fail_count = 0

    def update_single_invoice(task_info):
        inv_id, name, delete_ids, lines_to_create = task_info
        thread_models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
        try:
            commands = []
            for l_id in delete_ids:
                commands.append((2, l_id, 0))
            for line in lines_to_create:
                commands.append((0, 0, {
                    'product_id': line['product_id'],
                    'quantity': line['quantity'],
                    'price_unit': line['price_unit'],
                    'name': line['name']
                }))
            if commands:
                thread_models.execute_kw(db, uid, password,
                    'account.move', 'write',
                    [[inv_id], {'invoice_line_ids': commands}]
                )
            return True, name
        except Exception as e:
            return False, f"Error updating {name}: {e}"

    with ThreadPoolExecutor(max_workers=25) as executor:
        futures = {executor.submit(update_single_invoice, task): task for task in invoices_to_update}
        for future in as_completed(futures):
            success, msg = future.result()
            if success:
                success_count += 1
                if success_count % 100 == 0:
                    elapsed = time.time() - write_start
                    speed = success_count / elapsed
                    eta = (len(invoices_to_update) - success_count) / speed
                    print(f"-> Uploaded {success_count}/{len(invoices_to_update)} invoices. Speed: {speed:.1f} inv/sec. ETA: {eta/60:.1f} mins.")
            else:
                print(msg)
                fail_count += 1

    total_time = time.time() - write_start
    print(f"\n=====================================")
    print(f"2025 parallel upload completed in {total_time/60:.2f} minutes.")
    print(f"Total uploaded successfully: {success_count}")
    print(f"Errors encountered: {fail_count}")
    print(f"=====================================")

if __name__ == '__main__':
    main()
