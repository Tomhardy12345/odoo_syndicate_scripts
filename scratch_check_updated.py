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

try:
    # Count how many invoice lines have product 12, 13, 14 or 15
    count = models.execute_kw(db, uid, password,
        'account.move.line', 'search_count',
        [[['product_id', 'in', [12, 13, 14, 15]], ['move_id.state', '=', 'draft']]]
    )
    print("Number of subscription invoice lines on draft invoices:", count)
except Exception as e:
    print("Error:", e)
