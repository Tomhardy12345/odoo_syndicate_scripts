import sys
sys.stdout.reconfigure(encoding='utf-8')
import xmlrpc.client
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

def main():
    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

    # Product IDs mapping
    OLD_SYNDICATE_PRODUCT_ID = 10
    BRANCH_PRODUCT_ID = 11
    GENERAL_PRODUCT_IDS = {12, 13, 14, 15}

    print("Connecting to Odoo...")
    try:
        common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        uid = common.authenticate(db, username, password, {})
        if not uid:
            print("Authentication failed!")
            return
        print(f"Authenticated successfully (UID: {uid})")
        models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    except Exception as e:
        print(f"Connection error: {e}")
        return

    print("\nFetching all draft customer invoices...")
    start_fetch = time.time()
    try:
        invoices = models.execute_kw(db, uid, password,
            'account.move', 'search_read',
            [[['state', '=', 'draft'], ['move_type', '=', 'out_invoice']]],
            {'fields': ['id', 'name', 'invoice_line_ids']}
        )
    except Exception as e:
        print(f"Error fetching invoices: {e}")
        return

    print(f"Fetched {len(invoices)} draft invoices in {time.time() - start_fetch:.2f} seconds.")

    # 1. Bulk fetch all lines of all draft invoices to avoid N+1 query problem
    print("Fetching invoice lines details...")
    all_line_ids = []
    inv_line_ids_map = {}
    for inv in invoices:
        line_ids = inv.get('invoice_line_ids', [])
        if line_ids:
            all_line_ids.extend(line_ids)
            inv_line_ids_map[inv['id']] = line_ids

    print(f"Total lines to read: {len(all_line_ids)}")
    
    # Read lines in batches of 1000
    line_details = []
    batch_size = 1000
    for i in range(0, len(all_line_ids), batch_size):
        batch = all_line_ids[i:i+batch_size]
        try:
            batch_details = models.execute_kw(db, uid, password,
                'account.move.line', 'read',
                [batch],
                {'fields': ['id', 'move_id', 'product_id', 'quantity', 'price_unit']}
            )
            line_details.extend(batch_details)
        except Exception as e:
            print(f"Error reading lines batch starting at {i}: {e}")

    # Map lines to their invoices
    lines_by_invoice = {}
    for line in line_details:
        move = line.get('move_id')
        if move and isinstance(move, list) and len(move) > 0:
            move_id = move[0]
            if move_id not in lines_by_invoice:
                lines_by_invoice[move_id] = []
            lines_by_invoice[move_id].append(line)

    # 2. Build list of invoices that actually need changes
    invoices_to_update = []
    
    for inv in invoices:
        inv_id = inv['id']
        inv_name = inv['name']
        lines = lines_by_invoice.get(inv_id, [])
        if not lines:
            continue

        # Calculate general syndicate subscription years sum
        sum_years = 0
        branch_line = None
        needs_price_zeroing = False
        other_lines_to_zero = []

        for line in lines:
            prod = line.get('product_id')
            if prod and isinstance(prod, list) and len(prod) > 0:
                prod_id = prod[0]
                if prod_id in GENERAL_PRODUCT_IDS:
                    sum_years += line.get('quantity', 0)
                    if line.get('price_unit', 0.0) != 0.0:
                        needs_price_zeroing = True
                        other_lines_to_zero.append(line['id'])
                elif prod_id == BRANCH_PRODUCT_ID:
                    branch_line = line
                elif prod_id != OLD_SYNDICATE_PRODUCT_ID:
                    # Any other service that is not Old - Syndicate Services
                    if line.get('price_unit', 0.0) != 0.0:
                        needs_price_zeroing = True
                        other_lines_to_zero.append(line['id'])

        # Check if we need to add or update the branch subscription line
        needs_branch_update = False
        if sum_years > 0:
            if not branch_line:
                needs_branch_update = True
            elif branch_line.get('quantity', 0.0) != sum_years or branch_line.get('price_unit', 0.0) != 0.0:
                needs_branch_update = True

        if needs_price_zeroing or needs_branch_update:
            invoices_to_update.append((inv_id, inv_name, sum_years, branch_line, other_lines_to_zero))

    print(f"Identified {len(invoices_to_update)} invoices requiring update.")

    if not invoices_to_update:
        print("All invoices are already updated!")
        return

    # 3. Parallel write execution
    print("\nStarting updates using 25 parallel threads...")
    write_start = time.time()
    success_count = 0
    fail_count = 0

    def update_invoice(task):
        inv_id, name, sum_years, branch_line, other_lines_to_zero = task
        thread_models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
        try:
            commands = []
            
            # 1. Zero out unit prices for other lines
            for line_id in other_lines_to_zero:
                commands.append((1, line_id, {'price_unit': 0.0}))

            # 2. Add or update the Alexandria Branch subscription line
            if sum_years > 0:
                if branch_line:
                    commands.append((1, branch_line['id'], {
                        'quantity': sum_years,
                        'price_unit': 0.0
                    }))
                else:
                    commands.append((0, 0, {
                        'product_id': BRANCH_PRODUCT_ID,
                        'quantity': sum_years,
                        'price_unit': 0.0,
                        'name': 'اشتراك نقابة صيادلة الإسكندرية 50'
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
        futures = {executor.submit(update_invoice, t): t for t in invoices_to_update}
        for future in as_completed(futures):
            success, msg = future.result()
            if success:
                success_count += 1
                if success_count % 100 == 0:
                    elapsed = time.time() - write_start
                    speed = success_count / elapsed
                    eta = (len(invoices_to_update) - success_count) / speed
                    print(f"-> Updated {success_count}/{len(invoices_to_update)} invoices. Speed: {speed:.1f} inv/sec. ETA: {eta/60:.1f} mins.")
            else:
                print(msg)
                fail_count += 1

    total_time = time.time() - write_start
    print(f"\n=====================================")
    print(f"Parallel update completed in {total_time/60:.2f} minutes.")
    print(f"Total updated successfully: {success_count}")
    print(f"Errors encountered: {fail_count}")
    print(f"=====================================")

if __name__ == '__main__':
    main()
