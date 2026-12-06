# -*- coding: utf-8 -*-
"""One WAIQ deck for EVERY lead in the WAIQ HeyReach lists (same model as AdVerdict tools/all_leads.py).

    py tools/all_leads.py pull            # every list of the HeyReach workspace WAIQ -> leads.json (in OUT_DIR)
    py tools/all_leads.py logos [n]       # lead logos via tools/logo.py, one per domain, n in parallel (default 10), rerun-safe
    py tools/all_leads.py build           # specs/<slug>.json per lead ("auto" specs rewritten, hand-made ones untouched) + build all + index
    py tools/all_leads.py push [--dry]    # HeyReach custom field Presentation = deck URL, only where it is empty or different
    py tools/all_leads.py find <words>

Source: HeyReach workspace WAIQ (174330, HEYREACH_WAIQ_API_KEY in AIOS .env), every list named "WAIQ ...".
Company = custom field normalizedCompanyName (the name the LinkedIn message uses), site = custom field company_domain.
Logos: assets/leadlogos/<domain-key>.png, ONLY from tools/logo.py (SOP Lead Logo). No confirmed logo = company name in text.
Index (lead -> deck URL) stays outside the public repo: AIOS\\brain\\notes\\sales-resources\\waiq\\deck_index.csv
"""
import csv, json, os, re, subprocess, sys, urllib.request, concurrent.futures as cf
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.dirname(HERE); ROOT = os.path.dirname(SRC)
sys.path.insert(0, HERE); from slug import slug as mkslug
AIOS = r'C:\Users\Thomas\Desktop\AIOS'
OUT_DIR = os.path.join(AIOS, 'brain', 'notes', 'sales-resources', 'waiq')
LOGOS = os.path.join(ROOT, 'assets', 'leadlogos'); LOGLOG = os.path.join(OUT_DIR, 'logos.jsonl')
BG = '#f5faf9'
BASE = open(os.path.join(SRC, 'base_url.txt'), encoding='utf-8').read().strip() if os.path.exists(os.path.join(SRC, 'base_url.txt')) else ''
FIELD = 'Presentation'


def env():
    return {k: v.strip().strip('"') for k, v in re.findall(r'^([A-Z0-9_]+)=(.*)$', open(os.path.join(AIOS, '.env'), encoding='utf-8').read(), re.M)}


def api(path, body, method='POST'):
    r = urllib.request.Request('https://api.heyreach.io/api/public/' + path, data=json.dumps(body).encode(), method=method,
                               headers={'X-API-KEY': env()['HEYREACH_WAIQ_API_KEY'], 'Content-Type': 'application/json', 'Accept': 'application/json'})
    t = urllib.request.urlopen(r, timeout=60).read()
    return json.loads(t) if t.strip() else {}


def dkey(d):
    return re.sub(r'[^a-z0-9]+', '-', re.sub(r'^https?://(www\.)?', '', d.lower()).split('/')[0]).strip('-')


def cap(s):
    return s[:1].upper() + s[1:] if s and s == s.lower() else s


def name(s):
    return ' '.join(w[:1].upper() + w[1:] for w in s.split(' ')) if s == s.lower() else s


def load():
    return json.load(open(os.path.join(OUT_DIR, 'leads.json'), encoding='utf-8'))


