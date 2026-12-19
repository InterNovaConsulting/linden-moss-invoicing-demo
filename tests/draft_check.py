"""A held draft invoice never shows its internal id (DINV, or DCN for a credit note) anywhere a person can read it:
every role, every screen, rows and sections opened, panels, toasts, history, chains, documents and drafts.
Run: python3 -I tests/draft_check.py"""
import re, pathlib, os as _os
from playwright.sync_api import sync_playwright
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
OWNER, CLERK, ACCT, BOTH = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com', 'priya.nair@example.com'
TABS = {'sales': ['quotes', 'orders', 'deliveries', 'log', 'credits'], 'pay': ['record', 'overdue'], 'reports': ['cash', 'salesby', 'ageing', 'vat', 'pack'], 'office': ['product', 'parties', 'suppliers', 'settings', 'users']}
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)
SCAN = """() => { const out = []; const t = document.body.innerText + ' ' + ['toast', 'previewBox'].map(i => (document.getElementById(i) || {}).textContent || '').join(' '); if (/DINV|DCN-/.test(t)) out.push('text');
  document.querySelectorAll('[aria-label],[title],[alt],[placeholder],[value]').forEach(e => { for (const a of ['aria-label', 'title', 'alt', 'placeholder', 'value']) { const v = e.getAttribute(a); if (v && /DINV|DCN-/.test(v)) out.push(a + ': ' + v.slice(0, 60)); } });
  return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(locale='en-GB', viewport={'width': 1280, 'height': 900}).new_page()
    def hit(sel): loc = pg.locator(sel).first; loc.scroll_into_view_if_needed(); loc.click()
    def text(sel): return pg.inner_text(sel)
    def sign(who):
        if pg.locator('#switchRole').is_visible(): pg.click('#switchRole')
        hit(f'[data-email="{who}"]')
    def go(role, tab): hit('#r-' + role); hit('#t-' + tab)
    def scan(label):
        pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)")
        bad = pg.evaluate(SCAN); check(not bad, f'no DINV or DCN on {label} ({bad[:2]})')
    pg.goto(url); sign(CLERK)
    go('sales', 'log'); scan('Invoices, history log with the seed credit note'); go('sales', 'credits'); scan('Credit notes')
    go('sales', 'orders'); hit('#oNew'); pg.select_option('#oc', label='Aldwick Gifts'); pg.fill('#os0', 'BX-KRAFT-L-NAT'); pg.fill('#oq0', '5000'); pg.click('[data-qsave]')
    on = re.search(r'ORD-2026-\d{4}', text('#oStatus')).group(0)
    hit(f'[data-wk="{on}"] [data-oa=dn]'); hit('[data-oa=dnsave]')
    dn = re.search(r'DN-2026-\d{4}', text('#dStatus')).group(0)
    hit(f'[data-wk="{dn}"] [data-da=open]'); pg.fill('#dnBy', 'Goods in'); hit('[data-da=save]'); hit(f'[data-wk="{dn}"] [data-da=invoice]')
    check('Draft invoice generated for DN-' in text('#logStatus') and pg.evaluate("S => 1", 0) and pg.evaluate("window.__demo.state().invoices.some(i => /^DINV/.test(i.number))"), 'a large invoice is held as a draft')
    scan('the generated toast and Invoices')
    for who, name in ((CLERK, 'clerk'), (OWNER, 'owner'), (ACCT, 'accountant'), (BOTH, 'clerk and accountant')):
        sign(who)
        roles = pg.evaluate("[...document.querySelectorAll('.roles [role=tab]')].filter(t => !t.hidden).map(t => t.id.slice(2))")
        for role in roles:
            hit('#r-' + role)
            for tab in TABS[role]:
                if pg.locator('#t-' + tab).is_visible():
                    hit('#t-' + tab); scan(f'{name} {tab}')
        if name == 'owner':
            go('sales', 'log'); pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)")
            hit('#logBody [data-rv]'); scan('owner Review panel'); hit('#logBody [data-sb^="inv|"]'); scan('owner Request changes panel')
            pg.fill('#sbWhy', 'Check'); hit('#sbGo'); scan('owner after Request changes')
    sign(CLERK); go('sales', 'log'); pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)")
    check(pg.locator('[data-resub]').count() == 1, 'the clerk sees Resubmit on the draft'); hit('[data-resub]'); scan('clerk Edit and resubmit panel'); hit('#ivBtn'); scan('clerk after Resubmit')
    pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)"); hit('[data-withdraw]'); scan('clerk Withdraw panel'); pg.fill('#sbWhy', 'Not needed'); hit('#sbGo'); scan('clerk after Withdraw')
    # a second draft for documents: approved invoice's print box and Gmail draft
    sign(CLERK); go('sales', 'orders'); hit('#oNew'); pg.select_option('#oc', label='Aldwick Gifts'); pg.fill('#os0', 'BX-KRAFT-L-NAT'); pg.fill('#oq0', '5000'); pg.click('[data-qsave]')
    on = re.search(r'ORD-2026-\d{4}', text('#oStatus')).group(0); hit(f'[data-wk="{on}"] [data-oa=dn]'); hit('[data-oa=dnsave]')
    dn = re.search(r'DN-2026-\d{4}', text('#dStatus')).group(0); hit(f'[data-wk="{dn}"] [data-da=open]'); pg.fill('#dnBy', 'Goods in'); hit('[data-da=save]'); hit(f'[data-wk="{dn}"] [data-da=invoice]')
    scan('second draft')
    sign(OWNER); go('sales', 'log'); pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)"); hit('#logBody [data-rv]'); hit('#logBody [data-appr]'); scan('owner after Approve')
    pg.evaluate("window.__demo.state().invoices.forEach(i => { if (/^INV/.test(i.number) === false) i.number = i.number })")
    b.close()
print(f'\n{len(problems)} FAILED' if problems else '\nALL DRAFT CHECKS PASSED')
raise SystemExit(1 if problems else 0)
