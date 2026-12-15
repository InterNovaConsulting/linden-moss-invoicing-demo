"""Owner's review rules, checked on every screen for every role at 1280 and 390:
item names in Open Sans 700, UK dates with the right weekday, no "Use this to" or "Decision:" lines,
one plain-words pill per row, no silent disabled buttons, access strictly by role.
Run: python3 -I tests/rules_check.py"""
import pathlib, re, sys, datetime
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'day': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports', 'users': 'office', 'settings': 'office', 'product': 'office', 'parties': 'office', 'suppliers': 'office'}
WHO = {'owner': 'hannah.linden@example.com', 'clerk': 'sam.moss@example.com', 'accountant': 'r.patel@example.com', 'both': 'priya.nair@example.com'}
TABS = {'owner': list(ROLE_OF), 'clerk': ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue'],
        'accountant': ['cash', 'day', 'ageing', 'vat', 'salesby', 'pack'], 'both': ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'day', 'ageing', 'vat', 'salesby', 'pack']}
NAMES_JS = """() => {
  const S = window.__demo.state(); const names = [];
  S.parties.forEach(p => p.name && names.push(p.name)); S.products.forEach(p => p.name && names.push(p.name));
  const uniq = names.filter((n, i) => n.length > 3 && names.indexOf(n) === i);
  const bad = []; const w = document.createTreeWalker(document.getElementById('main'), NodeFilter.SHOW_TEXT, null); let n;
  while ((n = w.nextNode())) {
    const e = n.parentElement; if (!e || e.offsetParent === null || e.closest('option,select,input,textarea,script,style,.inv,.preview,.sr,.sdesc')) continue;
    uniq.forEach(nm => { if (n.nodeValue.indexOf(nm) >= 0) { const cs = getComputedStyle(e); const own = n.nodeValue.trim() === nm || e.classList.contains('nm');
      if (!/open sans/i.test(cs.fontFamily.split(',')[0]) || +cs.fontWeight < 700) bad.push(nm + ' in ' + e.tagName + ' ' + cs.fontFamily.split(',')[0] + ' ' + cs.fontWeight); } });
  }
  return bad;
}"""
PILLS_JS = """() => {
  const bad = []; document.querySelectorAll('.panel:not([hidden]) .pill').forEach(p => { if (p.offsetParent === null) return;
    const t = p.textContent.replace(/[^A-Za-z ]/g, '').trim(); if (/^(Watch|Warning|Risk|At risk|Late|Review)$/i.test(t)) bad.push('one-word warning pill: ' + t); });
  document.querySelectorAll('.panel:not([hidden]) tr, .panel:not([hidden]) summary').forEach(r => { if (r.offsetParent === null) return; const n = [...r.querySelectorAll('.pill')].filter(p => p.offsetParent !== null && !p.classList.contains('today')).length; if (n > 1) bad.push('more than one pill in a row: ' + r.textContent.trim().slice(0, 40)); });
  return bad;
}"""
DISABLED_JS = """() => {
  const bad = []; document.querySelectorAll('.panel:not([hidden]) button:disabled').forEach(b => { if (b.offsetParent === null) return;
    const host = b.closest('.btnrow, .field, .sec, .card, div') ; const near = (host ? host.parentElement || host : document.body).textContent;
    if (!b.getAttribute('aria-describedby') && !/switch on after|nothing is overdue|No invoice is overdue|after you issue|reason/i.test(near)) bad.push('disabled with no reason beside it: ' + b.textContent.trim()); });
  return bad;
}"""
def weekday_problems(txt):
    out = []
    for m in re.finditer(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b', txt):
        d = datetime.datetime.strptime(' '.join(m.groups()[1:]), '%d %b %Y')
        if d.strftime('%a') != m.group(1): out.append(m.group(0))
    out += re.findall(r'\b\d{1,2}/\d{1,2}/\d{4}\b', txt) + re.findall(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, \d{4}\b', txt) + re.findall(r'\$\d', txt)
    return out
with sync_playwright() as p:
    b = p.chromium.launch()
    for width in (1280, 390):
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=width < 700, is_mobile=width < 700)
        for role, who in WHO.items():
            pg = ctx.new_page(); pg.goto(url); pg.click(f'[data-email="{who}"]')
            shown = []
            for rid in pg.evaluate("[...document.querySelectorAll('[id^=r-]')].filter(e => e.offsetParent !== null).map(e => e.id)"):
                pg.click('#' + rid); shown += pg.evaluate("[...document.querySelectorAll('[role=tab]')].filter(e => e.offsetParent !== null && e.id.startsWith('t-')).map(t => t.id.replace('t-', ''))")
            shown = sorted(set(shown))
            check(sorted(shown) == sorted(TABS[role]), f'{role} {width}: sees only its own tabs ({len(shown)})')
            bad = []
            for t in TABS[role]:
                pg.click('#r-' + ROLE_OF[t]); pg.click('#t-' + t)
                pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
                txt = pg.inner_text('#p-' + t)
                if re.search(r'Use this to|Decision:|Decision it supports', txt): bad.append(f'{t}: use-this/decision line')
                if re.search(r'\bFix:|\bProblem:', txt): bad.append(f'{t}: Fix:/Problem: prefix in visible text')
                bad += [f'{t}: bad date/currency {x}' for x in weekday_problems(txt)]
                bad += [f'{t}: {x}' for x in pg.evaluate(NAMES_JS)]
                bad += [f'{t}: {x}' for x in pg.evaluate(PILLS_JS)]
                bad += [f'{t}: {x}' for x in pg.evaluate(DISABLED_JS)]
            check(not bad, f'{role} {width}: names in Open Sans 700, UK dates, no use-this lines, one plain pill per row, no silent disabled button' + (' ' + str(sorted(set(bad))[:6]) if bad else ''))
            for t in set(ROLE_OF) - set(TABS[role]):
                pg.evaluate(f"location.hash = '#/{t}'"); pg.wait_for_timeout(60)
                if "don't have access" not in pg.inner_text('body'): bad.append(t)
            check(not [x for x in bad if x in ROLE_OF], f'{role} {width}: other roles screens are refused by link')
            pg.close()
    b.close()
print('\nALL RULE CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems))
sys.exit(1 if problems else 0)
