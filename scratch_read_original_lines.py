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
    invoice_res = models.execute_kw(db, uid, password,
        'account.move', 'search_read',
        [[['name', '=', 'INV/2024/10072']]],
        {'fields': ['id', 'invoice_line_ids']}
    )
    if invoice_res:
        line_ids = invoice_res[0]['invoice_line_ids']
        lines = models.execute_kw(db, uid, password,
            'account.move.line', 'read',
            [line_ids],
            {'fields': ['id', 'product_id', 'name', 'price_unit', 'quantity']}
        )
        print("Lines for INV/2024/10072:")
        for line in lines:
            print(line)
except Exception as e:
    print("Error:", e)
