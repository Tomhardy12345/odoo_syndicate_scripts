import xmlrpc.client
import sys
sys.stdout.reconfigure(encoding='utf-8')

url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
username = "admin"
password = "admin"
db = "alexsyndicate_testing_33204956"

print(f"Using database: {db}")

print("2. Authenticating...")
common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
try:
    uid = common.authenticate(db, username, password, {})
    print("UID:", uid)
    if not uid:
        print("Authentication failed!")
        sys.exit(1)
except Exception as e:
    print("Authentication error:", e)
    sys.exit(1)

print("3. Querying one draft invoice...")
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
try:
    invoice_ids = models.execute_kw(db, uid, password,
        'account.move', 'search',
        [[['state', '=', 'draft'], ['move_type', '=', 'out_invoice']]],
        {'limit': 5}
    )
    print("Draft invoice IDs:", invoice_ids)
    if invoice_ids:
        invoices = models.execute_kw(db, uid, password,
            'account.move', 'read',
            [invoice_ids],
            {'fields': ['name', 'partner_id', 'state', 'invoice_line_ids']}
        )
        print("Sample draft invoice:")
        for inv in invoices:
            print(inv)
except Exception as e:
    print("Error querying invoices:", e)
