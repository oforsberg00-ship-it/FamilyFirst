"""Stoppar bygget om en köpknapp pekar på en sida som inte är kontrollerad i data/kopkoll.json."""
import json, re, sys
D = json.load(open('site/compat.json')); P = json.load(open('site/produkter.json'))
ok = set(json.load(open('data/kopkoll.json'))['sidor'])
fel = []
for r in D:
    if r['a'].startswith('Ingen adapter') or r.get('ingen_ny') or re.match(r'(?i)medföljande', r['a']) or 'följer med' in r['a'].lower():
        continue
    u = r.get('k') or r['u']
    if re.search(r'\.pdf|scene7\.com|support\.|/faq|storyblok|googleapis\.com|tradera\.com', u):
        continue
    if u not in ok: fel.append(('adapter', r['a'], u))
for t in ('vagn', 'skydd', 'stol', 'bas'):
    for n, p in P.get(t, {}).items():
        if p['u'] not in ok: fel.append((t, n, p['u']))
for f in sorted(set(fel)): print('OKONTROLLERAD KÖPLÄNK:', *f)
sys.exit(1 if fel else 0)
