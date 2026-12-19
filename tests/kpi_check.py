"""KPI tiles: every tile on every screen goes where it says, its count matches the list it opens,
it works with mouse, touch and keyboard, has a visible focus outline, and follows the tile look
(number centred in Open Sans bold, label below, gold 2px border and a warning icon only when it needs
attention, 2 by 2 on a phone). Run: python3 -I tests/kpi_check.py"""
import re, pathlib, sys
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'ageing': 'reports', 'pack': 'reports', 'users': 'office', 'settings': 'office', 'product': 'office', 'parties': 'office', 'suppliers': 'office'}
OWNER, CLERK, ACCT = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com'
SCREENS = [(OWNER, 'log'), (CLERK, 'log'), (OWNER, 'quotes'), (OWNER, 'orders'), (CLERK, 'deliveries'), (OWNER, 'credits'), (OWNER, 'parties'), (CLERK, 'product'), (CLERK, 'overdue'), (CLERK, 'record'), (ACCT, 'pack'), (OWNER, 'pack')]
HOST = {'log': 'kpiwrap#lNeeds', 'quotes': '#qNeeds', 'orders': '#ordNeeds', 'deliveries': '#delNeeds', 'credits': '#nNeeds', 'parties': '#cNeedsP', 'product': '#pNeeds', 'overdue': '#oNeeds', 'record': '#rNeeds', 'pack': '#kNeeds'}
def items(tab, f, sec):
    """selector whose element count must equal the tile's number (None = a plain number, no list)"""
    if sec.startswith('sec-'): return '#' + sec + ' .wrow'
    if sec == 'apprSec': return '#apprBody tr'
    if sec == 'dDet': return '#dBody tr'
    if sec == 'supDet': return '#sList .arow'
    if sec == 'ruleSec': return '#ruleList .arow'
    if sec == 'costSec': return '#costList .arow'
    if sec == 'payListSec': return '#payList details.lrow'
    if sec == 'payDet': return '#payBody tr'
    if sec == 'limSec': return None
    return {'log': '#logBody .lrow', 'quotes': '#qBody tr:not(.hrow)', 'parties': '#cList tr[data-ic=row]', 'suppliers': '#sList tr[data-ic=row]', 'product': '#pBody tr', 'overdue': '#odBody tr[data-ic=item]', 'pack': '#packBody tr'}.get(tab)
