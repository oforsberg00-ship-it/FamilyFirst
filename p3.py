import sys,json,requests,time,re;sys.path.insert(0,'scripts');import koppriser as k
o={}
for u in open('l2.txt').read().split():
    t=requests.get(u,headers=k.HEADERS,timeout=25).text
    d=re.findall(r'"description":"((?:[^"\\]|\\.)*)"',t)
    o[u]=[max(d,key=len)[:3000] if d else '',sorted(set(re.sub(r'\s+',' ',m) for m in re.findall(r'(?i)[^<>"]{0,60}(?:i-base|encore|lx ?2|base next|next-bas|curv|modular i-size|isofix)[^<>"]{0,60}',t)))[:14]];time.sleep(1.1)
json.dump(o,open('ut/p4.json','w'),ensure_ascii=False)
