import xmlrpc.client
import sys
sys.stdout.reconfigure(encoding='utf-8')

url = "https://alexsyndicate-testing-33204956.dev.odoo.com"
db = "alexsyndicate-testing-33204956"
username = "admin"
password = "123456"

common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
uid = common.authenticate(db, username, password, {})
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

print("Searching for draft invoices in Odoo...")
try:
    draft_invoice_names = models.execute_kw(db, uid, password,
        'account.move', 'search_read',
        [[['state', '=', 'draft'], ['move_type', '=', 'out_invoice']]],
        {'fields': ['name', 'state'], 'limit': 20}
    )
    print(f"Found {len(draft_invoice_names)} draft invoices in Odoo:")
    for inv in draft_invoice_names:
        print(inv)
except Exception as e:
    print("Error:", e)
