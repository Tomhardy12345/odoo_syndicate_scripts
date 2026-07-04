import sys
sys.stdout.reconfigure(encoding='utf-8')
import xmlrpc.client

def main():
    url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
    db = "alexsyndicate-testing-33204956"
    username = "admin"
    password = "123456"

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

    # Loop for general syndicate lines
    print("\nZeroing out general syndicate lines...")
    while True:
        try:
            line_ids = models.execute_kw(db, uid, password,
                'account.move.line', 'search',
                [[['product_id', 'in', [12, 13, 14, 15]], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]],
                {'limit': 1000}
            )
            print(f"Found {len(line_ids)} general lines with price > 0.")
            if not line_ids:
                break
            
            models.execute_kw(db, uid, password,
                'account.move.line', 'write',
                [line_ids, {'price_unit': 0.0}]
            )
            print("Successfully zeroed them out.")
        except Exception as e:
            print(f"Error zeroing general lines: {e}")
            break

    # Loop for Alexandria Branch lines
    print("\nZeroing out Alexandria Branch lines...")
    while True:
        try:
            branch_ids = models.execute_kw(db, uid, password,
                'account.move.line', 'search',
                [[['product_id', '=', 11], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]],
                {'limit': 1000}
            )
            print(f"Found {len(branch_ids)} branch lines with price > 0.")
            if not branch_ids:
                break
            
            models.execute_kw(db, uid, password,
                'account.move.line', 'write',
                [branch_ids, {'price_unit': 0.0}]
            )
            print("Successfully zeroed them out.")
        except Exception as e:
            print(f"Error zeroing branch lines: {e}")
            break

    print("\nBulk zeroing completed successfully!")

if __name__ == '__main__':
    main()
