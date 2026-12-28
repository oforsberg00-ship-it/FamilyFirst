import sys,json,requests,time;sys.path.insert(0,'scripts');import koppriser as k
o={}
for u in open('l.txt').read().split():
    if not k.far_lasa(u): o[u]=None;continue
    r=requests.get(u,headers=k.HEADERS,timeout=25);o[u]=k.las(r.text) if r.status_code==200 else {'status':r.status_code};time.sleep(1.1)
json.dump(o,open('ut/p3.json','w'),ensure_ascii=False)
