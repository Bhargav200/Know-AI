import http.client
try:
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=5)
    conn.request('GET', '/health')
    r = conn.getresponse()
    print(r.status, r.read().decode())
    conn.close()
except Exception as e:
    print('ERROR', e)
