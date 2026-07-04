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

target_invoices = ["INV/2024/10072", "INV/2024/10071", "INV/2024/10070", "INV/2024/10068"]

for name in target_invoices:
    print(f"\nSearching for invoice '{name}'...")
    res = models.execute_kw(db, uid, password,
        'account.move', 'search_read',
        [[['name', '=', name]]],
        {'fields': ['name', 'state', 'move_type']}
    )
    print("Result:", res)

# Total drafts count
total_drafts = models.execute_kw(db, uid, password,
    'account.move', 'search_count',
    [[['state', '=', 'draft'], ['move_type', '=', 'out_invoice']]]
)
print(f"\nTotal draft customer invoices in Odoo: {total_drafts}")