def pull():
    leads = []
    lists = [x for x in api('list/GetAll', {'offset': 0, 'limit': 100})['items'] if x['name'].startswith('WAIQ ')]
    for L in lists:
        off = 0
        while True:
            d = api('list/GetLeadsFromList', {'listId': L['id'], 'offset': off, 'limit': 1000}); it = d.get('items') or []
            for x in it:
                c = {(f.get('name') or '').lower(): (f.get('value') or '') for f in (x.get('customFields') or [])}
                leads.append({'list_id': L['id'], 'list': L['name'], 'first_name': (x.get('firstName') or '').strip(), 'last_name': (x.get('lastName') or '').strip(),
                              'company': cap((c.get('normalizedcompanyname') or x.get('companyName') or '').strip()),
                              'linkedin': x['profileUrl'], 'domain': re.sub(r'^https?://(www\.)?', '', c.get('company_domain', '').strip()).rstrip('/'),
                              'presentation': c.get(FIELD.lower(), ''), 'heyreach_id': x['id']})
            off += len(it)
            if not it or off >= d.get('totalCount', 0):
                break
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(leads, open(os.path.join(OUT_DIR, 'leads.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('lists', len(lists), 'leads', len(leads), 'with domain', sum(1 for l in leads if l['domain']), 'with company', sum(1 for l in leads if l['company']))


def logo_state():
    st = {}
    if os.path.exists(LOGLOG):
        for l in open(LOGLOG, encoding='utf-8'):
            o = json.loads(l); st[o['k']] = o
    return st


def one_logo(job):
    k, company, dom = job
    try:
        r = subprocess.run(['py', os.path.join(HERE, 'logo.py'), k, company, 'https://' + dom, '--bg', BG, '--out', LOGOS,
                            '--preview', os.path.join(LOGOS, '_preview'), '--on-none', 'remove', '--json'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
        m = re.search(r'^JSON (\{.*\})\s*$', r.stdout, re.M)
        res = json.loads(m.group(1)) if m else {'ok': False, 'judge': 'crash', 'why': (r.stderr or r.stdout)[-200:]}
    except Exception as e:
        res = {'ok': False, 'judge': 'crash', 'why': str(e)[:200]}
    res.update(k=k, company=company)
    return res


def logos():
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    st = logo_state(); jobs = {}
    for l in load():
        if l['domain'] and l['company']:
            k = dkey(l['domain'])
            # judge down or a crash = not decided yet, tried again on the next run
            if k not in jobs and (k not in st or st[k].get('judge') in ('down', 'crash')):
                jobs[k] = (k, l['company'], l['domain'])
    print('domains to do', len(jobs), 'done', len(st), flush=True)
    done = 0
    with cf.ThreadPoolExecutor(n) as ex, open(LOGLOG, 'a', encoding='utf-8') as f:
        for res in ex.map(one_logo, jobs.values()):
            f.write(json.dumps(res, ensure_ascii=False) + '\n'); f.flush(); done += 1
            if done % 50 == 0:
                print('logos', done, '/', len(jobs), flush=True)
    st = logo_state()
    print('LOGOS FINISHED', len(st), 'domains,', sum(1 for v in st.values() if v.get('ok')), 'with logo', flush=True)


_G = {}
def guard_ok(k, badge):
    # same guard as build.py: a logo it refuses is left out, the deck shows the company name
    if k not in _G:
        sys.path.insert(0, HERE); from logo import guard
        try: _G[k] = not guard(os.path.join(LOGOS, k + '.png'), BG, badge)
        except Exception: _G[k] = False
    return _G[k]


def build_all():
    leads = load(); st = logo_state()
    # one domain claimed by 3+ different companies is a franchise or platform site: its logo is not the lead's own
    cos = {}
    for l in leads:
        if l['domain']:
            cos.setdefault(dkey(l['domain']), set()).add(l['company'].lower())
    shared = {k for k, v in cos.items() if len(v) >= 3}
    hand = {}
    for f in os.listdir(os.path.join(SRC, 'specs')):
        j = json.load(open(os.path.join(SRC, 'specs', f), encoding='utf-8'))
        if not j.get('auto'):
            hand[(j.get('first_name', '').lower(), j.get('last_name', '').lower())] = j['slug']
    used, rows, paths = {}, [], []
    for l in leads:
        if not l['company']:
            continue
        s = base = hand.get((l['first_name'].lower(), l['last_name'].lower())) or mkslug(l['company'], l['first_name'], l['last_name']); n = 2
        while s in used and used[s] != l['linkedin']:
            s = f'{base}-{n}'; n += 1
        used[s] = l['linkedin']
        p = os.path.join(SRC, 'specs', s + '.json')
        if not os.path.exists(p) or json.load(open(p, encoding='utf-8')).get('auto'):
            sp = {'slug': s, 'company': l['company'], 'first_name': name(l['first_name']), 'last_name': name(l['last_name']), 'auto': True}
            k = dkey(l['domain']) if l['domain'] else ''
            if l['domain']:
                sp['domain'] = l['domain']
            lg = st.get(k) or {}
            if k and k not in shared and lg.get('ok') and lg.get('company', '').lower() == l['company'].lower() and os.path.exists(os.path.join(LOGOS, k + '.png')) and guard_ok(k, lg.get('badge')):
                sp['logo'] = k + '.png'
                if lg.get('badge'):
                    sp['logo_badge'] = True
            json.dump(sp, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        paths.append(p)
        sp = json.load(open(p, encoding='utf-8'))
        rows.append({'name': f"{l['first_name']} {l['last_name']}".strip(), 'company': sp['company'], 'list': l['list'], 'slug': s,
                     'deck_url': (BASE + s + '/') if BASE else '', 'logo': 'yes' if sp.get('logo') else 'no (name as text)',
                     'domain': l['domain'], 'linkedin': l['linkedin'], 'list_id': l['list_id'], 'heyreach_id': l['heyreach_id']})
    for i in range(0, len(paths), 150):
        r = subprocess.run(['py', os.path.join(SRC, 'build.py')] + paths[i:i + 150], capture_output=True, text=True, encoding='utf-8')
        if r.returncode:
            sys.exit(r.stderr[-2000:])
    with open(os.path.join(OUT_DIR, 'deck_index.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print('built', len(paths), 'decks;', sum(1 for r in rows if r['logo'] == 'yes'), 'with logo; index', len(rows), 'rows; skipped (no company)', len(leads) - len(rows))


def push():
    """Presentation = deck URL on every list lead. Writes only where the field is empty or different. Run pull first for fresh state."""
    assert BASE, 'no _src/base_url.txt: decks are not hosted yet'
    dry = '--dry' in sys.argv
    cur = {(l['list_id'], l['linkedin']): l.get('presentation', '') for l in load()}
    todo = [r for r in csv.DictReader(open(os.path.join(OUT_DIR, 'deck_index.csv'), encoding='utf-8-sig'))
            if cur.get((int(r['list_id']), r['linkedin']), '') != r['deck_url']]
    print('to write', len(todo), 'dry' if dry else '')
    if dry:
        [print(' ', r['name'], '|', r['deck_url']) for r in todo[:5]]; return
    camp = {c['linkedInUserListId']: c['id'] for c in api('campaign/GetAll', {'offset': 0, 'limit': 100})['items'] if c['status'] not in ('DRAFT', 'CANCELED')}
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 0
    if lim: todo = todo[:lim]
    def one(r):
        # PATCH merges: the other custom fields stay (checked 2026-12-05). Campaign lead first (that is what the message reads), then the list lead.
        body = {'leadMemberIdOrUrl': r['linkedin'], 'customFields': {FIELD: r['deck_url']}}; err = None
        for path in ([f"campaign/UpdateLeadCustomFields/campaigns/{camp[int(r['list_id'])]}/leads/custom-fields"] if int(r['list_id']) in camp else []) + [f"list/UpdateLeadCustomFields/lists/{r['list_id']}/leads/custom-fields"]:
            for a in range(4):
                try:
                    api(path, body, 'PATCH'); err = None; break
                except Exception as e:
                    err = f"{r['name']} {path.split('/')[0]}: {str(e)[:120]} {getattr(e, 'read', lambda: b'')()[:150]}"; __import__('time').sleep(3 * (a + 1))
            if err: return err
        return None
    with cf.ThreadPoolExecutor(5) as ex:
        bad = [e for e in ex.map(one, todo) if e]
    print('written', len(todo) - len(bad), 'failed', len(bad)); [print(' ', b) for b in bad[:20]]


def find():
    q = [w.lower() for w in sys.argv[2:]]
    for r in csv.DictReader(open(os.path.join(OUT_DIR, 'deck_index.csv'), encoding='utf-8-sig')):
        if all(w in ' '.join(r.values()).lower() for w in q):
            print(f"{r['name']} | {r['company']} | {r['list']} | {r['deck_url'] or r['slug']} | logo: {r['logo']}")


if __name__ == '__main__':
    {'pull': pull, 'logos': logos, 'build': build_all, 'push': push, 'find': find}[sys.argv[1]]()
