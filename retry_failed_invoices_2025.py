import sys
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import os
import xmlrpc.client

def main():
    folder_2025 = r"C:\Users\Video Editor\Downloads\New folder (4)"
    excel_path = os.path.join(folder_2025, "calculated_invoice_lines_odoo_2025.xlsx")

    if not os.path.exists(excel_path):
        print(f"Error: Excel file not found.")
        return

    failed_invoices = [
        "INV/2025/11680", "INV/2025/11681", "INV/2025/11682", "INV/2025/11683",
        "INV/2025/11686", "INV/2025/11690", "INV/2025/11696", "INV/2025/11698",
        "INV/2025/11718", "INV/2025/11720", "INV/2025/11722", "INV/2025/11723",
        "INV/2025/11725", "INV/2025/11726", "INV/2025/11727", "INV/2025/11728",
        "INV/2025/11731", "INV/2025/11732", "INV/2025/11733"
    ]

    df = pd.read_excel(excel_path)
    df_failed = df[df['move_id/name'].isin(failed_invoices)]
    grouped = df_failed.groupby('move_id/name')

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

            # Deleting old subscription lines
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

            # Adding new calculated lines (with price_unit = 0.0 directly!)
            for _, row in lines_df.iterrows():
                prod_name = row['product_name']
                qty = int(row['quantity'])
                price = float(row['price_unit']) # it is 0.0 in df
                line_desc = str(row['description'])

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
