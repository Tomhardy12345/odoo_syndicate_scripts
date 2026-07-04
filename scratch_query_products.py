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

print("Querying products starting with 'اشتراك'...")
try:
    products = models.execute_kw(db, uid, password,
        'product.product', 'search_read',
        [[['name', 'like', 'اشتراك']]],
        {'fields': ['name', 'default_code', 'lst_price'], 'limit': 30}
    )
    for p in products:
        print(p)
except Exception as e:
    print("Error querying products:", e)
