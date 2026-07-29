import urllib.request, json, time

url='http://127.0.0.1:8000/api/runs'
data=json.dumps({'task':'Open https://example.com and summarize what the page says.'}).encode()
req=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'})
resp=urllib.request.urlopen(req)
run=json.loads(resp.read().decode())
print('created',run)
run_id=run['run_id']
# wait for run to finish
for i in range(20):
    time.sleep(1)
    try:
        r=urllib.request.urlopen('http://127.0.0.1:8000/api/dev/latest-run-logs')
        d=json.loads(r.read().decode())
        if d.get('run_id')==run_id:
            msgs=[l['message'] for l in d.get('logs',[])]
            print('\n'.join(msgs[-200:]))
            break
    except Exception as e:
        print('err',e)
print('done')