TILE_JS = """(host) => [...document.querySelector(host).querySelectorAll('a.kpi')].map(a => ({tab: a.dataset.ktab, f: a.dataset.kfilter || '', sec: a.dataset.ksec || '', clear: a.hasAttribute('data-kclear'), n: +a.dataset.kn, label: a.querySelector('.kl').textContent, text: a.querySelector('.kv').textContent}))"""
LOOK_JS = """(host) => { const out = []; document.querySelectorAll(host + ' a.kpi').forEach(a => {
  const box = a.querySelector('.kbox'), v = a.querySelector('.kv'), l = a.querySelector('.kl'), cs = getComputedStyle(v), b = box.getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(v); const t = r.getBoundingClientRect(), lr = l.getBoundingClientRect();
  if (!/open sans/i.test(cs.fontFamily) || cs.fontWeight !== '700' && !a.classList.contains('zero')) out.push('number font ' + cs.fontFamily + ' ' + cs.fontWeight + ' in ' + l.textContent);
  if (Math.abs((t.left + t.right) / 2 - (b.left + b.right) / 2) > 2) out.push('number off centre in ' + l.textContent);
  if (lr.top < t.bottom - 1 || lr.bottom > b.bottom + 0.5 || Math.abs((lr.left + lr.right) / 2 - (b.left + b.right) / 2) > 2) out.push('label not inside the tile under the number ' + l.textContent);
  if (l.textContent.trim().split(/\\s+/).length > 3) out.push('label longer than 3 words: ' + l.textContent);
  const warn = a.classList.contains('warn'), bw = getComputedStyle(box).borderTopWidth;
  if (a.querySelector('.kw') || /\u26a0/.test(a.textContent)) out.push('tile has a warning icon: ' + l.textContent);
  if (warn && (bw !== '2px' || getComputedStyle(box).borderTopColor !== 'rgb(245, 214, 152)')) out.push('warning tile needs a 2px gold border: ' + l.textContent + ' ' + bw);
  if (!warn && bw === '2px' && !a.classList.contains('on')) out.push('quiet tile has a thick border: ' + l.textContent);
  if (a.classList.contains('zero') && warn) out.push('zero tile is not quiet: ' + l.textContent);
});
const ws = [...document.querySelectorAll(host + ' a.kpi .kbox')].map(e => Math.round(e.getBoundingClientRect().width)), hs = [...document.querySelectorAll(host + ' a.kpi .kbox')].map(e => Math.round(e.getBoundingClientRect().height));
const tops = new Set([...document.querySelectorAll(host + ' a.kpi')].map(e => Math.round(e.getBoundingClientRect().top)));
return {out, ws, hs, rows: tops.size}; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for width, touch in ((1280, False), (390, True)):
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=touch, is_mobile=touch)
        def fresh(who, tab):
            pg = ctx.new_page(); pg.goto(url); pg.click(f'[data-email="{who}"]'); pg.click('#r-' + ROLE_OF[tab]); pg.click('#t-' + tab); return pg
        for who, tab in SCREENS:
            host = HOST[tab].replace('kpiwrap', '')
            pg = fresh(who, tab)
            tiles = pg.evaluate(TILE_JS, host)
            check(len(tiles) >= 2, f'{width} {tab}: opens with KPI tiles ({len(tiles)})')
            look = pg.evaluate(LOOK_JS, host)
            check(not look['out'], f'{width} {tab}: tile look ({look["out"][:2]})')
            ws = look['ws'][:-1] if width == 390 and len(tiles) % 2 == 1 and len(tiles) > 3 else look['ws']
            check(max(ws) - min(ws) <= 1 and max(look['hs']) - min(look['hs']) <= 1, f'{width} {tab}: tiles are equal in size (an odd last tile spans the row on a phone)')
            if width == 390: check(look['rows'] == (1 if len(tiles) == 3 else (len(tiles) + 1) // 2), f'{width} {tab}: tiles sit 2 by 2, or one row of 3 ({look["rows"]} rows for {len(tiles)})')
            else: check(look['rows'] == 1, f'{width} {tab}: tiles sit in one row')
            sm = pg.evaluate("(h) => [...document.querySelectorAll(h + ' .card.needs')].map(c => ({lines: c.querySelectorAll('p.sumline').length, extra: c.querySelectorAll('h1,h2,h3,ul,ol,p:not(.sumline)').length, bar: getComputedStyle(c).borderLeftColor, w: getComputedStyle(c).borderLeftWidth, txt: c.textContent.trim(), sentences: (c.textContent.match(/[.!?](\\s|$)/g) || []).length}))", host)
            check(len(sm) == 1 and sm[0]['lines'] == 1 and sm[0]['extra'] == 0 and sm[0]['bar'] == 'rgb(49, 214, 207)' and sm[0]['txt'] != '', f'{width} {tab}: one summary box with one plain line, no heading, turquoise #31D6CF bar ({sm})')
            check(pg.evaluate("(h) => !document.querySelector(h).closest('.card') && !/Use this to|Decision/.test(document.querySelector(h).textContent)", host), f'{width} {tab}: no summary card text, no use-this line')
            pg.close()
            for i, t in enumerate(tiles):
                pg = fresh(who, tab)
                tile = pg.locator(host + ' a.kpi').nth(i)
                (tile.tap if touch else tile.click)()
                pg.wait_for_timeout(80)
                shown_tab = pg.evaluate("document.querySelector('[role=tab][aria-selected=true]:not([id^=r-])').id.replace('t-','')")
                check(shown_tab == t['tab'], f'{width} {tab} tile "{t["label"]}": opens {t["tab"]} (got {shown_tab})')
                if t['f']: check(pg.evaluate("(f) => window.__demo.state().kf['" + t['tab'] + "'] === f", t['f']), f'{width} {tab} tile "{t["label"]}": filter {t["f"]} is on')
                sel = items(t['tab'], t['f'], t['sec'])
                if sel and t['text'] == str(t['n']):
                    if t['tab'] == 'product' and pg.locator('#pMore:visible').count(): pg.click('#pMore')
                    cnt = pg.locator(sel).count()
                    if t['n'] == 0 and cnt == 1 and pg.locator(sel).first.locator('td[colspan]').count(): cnt = 0
                    check(cnt == t['n'], f'{width} {tab} tile "{t["label"]}": count {t["n"]} matches the list ({cnt})')
                if t['sec']: check(pg.evaluate("(s) => { const e = document.getElementById(s); return !!e && e.offsetParent !== null; }", t['sec']), f'{width} {tab} tile "{t["label"]}": its section is on screen')
                if t['f']:
                    check(pg.locator('.kfilter').count() + pg.locator('#pLine:not([hidden])').count() >= 1 and (pg.locator('.kfilter button[data-kclear]').count() == 1 or t['tab'] == 'product'), f'{width} {tab} tile "{t["label"]}": filter row shows with Clear')
                    (pg.locator('.kfilter button[data-kclear]') if pg.locator('.kfilter button[data-kclear]').count() else pg.locator('#pClear')).first.click()
                    check(pg.evaluate("(t) => !window.__demo.state().kf[t]", t['tab']) and pg.locator('.kfilter').count() == 0, f'{width} {tab} tile "{t["label"]}": Clear removes the filter and the Clear link')
                pg.close()
            if width == 1280:
                pg = fresh(who, tab)
                first = pg.locator(host + ' a.kpi').first
                first.focus(); pg.keyboard.press('Shift+Tab'); pg.keyboard.press('Tab')
                check(pg.evaluate("(h) => document.activeElement === document.querySelector(h + ' a.kpi')", host), f'{tab}: Tab reaches the first tile')
                check(pg.evaluate("() => { const c = getComputedStyle(document.activeElement); return c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 2; }"), f'{tab}: focused tile has a visible outline')
                pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
                check(pg.evaluate("() => !!document.querySelector('[role=tab][aria-selected=true]')"), f'{tab}: Enter opens the tile')
                pg.close()
    for width, touch in ((1280, False), (390, True)):
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=touch, is_mobile=touch)
        pg = ctx.new_page(); pg.goto(url); pg.click(f'[data-email="{OWNER}"]')
        for tab, host in (('cash', '#cNeeds'), ('ageing', '#aNeeds'), ('vat', '#vNeeds'), ('salesby', '#sNeeds')):
            pg.click('#r-reports'); pg.click('#t-' + tab)
            r = pg.evaluate("(h) => { const c = document.querySelector(h); return {cls: c.className, lines: c.querySelectorAll('p.sumline').length, extra: c.querySelectorAll('h1,h2,h3,ul,ol,p:not(.sumline)').length, bar: getComputedStyle(c).borderLeftColor, txt: c.textContent.trim(), sent: (c.textContent.match(/[.!?](\\s|$)/g) || []).length}; }", host)
            check('needs' in r['cls'] and r['lines'] == 1 and r['extra'] == 0 and r['bar'] == 'rgb(49, 214, 207)' and r['txt'] != '' and r['sent'] <= 2, f'{width} {tab}: the summary box is one plain line with no heading and a turquoise bar ({r})')
        pg.click('#t-ageing'); check(re.search(r'^£[\d,.]+ owed as at \d{1,2} \w{3} \d{4}: £[\d,.]+ current, £[\d,.]+ overdue\.$', pg.inner_text('#aNeeds').strip()) is not None, f'{width} ageing: the line reads "£x owed as at <date>: £y current, £z overdue." ({pg.inner_text("#aNeeds").strip()})')
        ctx.close()
    b.close()
print('\nALL KPI CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems[:40]))
sys.exit(1 if problems else 0)
