import sys
sys.stdout.reconfigure(encoding='utf-8')
import xmlrpc.client
import socket

# Set socket timeout to 30 seconds
socket.setdefaulttimeout(30)

def main():
    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

    # Product IDs mapping
    OLD_SYNDICATE_PRODUCT_ID = 10
    BRANCH_PRODUCT_ID = 11
    GENERAL_PRODUCT_IDS = {12, 13, 14, 15}

    print("Connecting to Odoo...", flush=True)
    try:
        common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        uid = common.authenticate(db, username, password, {})
        if not uid:
            print("Authentication failed!", flush=True)
            return
        models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    except Exception as e:
        print(f"Connection error: {e}", flush=True)
        return

    loop_count = 1
    while True:
        print(f"\n--- Loop #{loop_count} ---", flush=True)
        print("Searching for draft invoices that still have subscription lines with price > 0...", flush=True)
        try:
            line_ids = models.execute_kw(db, uid, password,
                'account.move.line', 'search',
                [[['product_id', 'in', list(GENERAL_PRODUCT_IDS)], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]]
            )
        except Exception as e:
            print(f"Error searching lines: {e}", flush=True)
            break

        if not line_ids:
            print("No lines found! All prices zeroed out successfully.", flush=True)
            break

        print(f"Found {len(line_ids)} lines with price > 0 in this batch. Reading move IDs...", flush=True)
        try:
            lines_details = models.execute_kw(db, uid, password,
                'account.move.line', 'read',
                [line_ids],
                {'fields': ['move_id']}
            )
            invoice_ids = list(set([line['move_id'][0] for line in lines_details if line.get('move_id')]))
        except Exception as e:
            print(f"Error reading move IDs: {e}", flush=True)
            break

        print(f"Found {len(invoice_ids)} unique invoices to update in this batch.", flush=True)

        print("Updating sequentially...", flush=True)
        for idx, inv_id in enumerate(invoice_ids):
            try:
                # Read invoice lines in real-time
                invoice = models.execute_kw(db, uid, password,
                    'account.move', 'read',
                    [[inv_id], ['name', 'invoice_line_ids']]
                )[0]
                inv_name = invoice['name']
                line_ids_current = invoice['invoice_line_ids']

                if not line_ids_current:
                    continue

                lines_details = models.execute_kw(db, uid, password,
                    'account.move.line', 'read',
                    [line_ids_current],
                    {'fields': ['id', 'product_id', 'quantity', 'price_unit']}
                )

                sum_years = 0
                branch_line = None
                commands = []

                for line in lines_details:
                    prod = line.get('product_id')
                    if prod and isinstance(prod, list) and len(prod) > 0:
                        prod_id = prod[0]
                        if prod_id in GENERAL_PRODUCT_IDS:
                            sum_years += line.get('quantity', 0)
                            if line.get('price_unit', 0.0) != 0.0:
                                commands.append((1, line['id'], {'price_unit': 0.0}))
                        elif prod_id == BRANCH_PRODUCT_ID:
                            branch_line = line
                        elif prod_id != OLD_SYNDICATE_PRODUCT_ID:
                            if line.get('price_unit', 0.0) != 0.0:
                                commands.append((1, line['id'], {'price_unit': 0.0}))

                # Alexandria Branch line update
                if sum_years > 0:
                    if branch_line:
                        if branch_line.get('quantity', 0.0) != sum_years or branch_line.get('price_unit', 0.0) != 0.0:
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
                    models.execute_kw(db, uid, password,
                        'account.move', 'write',
                        [[inv_id], {'invoice_line_ids': commands}]
                    )
                    print(f"[{idx+1}/{len(invoice_ids)}] Fixed: {inv_name}", flush=True)
                else:
                    print(f"[{idx+1}/{len(invoice_ids)}] Checked: {inv_name} (no changes needed)", flush=True)

            except Exception as e:
                print(f"[{idx+1}/{len(invoice_ids)}] Error updating invoice ID {inv_id}: {e}", flush=True)

        loop_count += 1

    # Ensure all Alexandria Branch lines (product_id = 11) have price_unit = 0.0
    print("\nEnsuring all Alexandria Branch lines have price_unit = 0.0...", flush=True)
    try:
        branch_line_ids = models.execute_kw(db, uid, password,
            'account.move.line', 'search',
            [[['product_id', '=', BRANCH_PRODUCT_ID], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]]
        )
        if branch_line_ids:
            print(f"Found {len(branch_line_ids)} branch lines with price > 0. Zeroing them out...", flush=True)
            for bl_id in branch_line_ids:
                try:
                    models.execute_kw(db, uid, password,
                        'account.move.line', 'write',
                        [[bl_id], {'price_unit': 0.0}]
                    )
                    print(f"Zeroed branch line ID: {bl_id}", flush=True)
                except Exception as e:
                    print(f"Error zeroing branch line ID {bl_id}: {e}", flush=True)
        else:
            print("All branch lines are already zeroed out.", flush=True)
    except Exception as e:
        print(f"Error: {e}", flush=True)

    print("\nDone!", flush=True)

if __name__ == '__main__':
    main()
