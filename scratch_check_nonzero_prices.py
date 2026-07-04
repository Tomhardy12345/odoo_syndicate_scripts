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
    count = models.execute_kw(db, uid, password,
        'account.move.line', 'search_count',
        [[['product_id', 'in', [12, 13, 14, 15]], ['price_unit', '>', 0.0], ['move_id.state', '=', 'draft']]]
    )
    print("Number of subscription invoice lines with price > 0:", count)
except Exception as e:
    print("Error:", e)
