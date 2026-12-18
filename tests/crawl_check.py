# Clicks every visible button, link, tab and summary on every screen for one role at 1280. Fails on any that does nothing visible.
# Usage: python3 -I tests/crawl_check.py owner|clerk|accountant
import sys, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
WHO = {'owner': ('hannah', ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings']),
       'clerk': ('sam', ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue']),
       'accountant': ('r.patel', ['cash', 'ageing', 'vat', 'salesby', 'pack'])}
role = sys.argv[1]; who, tabs = WHO[role]
if len(sys.argv) > 2: tabs = sys.argv[2].split(',')
SKIP = {'resetBtn'}
LIST = """() => (document.querySelectorAll('[data-crawl]').forEach(e => e.removeAttribute('data-crawl')), [...document.querySelectorAll('.panel:not([hidden]) button, .panel:not([hidden]) a[href], .panel:not([hidden]) summary, #demo-tools summary')]
  .filter(e => e.offsetParent !== null && !e.disabled && !e.closest('[hidden]') && !e.closest('.sr') && !e.classList.contains('sr') && !e.closest('.filein'))
  .map((e, i) => { e.setAttribute('data-crawl', i); return [i, (e.id || '') + '|' + (e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40) + '|' + e.tagName]; }))"""
SIG = """() => JSON.stringify([location.hash, [...document.body.innerText].reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 7), [...document.querySelectorAll('input,select,textarea')].map(e => e.value).join('~'), [...document.querySelectorAll('details')].filter(d => d.open).length, document.activeElement && (document.activeElement.id || document.activeElement.tagName), Math.round(scrollY), document.querySelectorAll('input,select,textarea').length, [...document.querySelectorAll('input,select,textarea')].map(e => e.value).join(',').length, [...document.querySelectorAll('[aria-expanded],[aria-selected],[aria-checked]')].map(e => e.getAttribute('aria-expanded') + e.getAttribute('aria-selected') + e.getAttribute('aria-checked')).join('')])"""
dead = []; total = 0
def login(pg):
    pg.goto(url); pg.click(f'[data-email^="{who}"]')
OPEN_ALL = "document.querySelectorAll('.panel:not([hidden]) details:not(.tools)').forEach(d => d.open = true)"
def fresh(pg, tab):
    login(pg); pg.evaluate(f"location.hash = '#/{tab}'"); pg.wait_for_timeout(60); pg.evaluate(OPEN_ALL); return pg.evaluate(LIST)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1280, 'height': 900})
    effects = []
    pg.on('download', lambda d: effects.append('download')); pg.on('popup', lambda d: effects.append('popup')); pg.on('dialog', lambda d: (effects.append('dialog'), d.dismiss()))
    for tab in tabs:
        n = len(fresh(pg, tab))
        for idx in range(n):
            items = fresh(pg, tab)
            if idx >= len(items): break
            i, label = items[idx]
            if pg.evaluate("i => { const e = document.querySelector('[data-crawl=\"' + i + '\"]'); return !!e && (e.getAttribute('aria-selected') === 'true' || e.getAttribute('aria-checked') === 'true'); }", i): continue
            before = pg.evaluate(SIG); effects.clear()
            try:
                pg.click(f'[data-crawl="{i}"]', timeout=3000, no_wait_after=True)
            except Exception as e:
                dead.append(f'{role} {tab}: could not click {label}: ' + ' '.join(str(e).split(chr(10))[:12])[-200:]); continue
            pg.wait_for_timeout(70); total += 1
            try: after = pg.evaluate(SIG)
            except Exception: after = 'navigated'
            if after == before and not effects:
                dead.append(f'{role} {tab}: nothing happens when you click {label}')
    b.close()
print(f'clicked {total} controls for {role}')
for d in dead: print('FAIL', d)
print('\nPROBLEMS:' if dead else f'\nALL CRAWL CHECKS PASSED ({role})')
sys.exit(1 if dead else 0)
