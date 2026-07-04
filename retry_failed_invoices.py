import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import xmlrpc.client

def main():
    folder = r"C:\Users\Video Editor\Downloads\New folder (5)"
    excel_path = os.path.join(folder, "calculated_invoice_lines_odoo_corrected.xlsx")

    if not os.path.exists(excel_path):
        print(f"Error: Excel file not found.")
        return

    failed_invoices = [
        "INV/2024/00110", "INV/2024/00111", "INV/2024/00112", "INV/2024/00113",
        "INV/2024/00116", "INV/2024/00117", "INV/2024/00120", "INV/2024/00124",
        "INV/2024/00125", "INV/2024/00127", "INV/2024/00129", "INV/2024/00145",
        "INV/2024/00156", "INV/2024/00165"
    ]

    df = pd.read_excel(excel_path)
    df_failed = df[df['move_id/name'].isin(failed_invoices)]

    # Group lines by invoice name
    grouped = df_failed.groupby('move_id/name')

    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

    PRODUCT_IDS = {
        "اشتراك نقابة عامة 100": 12,
        "اشتراك نقابة عامة 140": 13,
        "اشتراك نقابة عامة 200": 14,
        "اشتراك نقابة عامة 250": 15
    }
    sub_product_ids = set(PRODUCT_IDS.values())

    print("Connecting to Odoo...")
    try:
        common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
        uid = common.authenticate(db, username, password, {})
        if not uid:
            print("Authentication failed!")
            return
        models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    except Exception as e:
        print(f"Connection error: {e}")
        return

    print(f"Retrying upload for {len(failed_invoices)} invoices...")
    for inv_name, lines_df in grouped:
        try:
            # Search invoice
            invoice_res = models.execute_kw(db, uid, password,
                'account.move', 'search_read',
                [[['name', '=', inv_name]]],
                {'fields': ['id', 'state', 'invoice_line_ids'], 'limit': 1}
            )

            if not invoice_res:
                print(f"Invoice '{inv_name}' not found.")
                continue

            invoice = invoice_res[0]
            invoice_id = invoice['id']
            existing_line_ids = invoice['invoice_line_ids']

            commands = []

            # Deleting existing subscription lines (retrieved freshly)
            if existing_line_ids:
                lines_details = models.execute_kw(db, uid, password,
                    'account.move.line', 'read',
                    [existing_line_ids],
                    {'fields': ['id', 'product_id']}
                )
                for line in lines_details:
                    prod = line.get('product_id')
                    if prod and isinstance(prod, list) and len(prod) > 0:
                        prod_id = prod[0]
                        if prod_id in sub_product_ids:
                            commands.append((2, line['id'], 0))

            # Adding new calculated lines
            for _, row in lines_df.iterrows():
                prod_name = row['invoice_line_ids/product_id/name']
                qty = int(row['invoice_line_ids/quantity'])
                price = float(row['invoice_line_ids/price_unit'])
                line_desc = str(row['invoice_line_ids/name'])

                prod_id = PRODUCT_IDS.get(prod_name)
                if prod_id:
                    commands.append((0, 0, {
                        'product_id': prod_id,
                        'quantity': qty,
                        'price_unit': price,
                        'name': line_desc
                    }))

            if commands:
                models.execute_kw(db, uid, password,
                    'account.move', 'write',
                    [[invoice_id], {'invoice_line_ids': commands}]
                )
                print(f"Successfully fixed: {inv_name}")
            else:
                print(f"No changes needed for: {inv_name}")

        except Exception as e:
            print(f"Failed to fix '{inv_name}': {e}")

if __name__ == '__main__':
    main()
