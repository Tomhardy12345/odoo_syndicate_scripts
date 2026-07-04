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
    lines = models.execute_kw(db, uid, password,
        'account.move.line', 'search_read',
        [[['product_id', 'in', [12, 13, 14, 15]], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]],
        {'fields': ['move_id', 'product_id', 'price_unit', 'quantity'], 'limit': 20}
    )
    print("Non-zero price lines details (showing first 20):")
    for l in lines:
        print(l)
except Exception as e:
    print("Error:", e)
