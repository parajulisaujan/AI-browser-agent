import urllib.request, json, time

url='http://127.0.0.1:8000/api/runs'

def create_run(task):
    data=json.dumps({'task': task}).encode()
    req=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'})
    resp=urllib.request.urlopen(req)
    return json.loads(resp.read().decode())

# verify a simple summarize task still completes
summarize_run = create_run('Open https://example.com and summarize what the page says.')
print('created summarize run', summarize_run['run_id'])

# verify a click task routes to approval-gated interaction
click_run = create_run('Open https://example.com and click Learn more.')
print('created click run', click_run['run_id'])

for run_id in [summarize_run['run_id'], click_run['run_id']]:
    for i in range(20):
        time.sleep(1)
        try:
            r=urllib.request.urlopen('http://127.0.0.1:8000/api/dev/latest-run-logs')
            d=json.loads(r.read().decode())
            if d.get('run_id')==run_id:
                msgs=[l['message'] for l in d.get('logs',[])]
                print(f'\n--- run {run_id} ---')
                print('\n'.join(msgs[-200:]))
                if 'click' in ' '.join(msgs).lower():
                    print('click-signals-detected')
                break
        except Exception as e:
            print('err',e)

print('done')
