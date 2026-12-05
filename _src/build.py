"""Build one WAIQ Foundations deck per spec: py build.py specs/<slug>.json -> ../<slug>/index.html

Same engine as the AdVerdict / SharePay / VistaMails decks (reveal.js 1280x720, phone mode), WAIQ copy and colours
(paper #f5faf9, navy #17364a, teal #168c91, Inter, taken from waiqfoundations.com).
4 slides: Cover (WAIQ x lead, "How we save <company> 10 to 20 hours per week", prepared for / by, date), How we work (what we achieve, how, the 100% refund guarantee), More of our work (Shaylene video + sober living case), Let's talk (booking).
Only the lead slots change per deck, layout and copy stay fixed.

Spec fields (JSON):
  slug          folder name and URL part (required), <company>-<first>-<last> via tools/slug.py
  company       lead company as it reads in text (required)
  first_name, last_name   cover: "Prepared for <first> <last>"
  domain        optional, the lead's site (only needed for tools/logo.py)
  logo          optional, file in assets/leadlogos/, ALWAYS made by tools/logo.py
                (py tools/logo.py <slug> "<Company>" https://<domain> --bg #f5faf9 --out ../assets/leadlogos --preview ../assets/leadlogos/_preview --spec specs/<slug>.json --badge-key logo_badge --on-none remove)
                No logo = company name in text.
  logo_badge    true = logo on a white badge
  auto          true = written by tools/all_leads.py (rewritten on every bulk build)
  date          optional, default the build month, e.g. "December 2026"
  proof_head    optional, default "More of our work"
  booking_url   optional, default the WAIQ calendar
"""
import json, sys, os, html, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BG = '#f5faf9'
BOOK = 'https://api.leadconnectorhq.com/widget/bookings/waiqcalendar'
O_HEAD = ("We look at how {co} runs today, find where the time gets lost, and rebuild those processes "
          "with your team so they run without you.")
O_TARGET = "10 to 20 hours saved every week at {co}."
O_COND = "One strategy session with you, then workshops with your team. We do the rest."
O_MISS = "If we don't get there, you get a refund."
for path in sys.argv[1:]:
    sp = json.load(open(path, encoding='utf-8'))
    e = html.escape
    for k in ('slug', 'company'):
        assert sp.get(k), f'{path}: missing {k}'
    co = e(sp['company'])
    name = ' '.join(x for x in (sp.get('first_name', '').strip(), sp.get('last_name', '').strip()) if x)
    prep = f"{e(name)}, {co}" if name else co
    mark = f'<span class="co">{co}</span>'
    if sp.get('logo'):
        lp = os.path.join(ROOT, 'assets', 'leadlogos', sp['logo'])
        assert os.path.exists(lp), f'{path}: logo file missing'
        sys.path.insert(0, os.path.join(HERE, 'tools')); from logo import guard
        bad = guard(lp, BG, sp.get('logo_badge'))
        assert not bad, f"{path}: logo {sp['logo']} is {bad}. Run tools/logo.py (see the docstring)."
        fb = "var s=document.createElement('span');s.className='co';s.textContent=this.alt;(this.closest('.llb')||this).replaceWith(s)"
        img = f'<img class="ll" src="../assets/leadlogos/{sp["logo"]}" alt="{co}" onerror="{fb}">'
        mark = f'<span class="llb">{img}</span>' if sp.get('logo_badge') else img
    sender = sp.get('sender') or "Colleen O'Connell"
    out = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    for k, v in {'COMPANY': co, 'CO_MARK': mark,
                 'PREPARED_NAME': e(name) if name else co, 'DATE': e(sp.get('date') or datetime.date.today().strftime('%B %Y')),
                 'PROOF_HEAD': e(sp.get('proof_head') or "More of our work"),
                 'O_HEAD': O_HEAD.format(co=co), 'O_TARGET': O_TARGET.format(co=co), 'O_COND': O_COND.format(co=co), 'O_MISS': O_MISS.format(co=co),
                 'BOOKING_URL': sp.get('booking_url') or BOOK}.items():
        out = out.replace('{{' + k + '}}', v)
    assert '{{' not in out, path
    d = os.path.join(ROOT, sp['slug']); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(out)
    print('built', sp['slug'])
