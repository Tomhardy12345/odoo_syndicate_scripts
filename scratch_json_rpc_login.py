import urllib.request
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

url = "https://alexsyndicate-testing-33204956.dev.odoo.com/web/session/authenticate"
db = "alexsyndicate-testing-33204956"
username = "admin"
password = "123456"

data = {
    "jsonrpc": "2.0",
    "method": "call",
    "params": {
        "db": db,
        "login": username,
        "password": password,
        "base_location": "https://alexsyndicate-testing-33204956.dev.odoo.com"
    }
}

req_data = json.dumps(data).encode('utf-8')
req = urllib.request.Request(url, data=req_data, headers={'Content-Type': 'application/json'})

print("Authenticating via JSON-RPC...")
try:
    with urllib.request.urlopen(req) as response:
        res = json.loads(response.read().decode('utf-8'))
        print("Result:", res)
except Exception as e:
    print("Error authenticating:", e)
