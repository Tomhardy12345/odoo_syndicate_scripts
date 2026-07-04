import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import xmlrpc.client
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def main():
    folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
    excel_path = os.path.join(folder, "calculated_invoice_lines_odoo_corrected.xlsx")

    if not os.path.exists(excel_path):
        print(f"Error: Excel file not found at: {excel_path}")
        return

    print("Loading calculated lines from Excel...")
    df = pd.read_excel(excel_path)
    print(f"Loaded {len(df)} lines to process.")

    # Group lines by invoice name
    grouped_lines = {name: grp for name, grp in df.groupby('move_id/name')}
    invoice_names = list(grouped_lines.keys())
    print(f"Total unique invoices to update: {len(invoice_names)}")

    # Odoo credentials
    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

    # Product IDs queried from Odoo
    PRODUCT_IDS = {
        "اشتراك نقابة عامة 100": 12,
        "اشتراك نقابة عامة 140": 13,
        "اشتراك نقابة عامة 200": 14,
        "اشتراك نقابة عامة 250": 15
    }
    sub_product_ids = set(PRODUCT_IDS.values())

    print("\nConnecting to Odoo...")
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

    print("\nPreparing invoice write commands in batches of 500...")
    prepare_start = time.time()
    
    invoices_to_update = []
    skipped_not_found = 0
    skipped_not_draft = 0

    batch_size = 500
    for i in range(0, len(invoice_names), batch_size):
        batch_names = invoice_names[i:i+batch_size]
        
        # 1. Search for invoices in this batch
        try:
            invoices = models.execute_kw(db, uid, password,
                'account.move', 'search_read',
                [[['name', 'in', batch_names]]],
                {'fields': ['id', 'name', 'state', 'invoice_line_ids']}
            )
        except Exception as e:
            print(f"Error fetching batch starting at {i}: {e}")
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

        # 2. Bulk read invoice line details to find existing subscription lines
        existing_sub_lines_by_inv = {}
        if all_line_ids:
            try:
                # Read line product details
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

        # 3. Create update packages for each invoice
        for name in batch_names:
            inv = inv_map.get(name)
            if not inv or inv['state'] != 'draft':
                continue
            
            inv_id = inv['id']
            lines_df = grouped_lines[name]

            # Existing subscription lines to delete
            delete_ids = existing_sub_lines_by_inv.get(inv_id, [])

            # New calculated lines to create
            lines_to_create = []
            for _, row in lines_df.iterrows():
                prod_name = row['invoice_line_ids/product_id/name']
                qty = int(row['invoice_line_ids/quantity'])
                price = float(row['invoice_line_ids/price_unit'])
                line_desc = str(row['invoice_line_ids/name'])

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

        print(f"-> Prepared {len(invoices_to_update)} update packages so far...")

    print(f"Preparation finished in {time.time() - prepare_start:.2f} seconds.")
    print(f"Ready to update: {len(invoices_to_update)}")
    print(f"Skipped (Not Found): {skipped_not_found}")
    print(f"Skipped (Not Draft): {skipped_not_draft}")

    # 4. Perform parallelized Odoo writes
    print(f"\nUploading to Odoo using 25 concurrent threads...")
    write_start = time.time()
    
    success_count = 0
    fail_count = 0

    # Thread worker function
    def update_single_invoice(task_info):
        inv_id, name, delete_ids, lines_to_create = task_info
        # Setup independent ServerProxy to avoid XML-RPC thread conflicts
        thread_models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
        try:
            commands = []
            # 1. Add delete commands
            for l_id in delete_ids:
                commands.append((2, l_id, 0))
            # 2. Add create commands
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

    # Execute threads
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
    print(f"Parallel upload completed in {total_time/60:.2f} minutes.")
    print(f"Total uploaded successfully: {success_count}")
    print(f"Errors encountered: {fail_count}")
    print(f"=====================================")

if __name__ == '__main__':
    main()
