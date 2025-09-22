"""Post a query to the API and poll until the report is updated.
Uses only stdlib so it works without extra deps.
"""
import json
import time
import http.client


def post_query(query: str):
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=10)
    payload = json.dumps({"query": query})
    headers = {"Content-Type": "application/json"}
    conn.request('POST', '/query', payload, headers)
    resp = conn.getresponse()
    data = resp.read().decode()
    conn.close()
    return resp.status, data


def get_reports():
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=10)
    conn.request('GET', '/reports')
    resp = conn.getresponse()
    data = resp.read().decode()
    conn.close()
    if resp.status != 200:
        return None
    return json.loads(data)


def get_report(rid: int):
    conn = http.client.HTTPConnection('127.0.0.1', 8000, timeout=10)
    conn.request('GET', f'/report/{rid}')
    resp = conn.getresponse()
    data = resp.read().decode()
    conn.close()
    if resp.status != 200:
        return None
    return json.loads(data)


def main():
    q = "Latest trends in AI education"
    print('Posting query:', q)
    status, data = post_query(q)
    print('POST response:', status, data)

    # find report by polling /reports
    rid = None
    for _ in range(30):
        reps = get_reports()
        if reps:
            for r in reps:
                if r.get('query') == q:
                    rid = r.get('id')
                    break
        if rid:
            break
        time.sleep(0.5)

    if not rid:
        print('Report not created within timeout')
        return

    print('Found report id:', rid)

    # poll for summary update
    for i in range(60):
        rep = get_report(rid)
        if rep is None:
            print('Failed to fetch report')
            return
        summary = rep.get('summary') or ''
        if summary and summary != 'Processing' and summary != 'No extractable sources' and not summary.startswith('LLM failed'):
            print('\nFinal report:')
            print(json.dumps(rep, indent=2, ensure_ascii=False))
            return
        print(f'Polling ({i}) summary="{summary}"')
        time.sleep(1)

    print('Timed out waiting for report to be summarized')


if __name__ == '__main__':
    main()
