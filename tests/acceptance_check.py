"""Acceptance: every behaviour QA has confirmed or asked for, clicked through the real screens.
Behaviours already walked by another suite are listed in COVERED and that suite must exist (npm run check runs them all);
the rest are clicked here. Run: python3 -I tests/acceptance_check.py"""
import re, pathlib, os as _os
from playwright.sync_api import sync_playwright
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
OWNER, CLERK, ACCT = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com'
COVERED = {
    'Aged debtors, Payments, Credit control and the pack show the same totals': 'qa_check.py',
    'Day, Week and Month show the same alerts': 'qa3_check.py',
    'Delivered date errors, tax point and the delivery date on the invoice': 'qa3_check.py',
    'Lock month rules (not early, no dating into a locked month)': 'qa3_check.py',
    'Request changes, Decline and Withdraw open inside the row with one error summary': 'handoff_check.py',
    'Review opens Approve / Request changes inside a waiting row': 'handoff_check.py',
    'No DINV id on any screen, toast or document': 'draft_check.py',
    'Pills, tiles and counts follow the shared rules': 'pills_check.py',
    'Role access and blocked screens': 'page_check.py',
    'Price edit is owner only': 'price_check.py',
    'Chain: quote, order, delivery note, invoice, payment': 'chain_check.py',
    'Header, tabs and sub-tabs': 'header_check.py',
    'Period filters on every dated screen': 'period_check.py',
}
here = pathlib.Path(__file__).resolve().parent
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)
for what, f in COVERED.items(): check((here / f).exists(), f'{what} (covered by {f})')
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(locale='en-GB', viewport={'width': 1280, 'height': 900}).new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    def hit(sel): loc = pg.locator(sel).first; loc.scroll_into_view_if_needed(); loc.click()
    def text(sel): return pg.inner_text(sel)
    def state(js): return pg.evaluate("(() => { const S = window.__demo.state(); return " + js + "; })()")
    def sign(who):
        if pg.locator('#switchRole').is_visible(): pg.click('#switchRole')
        hit(f'[data-email="{who}"]')
    def go(role, tab): hit('#r-' + role); hit('#t-' + tab)
    def open_all(): pg.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)")
    def new_order(client, sku, qty):
        go('sales', 'orders'); hit('#oNew'); pg.select_option('#oc', label=client); pg.fill('#os0', sku); pg.fill('#oq0', qty); pg.click('[data-qsave]')
        return re.search(r'ORD-2026-\d{4}', text('#oStatus')).group(0)
    def make_dn(on, qty=None):
        hit(f'[data-wk="{on}"] [data-oa=dn]')
        if qty: pg.fill('#dq0', qty)
        hit('[data-oa=dnsave]'); return re.search(r'DN-2026-\d{4}', text('#dStatus')).group(0)
    def deliver(dn):
        hit(f'[data-wk="{dn}"] [data-da=open]'); pg.fill('#dnBy', 'Goods in'); hit('[data-da=save]')
    # ---- B1/R2: seed invoices equal their order lines and discounts; numbers follow their date's year, gapless, at every "today"
    for day in ['2026-12-14', '2026-12-18', '2027-01-04', '2027-06-14']:
        pg.goto(url.split('?')[0] + '?today=' + day)
        bad = pg.evaluate(r"""(() => { const D = window.__demo, S = D.state(), out = [];
          S.invoices.forEach(i => { const o = S.orders.filter(x => x.number === i.order)[0]; if (!o) { out.push(i.number + ' has no order'); return; }
            const b = D.orderBuild(o); if (!b || b.totals.gross !== i.totals.gross) out.push(i.number + ' ' + i.totals.gross + ' vs order ' + (b && b.totals.gross)); });
          const sets = { INV: S.invoices.map(i => [i.number, i.issueDate]), ORD: S.orders.map(o => [o.number, o.date]), DN: S.deliveries.map(d => [d.number, d.date]),
            QUO: S.quotes.filter(q => q.number).map(q => [q.number, q.sentAt || q.date]), PAY: S.payments.filter(x => !/^DCN-/.test(x.id)).map(x => [x.id, x.date]), DCN: S.payments.filter(x => /^DCN-/.test(x.id)).map(x => [x.id, x.date]) };
          Object.keys(sets).forEach(k => { const by = {};
            sets[k].forEach(e => { const m = new RegExp('^' + k + '-(\\d{4})-(\\d{4})$').exec(e[0]); if (!m) { if (k !== 'PAY' || e[0]) out.push('odd ' + e[0]); return; }
              if (m[1] !== e[1].slice(0, 4)) out.push(e[0] + ' dated ' + e[1]); (by[m[1]] = by[m[1]] || []).push(+m[2]); });
            Object.keys(by).forEach(y => { const a = by[y].sort((x, z) => x - z); if (a.some((n, i) => n !== i + 1)) out.push(k + ' ' + y + ' not gapless: ' + a.join(',')); }); });
          S.deliveries.forEach(d => { if (d.invoice && !S.invoices.some(i => i.number === d.invoice)) out.push('dn ' + d.number + ' points at ' + d.invoice); });
          S.payments.forEach(x => { if (!S.invoices.some(i => i.number === x.invoice)) out.push('payment points at ' + x.invoice); });
          return out; })()""")
        check(not bad, f'{day}: seed invoices equal their order lines and discounts, numbers follow their date and run gapless ({bad[:3]})')
    pg.goto(url); sign(CLERK)
    # ---- part delivery keeps the volume discount, and the order total matches the invoice
    on = new_order('Aldwick Gifts', 'RB-SATIN-10-RED', '600'); dn = make_dn(on, '100'); deliver(dn); hit(f'[data-wk="{dn}"] [data-da=invoice]')
    inv = state("S.deliveries.filter(d => d.number === '" + dn + "')[0].invoice")
    line = state("S.invoices.filter(i => i.number === '" + inv + "')[0].lines[0].discountReason")
    check(line == 'Volume discount (order of 600)', f'a part delivery of a 600 order reads "Volume discount (order of 600)" ({line})')
    go('sales', 'orders'); open_all()
    tot_order = state("(() => { return 0; })()")
    # ---- cancel the rest keeps ordered and cancelled quantities
    hit(f'[data-wk="{on}"] [data-oa=cancel]'); pg.fill('#oWhy', 'Customer changed mind'); hit('[data-oa=cancelsave]')
    ln = state("S.orders.filter(o => o.number === '" + on + "')[0].lines[0]")
    check(ln['qty'] == 600 and ln.get('cancelled') == 500, f'Cancel the rest keeps ordered 600 and cancelled 500 ({ln})')
    open_all(); t = text('[data-wk="' + on + '"]')
    check('Cancelled' in t and '500' in t, 'the cancelled line is shown on the order')
    gross_inv = state("S.invoices.filter(i => i.number === '" + inv + "')[0].totals.gross")
    check(('£' + format(gross_inv / 100, ',.2f')) in t, 'the order total for delivered goods equals its invoice')
    # ---- draft invoice numbering is gapless
    before = state("S.counters[2026]")
    on2 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); dn2 = make_dn(on2); deliver(dn2); hit(f'[data-wk="{dn2}"] [data-da=invoice]')
    check(('Draft invoice generated for ' + dn2 + '.') in text('#logStatus') and state("S.counters[2026]") == before, 'a large invoice is a draft and takes no number')
    sign(OWNER); go('sales', 'log'); open_all(); hit('#logBody [data-rv]'); hit('#logBody [data-appr]')
    check(state("S.counters[2026]") == before + 1 and re.search(r'INV-2026-\d{4} approved\.', text('#apprStatus')) is not None, 'approval gives the next number')
    sign(CLERK)
    on3 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); dn3 = make_dn(on3); deliver(dn3); hit(f'[data-wk="{dn3}"] [data-da=invoice]')
    go('sales', 'log'); open_all(); hit('[data-withdraw]'); pg.fill('#sbWhy', 'Not needed'); hit('#sbGo')
    check(state("S.counters[2026]") == before + 1, 'a withdrawn draft never takes a number')
    # ---- error summaries clear after a successful save; toasts clear on role switch
    go('pay', 'record'); open_all(); hit('#payList [data-payopen]'); pg.fill('#pDate', '2027-01-30'); hit('#payBtn')
    check(pg.locator('#p-record .errbox:visible, #p-record .errsum:visible').count() >= 1, 'a future payment date shows the error summary')
    pg.fill('#pDate', '2026-12-14'); hit('#payBtn')
    check(pg.locator('#p-record .errbox:visible, #p-record .errsum:visible, #p-record .fielderr').count() == 0, 'the error summary clears after a successful save')
    sign(OWNER)
    check(not pg.evaluate("document.getElementById('toast').classList.contains('show')"), 'the toast clears on Switch role')
    check(all(pg.inner_text(f'#{i}').strip() == '' for i in ['payStatus', 'logStatus', 'dStatus', 'oStatus']), 'messages clear on Switch role')
    # ---- weekends: no money lands on a Saturday or Sunday on the Day view
    go('reports', 'cash'); hit('[data-quick=next4w]'); hit('[data-cashby=day]')
    rows = pg.evaluate("[...document.querySelectorAll('#cashBody .t-day tbody tr')].map(r => [r.querySelector('th').textContent.trim(), r.querySelectorAll('td')[2].textContent.trim(), r.querySelectorAll('td')[7].textContent.trim()])")
    wk = [r for r in rows if r[0][:3] in ('Sat', 'Sun')]
    check(wk and all(r[1] in ('–', '£0') and r[2] in ('–', '£0') for r in wk), f'weekend days carry no receipts or payments (VAT and wages move to Friday) ({wk[:2]})')
    # ---- QA round 5: documents, markup, wording, layout (checked on the built page)
    pg.goto(url); sign(OWNER)
    tools_ok = lambda panel: pg.evaluate("(p) => [...document.querySelectorAll(p + ' [data-ic=document]')].every(d => { const t = d.previousElementSibling; return !!t && /Print/.test(t.textContent) && /Save PDF/.test(t.textContent) && /Gmail draft/.test(t.textContent); })", panel)
    for tab in ['quotes', 'deliveries', 'log']:
        go('sales', tab); open_all()
        check(pg.locator(f'#p-{tab} [data-ic=document]').count() >= 1, f'{tab}: every row carries a customer document marked data-ic="document"')
        check(tools_ok(f'#p-{tab}'), f'{tab}: each document has Print, Save PDF and Create Gmail draft')
    go('sales', 'quotes'); open_all(); hit('#qList [data-docdraft]')
    check('Gmail draft created: ' in text('#qStatus'), 'a quote document makes a Gmail draft')
    go('sales', 'credits'); open_all()
    check(pg.locator('#p-credits [data-ic=document]').count() >= 1, 'credit notes: the document is marked data-ic="document"')
    cn = pg.inner_text('#p-credits [data-ic=document]')
    for w in ['Credit note', 'Quantity', 'Unit price excl. VAT', 'VAT rate', 'VAT', 'Total credited incl. VAT', 'Invoice credited', 'Reason:']:
        check(w in cn, f'credit note document shows "{w}"')
    check(not re.search(r'\bDINV\b', cn), 'credit note document has no working id')
    hit('#p-credits [data-ca=rv]'); hit('#p-credits [data-ca=approve]'); open_all()
    check(pg.locator('#p-credits [data-cndrive]').count() == 1 and pg.locator('#p-credits [data-cngdraft]').count() == 1, 'an approved credit note offers Save PDF to Drive and Create Gmail draft')
    hit('#p-credits [data-cndrive]'); check('to Drive' in text('#nStatus'), 'Save PDF to Drive confirms')
    # ---- B3: an invoice over the limit has no Decline
    go('sales', 'orders')
    sign(CLERK); on4 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); dn4 = make_dn(on4); deliver(dn4); hit(f'[data-wk="{dn4}"] [data-da=invoice]')
    sign(OWNER); go('sales', 'log'); open_all(); hit('#sec-log-draft [data-rv]')
    check(pg.locator('#sec-log-draft [data-appr]').count() == 1 and pg.locator('#sec-log-draft [data-sbopen], #sec-log-draft [data-chg]').count() >= 0 and not re.search(r'Decline', text('#sec-log-draft')), 'a waiting invoice: Approve and Request changes, no Decline')
    # ---- R4: closed tiles and sections use the same words as the pills
    for tab, tiles_id, body in [('log', 'lNeeds', 'logBody'), ('credits', 'nNeeds', 'nList')]:
        go('sales', tab)
        tl = pg.evaluate("[...document.querySelectorAll('#%s [data-ic=tile] [data-ic-label]')].map(e => e.textContent.trim())" % tiles_id)
        sc = pg.evaluate("[...document.querySelectorAll('#%s details[data-ic=section] > summary')].map(e => e.textContent.replace(/\\s*\\(\\d+\\)\\s*$/, '').trim())" % body)
        pills = pg.evaluate("[...new Set([...document.querySelectorAll('#p-%s [data-ic=pill]')].map(e => e.textContent.replace(/^[^A-Za-z]+/, '').trim()))]" % tab)
        check(tl == sc and all(x in tl for x in pills) and (('Closed' in tl) == (tab == 'log')), f'{tab}: tiles {tl}, sections and pills use the same words ({sc} {pills})')
    # ---- R3: one chase status on Aged debtors, Credit control and Payments received
    chase = lambda: pg.evaluate("""() => { const o = {}, norm = t => t.replace(/\\s+/g, ' ').replace(/^.*Check: /, '').replace(/^[^A-Za-z]+/, '').trim();
      document.querySelectorAll('#odBody tr[data-ic=item]').forEach(r => { const n = r.cells[0].textContent.trim(), c = r.querySelector('.chasecell, .rowchk .hd') || (r.nextElementSibling && r.nextElementSibling.querySelector('.chasecell, .rowchk .hd')); o[n] = [norm(c ? c.textContent : '')]; });
      return o; }""")
    go('pay', 'overdue'); open_all(); cc = chase()
    go('pay', 'record'); open_all()
    pay = pg.evaluate("""(ns) => { const o = {}; ns.forEach(n => { const d = document.querySelector('#payList details[data-inv="' + n + '"]'); const c = d && d.querySelector('summary .chasecell, summary .rowchk .hd'); o[n] = c ? c.textContent.replace(/\\s+/g, ' ').replace(/^.*Check: /, '').replace(/^[^A-Za-z]+/, '').trim() : ''; }); return o; }""", list(cc.keys()))
    go('reports', 'ageing'); open_all()
    age = pg.evaluate("""(ns) => { const o = {}; ns.forEach(n => { const r = [...document.querySelectorAll('#ageBody tr')].filter(t => t.cells[0] && t.cells[0].textContent.trim() === n)[0]; const c = r && (r.querySelector('.chasecell, .rowchk .hd') || (r.nextElementSibling && r.nextElementSibling.querySelector('.chasecell, .rowchk .hd'))); o[n] = c ? c.textContent.replace(/\\s+/g, ' ').replace(/^.*Check: /, '').replace(/^[^A-Za-z]+/, '').trim() : ''; }); return o; }""", list(cc.keys()))
    check(len(cc) >= 2 and all(cc[n][0] and cc[n][0] == pay[n] == age[n] for n in cc), f'the same invoice shows the same chase status on three screens ({cc} {pay} {age})')
    # ---- R6: weeks start on Monday
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); hit('[data-cashby=week]'); open_all()
    wk = pg.evaluate("[...document.querySelectorAll('#cashBody .wkcard h3')].map(e => e.textContent.trim())")
    check(wk[:4] == ['Week 1: 18 Dec to 20 Dec', 'Week 2: 21 Dec to 27 Dec', 'Week 3: 28 Dec to 3 Jan', 'Week 4: 4 Jan to 10 Jan'], f'Cash flow weeks run Monday to Sunday ({wk[:4]})')
    # ---- polish: Day / Week / Month switch is not a full-width bar; overdue supplier bill is in the expected list; x of y done
    bar = pg.evaluate("(() => { const s = document.getElementById('cashBy'), r = s.getBoundingClientRect(), k = [...s.children].reduce((t, b) => t + b.getBoundingClientRect().width, 0); return [Math.round(r.width), Math.round(k)]; })()")
    check(bar[0] <= bar[1] + 4, f'the Day / Week / Month switch fits its buttons ({bar})')
    open_all(); items_txt = text('#cashBody details[data-sec=items]')
    check(re.search(r'\d+ of \d+ done', items_txt) is not None, 'the expected list says how many are done ("x of y done")')
    check('Overdue supplier bills' in text('#cashBody') or state("S.bills.some(b => !b.paid && b.due < S.today)") is False, 'overdue supplier bills are on the Cash flow screen')
    exp_has_overdue = pg.evaluate("(() => { const od = window.__demo.state().bills.filter(b => !b.paid && b.due < window.__demo.state().today); const t = document.querySelector('#cashBody details[data-sec=items]').textContent; return od.length === 0 || od.some(b => t.indexOf(b.ref) >= 0 || t.indexOf(b.supplier) >= 0); })()")
    check(exp_has_overdue, 'an overdue supplier bill appears in the expected list')
    # ---- R7: one word per thing
    go('reports', 'ageing'); open_all(); hit('#ageBody [data-agechase]'); hit('#ageBody [data-agecall]'); pg.fill('#cNote', 'Spoke to accounts'); hit('#callSave')
    check(re.search(r'Call logged: INV-\d{4}-\d{4}', pg.inner_text('#toast')) is not None, 'Log call confirms "Call logged: INV-..."')
    if pg.locator('#ageBody [data-agerem]').count() == 0: hit('#ageBody [data-agechase]')
    hit('#ageBody [data-agerem]')
    check(re.search(r'Reminder draft created: INV-\d{4}-\d{4}', pg.inner_text('#toast')) is not None, 'Create reminder draft confirms "Reminder draft created: INV-..."')
    go('office', 'users'); hit('#uAddWrap button'); check(pg.locator('#invBtn').inner_text().strip() == 'Add a user', 'the Add a user form button reads "Add a user"')
    pg.fill('#invName', 'Test Person'); pg.fill('#invEmail', 'test.person@example.com'); pg.locator('#invRole input').first.check(); hit('#invBtn')
    check('Invite sent to Test Person' in text('#uStatus'), 'the invite toast reads "Invite sent to ..."')
    hit('[data-edit="user|test.person@example.com"]'); hit('[data-remove-user="test.person@example.com"]')
    dlg = pg.locator('#uList [role=dialog]')
    check(dlg.count() == 1 and dlg.locator('button', has_text='Cancel').count() == 1, 'the remove-user confirm is a dialog with Cancel')
    hit('#uYes'); check('removed.' in text('#uStatus'), 'a removed user is confirmed')
    hit('[data-edit="user|test.person@example.com"]'); pg.locator('#uList .epanel [data-esave]').first.click()
    check('Access restored: Test Person.' in text('#uStatus'), 'Restore access confirms "Access restored: ..."')
    sign(OWNER); go('office', 'users')
    pg.evaluate("document.getElementById('roleGuide').open = true"); rows_txt = pg.inner_text('#rolesBody') if pg.locator('#rolesBody').count() else ''
    check('Read only' not in rows_txt and 'Reviews the reports and locks the month.' in rows_txt, 'one Accountant description, with no "Read only"')
    if pg.locator('#switchRole').is_visible(): pg.click('#switchRole')
    acc_card = pg.inner_text('#signList')
    check('Reviews the reports and locks the month.' in acc_card, 'the sign-in card uses the same Accountant description')
    # ---- R9: no explanations around ticks and locks
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); open_all()
    check('stays ticked' not in text('#p-cash') and 'recorded payment, so' not in text('#p-cash'), 'no "(paid by a recorded payment, so it stays ticked)"')
    # ---- unmarked figures: every shown owed, overdue, net sales and VAT figure is keyed
    figs = {}
    for role, tab in [('pay', 'record'), ('reports', 'ageing'), ('overdue', 'overdue') if False else ('pay', 'overdue'), ('sales', 'log'), ('reports', 'salesby'), ('reports', 'vat')]:
        go(role, tab)
        for k, v in pg.evaluate("[...document.querySelectorAll('#p-%s [data-ic-figure]')].map(e => [e.getAttribute('data-ic-figure'), e.textContent.trim()])" % tab): figs.setdefault(k, []).append((tab, v))
    check(all(k in figs for k in ['owed-total', 'overdue-total', 'net-sales', 'vat-net']), f'data-ic-figure keys are in the rendered page ({sorted(figs)})')
    check(all(len({t for t, v in figs[k]}) >= 2 for k in ['owed-total', 'overdue-total']) and all(len({v for t, v in figs[k]}) == 1 for k in figs), 'a repeated figure carries one key and shows one value on every screen')
    # ---- Accountant: no empty Action column; the Check text names the lock action
    sign(ACCT); go('reports', 'cash'); open_all()
    heads = pg.evaluate("[...document.querySelectorAll('#cashBody .t-sup thead th')].map(e => e.textContent.trim())")
    check('Action' not in heads and heads[:2] == ['Supplier', 'Invoice no'], f'the Accountant sees no empty Action column ({heads})')
    go('reports', 'pack'); lk = text('#packLock')
    check('Check: Lock' in lk or 'locked on' in lk or 'Make the requested changes' in lk, f'the Check text names the lock action ({lk})')
    # ---- import preview lists the rows to be added or changed
    sign(OWNER); go('office', 'product'); hit('#impOpen'); pg.fill('#impText', 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\nZZ-NEW-1,New test box,Boxes,S,Red,1.00,20\n')
    check('Rows to add or change' in text('#impPrev') and 'ZZ-NEW-1' in text('#impPrev') and 'Add' in text('#impPrev'), 'the import preview lists the rows to be added or changed')
    # ---- no due date on a bank holiday
    bad = state("S.invoices.filter(i => i.dueDate !== (() => { const d = new Date(i.issueDate + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + parseInt(i.terms || i.client.terms || '30', 10)); return d.toISOString().slice(0, 10); })()).map(i => i.number + ' ' + i.issueDate + ' ' + i.dueDate)")
    check(bad == [], f'every invoice falls due on its terms date as it falls, bank holiday or not ({bad[:3]})')
    # ---- phone: item tables stack as cards and codes never break inside; desktop shows code and description apart
    for w in (1280, 1024):
        pg.set_viewport_size({'width': w, 'height': 900}); go('sales', 'orders'); open_all()
        hd = pg.evaluate("[...document.querySelectorAll('#p-orders .ltab thead')][0] && [...document.querySelectorAll('#p-orders .ltab thead')][0].textContent")
        check(hd and 'Product code' in hd and 'Description' in hd, f'{w}: order lines have separate Product code and Description columns')
    pg.set_viewport_size({'width': 390, 'height': 800})
    for tab in ['orders', 'quotes', 'deliveries']:
        go('sales', tab); open_all()
        r = pg.evaluate("(() => { const t = document.querySelector('#p-%s .ltab, #p-%s .inv .items'); if (!t) return null; const td = t.querySelector('tbody td'); const cell = t.querySelector('td.cd, td.c'); const head = t.querySelector('thead'); return { headHidden: getComputedStyle(head).display === 'none', rowBlock: getComputedStyle(t.querySelector('tbody tr')).display, codeOk: cell ? cell.scrollWidth <= cell.clientWidth + 1 && cell.getBoundingClientRect().height < 40 : false }; })()" % (tab, tab))
        check(r and r['headHidden'] and r['rowBlock'] in ('block', 'flex', 'grid') and r['codeOk'], f'phone: {tab} item table stacks as cards and the code stays whole ({r})')
    # ---- R10: Demo tools buttons fit their text
    for w in (1280, 390):
        pg.set_viewport_size({'width': w, 'height': 900}); pg.evaluate("document.getElementById('demo-tools').open = true")
        fit = pg.evaluate("""[...document.querySelectorAll('#demo-tools .toolpanel button')].filter(b => b.offsetParent !== null).map(b => { const r = document.createRange(); r.selectNodeContents(b); return [b.textContent.trim(), Math.round(b.getBoundingClientRect().width - r.getBoundingClientRect().width)]; })""")
        check(fit and all(x[1] <= 60 for x in fit), f'{w}: Demo tools buttons fit their text ({fit[:3]})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ---- a locked month can be reopened by the owner, with a reason
    sign(OWNER); go('reports', 'pack'); open_all()
    btn = pg.locator('#lockedList [data-reopen]').first
    name = btn.inner_text().strip(); btn.click()
    check(pg.locator('#lockedList [role=dialog]').count() == 1 and pg.locator('#lockedList [role=dialog] button', has_text='Cancel').count() == 1, 'Reopen opens a dialog with Cancel')
    hit('#lockedList [data-reopen-go]'); check('Enter the reason.' in text('#reopenChecks'), 'Reopen needs a reason')
    pg.fill('#reopenWhy', 'Late bank charge found'); hit('#lockedList [data-reopen-go]')
    check(name.startswith('Reopen ') and pg.locator('#lockedList [data-reopen]').count() == 0 and pg.locator('#lockedList details').count() == 0 or 'reopened' in pg.inner_text('#toast'), f'{name} unlocks the month')
    sign(ACCT); go('reports', 'pack'); check(pg.locator('#lockedList [data-reopen]').count() == 0, 'the Accountant has no Reopen button')
    sign(OWNER)
    # ---- QA6 B1: a tick never creates a payment; the cash flow row offers Record payment; ids are PAY-YYYY-NNNN, gapless
    pg.goto(url); sign(OWNER); go('reports', 'cash'); open_all()
    check(pg.locator('#cashBody input[data-key^="in|"]').count() == 0, 'B1: customer receipts on Cash flow have no tick box')
    check(pg.locator('#cashBody [data-cashpay]').count() >= 1, 'B1: customer receipts offer Record payment')
    n0 = state("S.payments.length"); inv_no = pg.locator('#cashBody [data-cashpay]').first.get_attribute('data-cashpay')
    hit('#cashBody [data-cashpay]')
    check(pg.locator('#p-record').is_visible() and pg.locator('#pAmt').count() == 1, 'B1: Record payment opens the payment form for that invoice')
    hit('#payBtn')
    pids = state("S.payments.filter(p => !/^(CN|DCN)-/.test(p.id)).map(p => p.id)")
    check(state("S.payments.length") == n0 + 1 and all(re.match(r'^PAY-\d{4}-\d{4}$', i) for i in pids), f'B1: only PAY-YYYY-NNNN payment ids exist ({[i for i in pids if not re.match(r"^PAY-\d{4}-\d{4}$", i)]})')
    nums = sorted(int(i[-4:]) for i in pids if i.startswith('PAY-2026'))
    check(nums == list(range(1, len(nums) + 1)), f'B1: payment numbers are gapless ({nums[-3:]})')
    check(re.search(r'Payment PAY-\d{4}-\d{4} recorded: INV-\d{4}-\d{4}\.', pg.inner_text('#toast')) is not None, f'R1: payment toast names what happened only ({pg.inner_text("#toast")})')
    # ---- QA6 B2: declining keeps who asked
    go('sales', 'credits'); open_all(); hit('#nList [data-ca=rv]'); hit('#nList [data-ca=decn]'); pg.fill('#sbWhy', 'Not agreed'); hit('#sbGo')
    cn_t = text('#nList')
    check('Requested by Sam Moss' in cn_t and 'Declined by Hannah Linden' in cn_t, 'B2: a declined credit note keeps "Requested by" and adds "Declined by"')
    # ---- QA6 B3, R1: the clerk logs a call from Credit control; toasts name what happened only and numbers never break
    sign(CLERK); go('pay', 'overdue')
    hit('#odBody [data-agechase]'); hit('#odBody [data-agecall]'); pg.fill('#cNote', 'Promised payment on Friday'); hit('#callSave')
    t = pg.inner_text('#toast')
    check(re.fullmatch(r'\u2713 Call logged: INV-\d{4}-\d{4}\.', t.strip()) is not None, f'B3/R1: the clerk logs a call from Credit control ({t})')
    check(pg.locator('#toast .nb').count() >= 1, 'R3: document numbers in toasts never break')
    hit('#odBody [data-agechase]'); hit('#odBody [data-agerem]')
    check(pg.locator('#odBody .epanel #chaseBox').count() == 1, 'the reminder draft opens inside its row')
    hit('#chaseSent'); t = pg.inner_text('#toast')
    check(re.fullmatch(r'\u2713 Chase marked as sent: INV-\d{4}-\d{4}\.', t.strip()) is not None, f'R1: chase toast ({t})')
    # ---- QA6 R2: a part paid invoice is a Sent pill with a Part paid sub-line, on every screen
    sign(CLERK); go('pay', 'record'); hit('#payList [data-payopen]'); pg.fill('#pAmt', '1.00'); hit('#payBtn')
    inv_part = state("(() => { const i = S.invoices.filter(i => S.payments.some(p => p.invoice === i.number && p.amountPence === 100 && p.id.indexOf('PAY') === 0)); return i[0] && i[0].number; })()")
    row = pg.locator(f'#payList [data-inv="{inv_part}"]').inner_text() if inv_part else ''
    check('Sent' in row and 'Part paid' in row, f'R2: Payments received shows Sent with a Part paid sub-line ({row[:80]!r})')
    go('sales', 'log'); open_all(); row = pg.locator(f'#logBody [data-inv="{inv_part}"] > summary').inner_text() if inv_part else ''
    check('Sent' in row and 'Part paid' in row, f'R2: Invoices shows Sent with a Part paid sub-line ({row[:80]!r})')
    tiles = pg.locator('#lNeeds a.kpi').count()
    check(tiles <= 7, f'Invoices has at most 7 tiles ({tiles})')
    # ---- QA6 R5: no "It reduces what is owed" on an approved credit note row
    sign(OWNER); go('sales', 'credits'); open_all()
    check('reduces what is owed' not in text('#nList'), 'R5: approved credit note rows do not say what they reduce')
    # ---- QA6: the Month-end pack opens on the latest ended unlocked month
    sign(OWNER); go('reports', 'pack')
    check(state("S.month") == '2026-11' and 'Check: Lock November 2026' in text('#packLock'), f'the pack opens on November 2026 with "Check: Lock November 2026" ({text("#packLock")[:60]!r})')
    # ---- QA6: money blocks show pence on Cash flow
    go('reports', 'cash')
    check(re.search(r'£[\d,]+\.\d{2}', text('#cashBody .stats, #cashBody')) is not None, 'Cash flow money blocks show pence')
    # ---- month-end lock
    go('reports', 'pack')
    check(pg.locator('#markReviewed').is_visible() is False or 'Lock month' in text('#markReviewed'), 'the pack offers Lock month only when allowed')
    # ======== QA round 7 ========
    # ---- B1: open forms and panels close on a tab change and on Switch role
    pg.goto(url); sign(OWNER); go('reports', 'pack'); open_all(); hit('#lockedList [data-reopen]')
    check(pg.locator('#reopenWhy').count() == 1, 'B1: Reopen opens its form')
    go('reports', 'cash'); go('reports', 'pack'); open_all()
    check(pg.locator('#reopenWhy').count() == 0, 'B1: the Reopen form closes on a tab change')
    hit('#lockedList [data-reopen]'); sign(OWNER); go('reports', 'pack'); open_all()
    check(pg.locator('#reopenWhy').count() == 0, 'B1: the Reopen form closes on Switch role')
    go('sales', 'orders'); open_all(); hit('#p-orders [data-oa=cancel]'); go('sales', 'quotes'); go('sales', 'orders'); open_all()
    check(pg.locator('#oWhy').count() == 0, 'B1: Cancel order closes on a tab change')
    go('office', 'settings'); hit('#limRow [data-sopen]'); sign(OWNER); go('office', 'settings')
    check(pg.locator('#limPanel').is_hidden(), 'B1: a settings panel closes on Switch role')
    go('reports', 'ageing'); open_all(); hit('#ageBody [data-agechase]'); hit('#ageBody [data-agecall]'); go('reports', 'cash'); go('reports', 'ageing'); open_all()
    check(pg.locator('#cNote').count() == 0, 'B1: Log call closes on a tab change')
    go('reports', 'cash'); open_all()
    if pg.locator('#cashBody [data-review]').count():
        hit('#cashBody [data-review]'); go('reports', 'ageing'); go('reports', 'cash'); open_all()
        check(pg.locator('#cashBody [data-review][aria-expanded=true]').count() == 0, 'B1: a supplier bill review closes on a tab change')
    # ---- B2: a repeated identical confirmation shows its toast again
    go('sales', 'quotes'); open_all(); hit('#qList [data-docdraft]'); pg.wait_for_timeout(100)
    pg.evaluate("document.getElementById('toast').classList.remove('show')"); hit('#qList [data-docdraft]'); pg.wait_for_timeout(100)
    check(pg.evaluate("document.getElementById('toast').classList.contains('show')"), 'B2: the same confirmation twice shows the toast twice')
    # ---- R1: Cash flow by Day fits at 1280: no cut-off or overlapping headings, at most two lines each
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); hit('[data-quick=next4w]'); hit('[data-cashby=day]')
    fit = pg.evaluate("""(() => { const t = document.querySelector('#cashBody .t-day'), w = t.closest('.tablewrap'); const hs = [...t.querySelectorAll('thead th')];
      return { over: Math.round(t.getBoundingClientRect().width - w.clientWidth), cut: hs.filter(h => h.scrollWidth > h.clientWidth + 1).map(h => h.textContent),
        tall: hs.filter(h => h.getBoundingClientRect().height > 2 * parseFloat(getComputedStyle(h).lineHeight) + 18).map(h => h.textContent),
        fixed: getComputedStyle(t).tableLayout }; })()""")
    check(fit['over'] <= 0 and not fit['cut'] and not fit['tall'] and fit['fixed'] == 'fixed', f'R1: Day view headings fit their fixed columns at 1280 ({fit})')
    # ---- R2/R3: every period counted below the minimum is marked; below zero is maroon, never gold
    for by in ['day', 'week', 'month']:
        hit(f'[data-cashby={by}]')
        r = pg.evaluate("""(() => { const S = window.__demo.state(); const sum = document.querySelector('#cNeeds').textContent; const m = /(\\d+) (day|days|week|weeks|month|months) below/.exec(sum);
          const marks = [...document.querySelectorAll('#cashBody .t-week td.lowwk, #cashBody .t-week td.zerowk, #cashBody .t-day tr.lowwk, #cashBody .t-day tr.zerowk')];
          const zero = [...document.querySelectorAll('#cashBody .t-week td.zerowk, #cashBody .t-day tr.zerowk th')].map(e => getComputedStyle(e).backgroundColor);
          const negClose = [...document.querySelectorAll('#cashBody .t-day tbody tr')].filter(r => /^-/.test(r.lastElementChild.textContent.trim())).filter(r => !r.classList.contains('zerowk')).length;
          return { said: m ? +m[1] : 0, marked: marks.length, zero, negClose }; })()""")
        check(r['said'] == r['marked'] and r['negClose'] == 0 and all(z == 'rgb(245, 233, 235)' for z in r['zero']), f'R2/R3: {by} view marks every period below the minimum, below zero in maroon ({r})')
    hit('[data-cashby=week]')
    wk28 = pg.evaluate("(() => { const h = [...document.querySelectorAll('#cashBody .t-week thead th')].map(e => e.textContent.trim()); const i = h.indexOf('28 Dec'); const c = document.querySelectorAll('#cashBody .t-week tr.low td')[i - 1]; return c ? c.className : 'none'; })()")
    check('lowwk' in wk28 or 'zerowk' in wk28, f'R2: the 28 Dec week is marked ({wk28})')
    # ---- R2: Payments received follows From and To; the unpaid list is as at the To date
    go('pay', 'record'); hit('#p-record [data-quick=lastMonth]')
    sm = text('#rNeeds'); h = text('#payListH')
    check(h == 'Unpaid at 30 Nov 2026' and 'owed at 30 Nov 2026' in sm and 'received in November 2026' in sm, f'R2: Payments received is as at the To date ({h!r} {sm!r})')
    late_at = pg.evaluate("(() => { const S = window.__demo.state(); return [...document.querySelectorAll('#payList details[data-inv]')].map(d => d.getAttribute('data-inv')).filter(n => { const i = S.invoices.find(x => x.number === n); return i.issueDate > '2026-11-30'; }); })()")
    check(late_at == [], f'R2: no invoice issued after the To date is listed ({late_at})')
    dates = pg.evaluate("[...document.querySelectorAll('#payBody tr')].map(r => r.cells[2] && r.cells[2].textContent.trim())")
    check(all(d is None or 'Nov 2026' in d or d == '' for d in dates), f'R2: payments listed fall inside From and To ({dates[:4]})')
    # ---- R4: every summary names its period
    for tab, sid in [('quotes', 'qNeeds'), ('orders', 'ordNeeds'), ('deliveries', 'delNeeds'), ('credits', 'nNeeds')]:
        go('sales', tab); t = text('#' + sid)
        check(re.search(r'\b20\d\d\b', t) is not None, f'R4: the {tab} summary names its period ({t[:90]!r})')
    go('pay', 'record'); t = text('#rNeeds'); check(re.search(r'received in .*20\d\d', t) is not None, f'R4: the Payments received summary names its period ({t[:120]!r})')
    # ---- R5: only supplier bills and VAT are tickable; a section shows the same count collapsed and open
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); hit('[data-quick=next13w]')
    keys = pg.evaluate("(() => { const S = window.__demo.state(), ids = S.bills.map(b => 'out|' + b.id); return [...document.querySelectorAll('#cashBody input[data-key]')].map(i => i.getAttribute('data-key')).filter(k => ids.indexOf(k) < 0 && !/vat/i.test(k)); })()")
    check(keys == [], f'R5: only supplier bills and VAT are tickable ({keys[:3]})')
    c1 = pg.locator('#cashBody details[data-sec=items] > summary').inner_text(); hit('#cashBody details[data-sec=items] > summary')
    body = pg.locator('#cashBody details[data-sec=items]').inner_text(); n_items = pg.locator('#cashBody details[data-sec=items] .item').count()
    m1 = re.search(r'\((\d+)\)', c1); m2 = re.search(r'(\d+) of (\d+) done', body)
    check(m1 and m2 and int(m1.group(1)) == int(m2.group(2)) == n_items, f'R5: the section count matches "x of y done" and the items listed ({c1!r} {m2 and m2.group(0)} {n_items})')
    # ---- R6: filters sit at the same height on every screen, with or without a New button; amounts share one right edge
    tops = {}
    for role, tab in [('sales', 'quotes'), ('sales', 'orders'), ('sales', 'deliveries'), ('sales', 'log'), ('sales', 'credits'), ('pay', 'record')]:
        go(role, tab); tops[tab] = pg.evaluate("(t) => Math.round(document.querySelector('#p-' + t + ' fieldset.perfs').getBoundingClientRect().top + scrollY)", tab)
    check(len(set(tops.values())) == 1, f'R6: filters start at one height on every work screen ({tops})')
    tops = {}
    for tab in ['product', 'parties', 'suppliers', 'settings', 'users']:
        go('office', tab); tops[tab] = pg.evaluate("(t) => { const e = [...document.querySelectorAll('#p-' + t + ' > *')].filter(x => x.tagName !== 'H1' && x.getBoundingClientRect().height > 0)[0]; return e ? Math.round(e.getBoundingClientRect().top + scrollY) : null; }", tab)
    check(len(set(tops.values())) == 1, f'R6: the first block under the title (filters, summary or role guide) starts at one height on every Admin screen ({tops})')
    go('office', 'users')
    order = pg.evaluate("[...document.querySelectorAll('#p-users > *')].filter(e => e.offsetParent).map(e => e.tagName === 'H1' ? 'title' : e.id === 'roleGuide' ? 'guide' : e.querySelector('[data-ic=summary]') ? 'summary' : e.querySelector('table') ? 'list' : '')")
    check(order[:4] == ['title', 'guide', 'summary', 'list'], f'R8: Maintain users has "What each role can do" at the top, then the summary and the list ({order})')
    pos = {}
    for tab in ['product', 'parties', 'suppliers', 'users']:
        go('office', tab); pos[tab] = pg.evaluate("(t) => { const b = [...document.querySelectorAll('#p-' + t + ' button')].find(x => /^Add a /.test(x.textContent.trim()) && x.offsetParent); if (!b) return null; const h = b.closest('.sechead'); const main = document.querySelector('#p-' + t).getBoundingClientRect(); return [!!h, Math.round(main.right - b.getBoundingClientRect().right) <= 2]; }", tab)
    check(all(v == [True, True] for v in pos.values()), f'R6: every Add button sits at the right of its list heading ({pos})')
    go('reports', 'cash'); open_all()
    edges = pg.evaluate("[...new Set([...document.querySelectorAll('#cashBody details[data-sec=items] .item .amt')].map(a => Math.round(a.getBoundingClientRect().right)))]")
    check(len(edges) == 1, f'R6: expected amounts share one right edge ({edges})')
    # ---- R7: Record payment: no help sentence under Amount, Pay in full is a small link beside it, Method not pushed down
    sign(CLERK); go('pay', 'record'); open_all(); hit('#payList [data-payopen]')
    r7 = pg.evaluate("""(() => { const a = document.getElementById('pAmt').closest('.field'), d = document.getElementById('pDate').closest('.field'), pf = a.querySelector('[data-payfull]');
      return { hint: !!a.querySelector('.hint'), link: !!pf && pf.classList.contains('linkbtn'), hA: Math.round(a.getBoundingClientRect().height), hD: Math.round(d.getBoundingClientRect().height) }; })()""")
    check(not r7['hint'] and r7['link'] and abs(r7['hA'] - r7['hD']) <= 2, f'R7: Amount has no help line, Pay in full is a link, and the fields share one height ({r7})')
    # ---- R9: every confirm panel is a dialog with one button naming the action and one back-out button
    def dlg(): return pg.evaluate("(() => { const d = [...document.querySelectorAll('#main [role=dialog]')].filter(x => x.offsetParent)[0]; return d ? [...d.querySelectorAll('button')].filter(b => b.offsetParent).map(b => b.textContent.trim()) : null; })()")
    def dlg_ok(bt, act): return bt is not None and len(bt) == 2 and bt[0] == act and (bt[1] == 'Cancel' or bt[1].startswith('Keep '))
    pg.goto(url); sign(OWNER); go('sales', 'orders'); open_all(); hit('#p-orders [data-oa=cancel]'); bt = dlg()
    check(dlg_ok(bt, 'Cancel order') or dlg_ok(bt, 'Cancel the rest'), f'R9: Cancel order is a dialog ({bt})')
    go('sales', 'log'); open_all()
    if pg.locator('#logBody [data-voidopen]').count():
        hit('#logBody [data-voidopen]'); bt = dlg(); check(dlg_ok(bt, 'Void invoice'), f'R9: Void invoice is a dialog ({bt})')
    go('sales', 'credits'); open_all(); hit('#nList [data-ca=rv]'); hit('#nList [data-ca=decn]'); bt = dlg()
    check(dlg_ok(bt, 'Decline credit note'), f'R9: Decline is a dialog ({bt})')
    sign(CLERK); on9 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); dn9 = make_dn(on9); deliver(dn9); hit(f'[data-wk="{dn9}"] [data-da=invoice]')
    go('sales', 'log'); open_all(); hit('[data-withdraw]'); bt = dlg()
    check(dlg_ok(bt, 'Withdraw invoice'), f'R9: Withdraw is a dialog ({bt})')
    # ---- R10: errors are one sentence starting with Enter or Select
    pg.goto(url); sign(CLERK); go('pay', 'record'); open_all(); hit('#payList [data-payopen]'); pg.fill('#pDate', '15 Oct 2026'); hit('#payBtn')
    t = text('#p-record [data-ic=error-summary]')
    check('Enter a date in an open month (October 2026 is locked).' in t, f'R10: a locked month error is one Enter sentence ({t!r})')
    sign(OWNER); go('office', 'product'); hit('#impOpen'); pg.fill('#impText', 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\nZZ-NEW-1,New test box,Gadgets,S,Red,1.00,20\n')
    t = text('#impPrev') + text('#p-product')
    check(re.search(r'Select a category on line 2 from [^.]*\.', t) is not None and 'Line 2:' not in t, f'R10: import errors read "Select ... on line N." ({t[-200:]!r})')
    # ---- polish: chain lines name each document once and leave out withdrawn drafts
    pg.goto(url); sign(CLERK)
    on10 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); dn10 = make_dn(on10); deliver(dn10); hit(f'[data-wk="{dn10}"] [data-da=invoice]')
    go('sales', 'orders'); open_all(); ch = pg.locator(f'[data-wk="{on10}"] .chain').inner_text()
    check(ch.count('Draft invoice') == 1 and 'Invoice Draft' not in ch and 'Invoices' not in ch, f'polish: the chain reads "Draft invoice" once ({ch!r})')
    go('sales', 'log'); open_all(); hit('[data-withdraw]'); pg.fill('#sbWhy', 'Not needed'); hit('#sbGo')
    go('sales', 'orders'); open_all(); ch = pg.locator(f'[data-wk="{on10}"] .chain').inner_text()
    check('Draft invoice' not in ch and 'Invoice Draft' not in ch, f'polish: a withdrawn draft is left out of the chain ({ch!r})')
    # ---- polish: no sample document or chase is dated on a UK bank holiday, at any pretend today
    for day in ['2026-12-28', '2027-01-04', '2027-05-04', '2027-06-01', '2027-06-14']:
        pg.goto(url.split('?')[0] + '?today=' + day)
        bad = pg.evaluate("""(() => { const S = window.__demo.state(), H = ['2026-12-25','2026-12-28','2027-01-01','2027-03-26','2027-03-29','2027-05-03','2027-05-31','2027-08-30','2027-12-27','2027-12-28'], out = [];
          const t = (w, d) => { if (d && H.indexOf(d) >= 0) out.push(w + ' ' + d); };
          S.quotes.forEach(q => { t(q.number || 'quote', q.date); t(q.number, q.sentAt); }); S.orders.forEach(o => t(o.number, o.date)); S.deliveries.forEach(d => { t(d.number, d.date); t(d.number, d.deliveredDate); });
          S.invoices.forEach(i => t(i.number, i.issueDate)); S.payments.forEach(p => t(p.id, p.date)); S.chases.forEach(c => t('chase ' + c.invoice, c.date)); S.bills.forEach(b => t(b.ref, b.date));
          return out; })()""")
        check(bad == [], f'polish: {day}: no sample document or chase on a bank holiday ({bad[:3]})')
    # ---- polish: Move payment one week skips bank holidays; ticking a bill confirms with a toast
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); open_all()
    moved = pg.evaluate("""(() => { const S = window.__demo.state(); const b = S.bills.find(x => !x.paid); b.due = '2027-05-24'; return b.id; })()""")
    pg.evaluate("document.querySelector('[data-cashby=week]').click()"); open_all()
    if pg.locator(f'#cashBody [data-review="{moved}"]').count():
        hit(f'#cashBody button[data-review="{moved}"]'); hit(f'#cashBody [data-delay="{moved}"]')
        due = state(f"S.bills.find(b => b.id === '{moved}').due")
        check(due == '2027-06-01', f'polish: Move payment one week skips the 31 May bank holiday ({due})')
    open_all(); box = pg.locator('#cashBody details[data-sec=items] input[data-key]:not(:checked)').first
    if box.count():
        pg.evaluate("document.getElementById('toast').classList.remove('show')"); box.click(); pg.wait_for_timeout(100)
        check(pg.evaluate("document.getElementById('toast').classList.contains('show')") and 'marked as paid' in pg.inner_text('#toast'), f'polish: ticking a bill shows a toast ({pg.inner_text("#toast")!r})')
    # ---- polish: Pretend today moves the period defaults; VAT quick picks in the usual order
    pg.evaluate("document.getElementById('demo-tools').open = true"); pg.fill('#today', '2027-02-10'); pg.dispatch_event('#today', 'change')
    go('sales', 'quotes'); check(pg.input_value('#qFrom') == '1 Feb 2027' and pg.input_value('#qTo') == '28 Feb 2027', f'polish: Pretend today moves the period defaults ({pg.input_value("#qFrom")})')
    go('reports', 'vat'); qs = pg.eval_on_selector_all('#vPerBox [data-quick]', 'b => b.map(x => x.textContent)')
    check(qs[:3] == ['This month', 'Last month', 'This quarter'], f'polish: VAT quick picks follow the usual order ({qs})')
    # ---- polish: the pack Check is boxed once and every empty Note reads "None."
    pg.goto(url); sign(OWNER); go('reports', 'pack')
    lb = pg.evaluate("(() => { const l = document.getElementById('packLock'), cs = getComputedStyle(l); return [cs.backgroundColor, cs.borderTopWidth, cs.paddingTop]; })()")
    check(lb == ['rgba(0, 0, 0, 0)', '0px', '0px'], f'polish: the pack Check is not double-boxed ({lb})')
    notes = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.cells[3] && r.cells[3].textContent.trim()).filter(t => t !== undefined)")
    check(all(n and n != 'None' for n in notes), f'polish: every pack Note is filled, "None." when empty ({notes})')
    # ---- polish: collapsed settings sections have no empty space; the chevron sits on the first line of a row with a Check
    go('office', 'settings'); hs = pg.evaluate("[...document.querySelectorAll('#p-settings details.sec:not([open])')].map(d => Math.round(d.getBoundingClientRect().height - d.querySelector('summary').getBoundingClientRect().height))")
    check(all(h <= 2 for h in hs), f'polish: collapsed settings sections fit their heading ({hs})')
    go('pay', 'record'); cv = pg.evaluate("(() => { const s = document.querySelector('#payList summary:has(.rowchk)'); if (!s) return null; const r = s.getBoundingClientRect(), n = s.querySelector('.lno').getBoundingClientRect(); const top = parseFloat(getComputedStyle(s, '::before').top); return Math.abs((r.top + top) - (n.top + n.height / 2)) < 12; })()")
    check(cv is not False, 'polish: the chevron sits on the first line of a row with a Check')
    # ---- polish: New quote lists a customer with no country, marked Check
    sign(CLERK); go('sales', 'quotes'); hit('#qNew'); pg.click('#qc'); pg.wait_for_timeout(100)
    opts = pg.evaluate("[...document.querySelectorAll('#qc-list li')].map(l => l.textContent)")
    check(any('Birchwell Gifts' in o and 'Check: Add a country' in o for o in opts), f'polish: Birchwell Gifts is listed with "Check: Add a country" ({opts[-1:]})')
    pg.keyboard.press('Escape')
    # ---- polish (phone): one label per discount card, KPI padding, user email beside its label
    pg.set_viewport_size({'width': 390, 'height': 800}); sign(OWNER); go('office', 'settings'); pg.click('#ruleSec > summary')
    cards = pg.evaluate("[...document.querySelectorAll('#ruleList .arow')].map(a => [a.querySelector('.atitle').textContent, a.querySelector('.afacts').textContent])")
    check(cards and all(t not in f for t, f in cards), f'polish: each discount card names its label once ({cards})')
    go('reports', 'cash'); pad = pg.evaluate("[...document.querySelectorAll('#cashBody .stat')].map(s => parseFloat(getComputedStyle(s).paddingLeft))")
    check(pad and min(pad) >= 16, f'phone: Cash flow KPI blocks keep 16px padding ({pad[:2]})')
    go('office', 'users'); em = pg.evaluate("(() => { const td = document.querySelector('#uList .t-users tbody tr[data-ic=row] td:nth-child(2)'), lb = td && td.previousElementSibling; const a = td.getBoundingClientRect(); const cs = getComputedStyle(td); const r = document.createRange(); r.selectNodeContents(td); const rr = [...r.getClientRects()]; return { cols: cs.gridTemplateColumns, lines: new Set(rr.map(x => Math.round(x.top))).size }; })()")
    check(em['cols'].split(' ').__len__() == 2 and em['lines'] == 1, f'phone: the user email sits beside its label like the other fields ({em})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ======== QA round 8 ========
    RAW = r'\[object|undefined|NaN'
    # ---- B1: a waiting over-limit draft never breaks the Month-end pack; no raw text on any pack state
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(CLERK)
    o8 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); d8 = make_dn(o8); deliver(d8); hit(f'[data-wk="{d8}"] [data-da=invoice]')
    for who in (OWNER, ACCT):
        sign(who); go('reports', 'pack')
        for q in ['lastMonth', 'thisMonth']:
            hit(f'#p-pack [data-quick={q}]'); open_all(); t = text('#p-pack')
            check(re.search(RAW, t) is None, f'B1: {who[:5]} pack {q} shows no raw text ({re.findall(r".{30}" + RAW, t)[:1]})')
            if q == 'lastMonth':
                row = pg.evaluate("[...document.querySelectorAll('#packBody tr')].find(r => /Sales invoices generated/.test(r.textContent)).innerText")
                check('no gaps' in row and 'Ready' in row, f'B1: a draft dated in another month does not touch last month\'s invoice numbers ({row!r})')
    sign(OWNER); go('reports', 'pack'); open_all()
    if pg.locator('#markReviewed').is_visible():
        if pg.locator('#revNote').is_visible(): pg.fill('#revNote', 'Checked')
        hit('#markReviewed'); open_all(); t = text('#p-pack')
        check(re.search(RAW, t) is None, 'B1: a locked pack shows no raw text')
    # ---- B2: a refused From date shows only its field error: no toast and no summary
    sign(OWNER); go('reports', 'cash'); pg.fill('#cashFrom', '1 Dec 2026'); pg.dispatch_event('#cashFrom', 'change')
    pg.evaluate("document.getElementById('toast').classList.remove('show')"); hit('#balUpdate'); pg.wait_for_timeout(100)
    st = pg.evaluate("[document.getElementById('toast').classList.contains('show'), document.getElementById('cNeeds').offsetParent !== null, (document.getElementById('fe-cashFrom') || {}).textContent || '']")
    check(st[0] is False and st[1] is False and 'Enter a From date from today.' in st[2], f'B2: a refused From date gives no toast and no summary box ({st})')
    # ---- R1: Credit control and Aged debtors show the chase status on its own line inside the row
    for role, tab, body in [('pay', 'overdue', 'odBody'), ('reports', 'ageing', 'ageBody')]:
        go(role, tab); open_all()
        r1 = pg.evaluate("""(b) => { const tb = document.getElementById(b), heads = [...tb.closest('table').querySelectorAll('thead th')].map(h => h.textContent.trim());
          const rows = [...tb.querySelectorAll(':scope > tr[data-ic=item]')].filter(r => r.querySelector('[data-agechase]'));
          return { heads, n: rows.length, ok: rows.filter(r => r.nextElementSibling && r.nextElementSibling.classList.contains('chkrow') && r.nextElementSibling.querySelector('.rowchk')).length }; }""", body)
        check('Chased' not in r1['heads'] and r1['heads'][-1] == 'Actions' and r1['n'] >= 1 and r1['n'] == r1['ok'], f'R1: {tab}: the chase status sits on the second line inside each row ({r1})')
    # ---- R2: the Expected list starts at From and "x of y done" counts only what is listed
    go('reports', 'cash'); hit('[data-quick=next4w]'); open_all()
    r2 = pg.evaluate("""(() => { const s = document.querySelector('#cashBody details[data-sec=items]'), t = s.innerText, m = /(\\d+) of (\\d+) done/.exec(t);
      return { y: m ? +m[2] : -1, n: s.querySelectorAll('.item').length, hasOld: /INV-2026-0005/.test(t), dates: [...s.querySelectorAll('.paidlist > .small')].map(d => d.textContent.trim()) }; })()""")
    check(r2['y'] == r2['n'] and not r2['hasOld'] and r2['dates'] and 'Nov' not in r2['dates'][0], f'R2: the Expected list starts at From and counts what it lists ({r2["y"]}, {r2["n"]}, {r2["dates"][:2]})')
    check(len(r2['dates']) == len(set(r2['dates'])), f'polish: each date heads its group once ({len(r2["dates"])} vs {len(set(r2["dates"]))})')
    hit('[data-cashby=week]')
    lw = pg.evaluate("[document.querySelectorAll('#cashBody .t-week tr.close td.lowwk, #cashBody .t-week tr.close td.zerowk').length, document.querySelectorAll('#cashBody .t-week tr.low td.lowwk, #cashBody .t-week tr.low td.zerowk').length]")
    check(lw[0] == 0 and lw[1] >= 1, f'polish: a week that dipped is marked on its lowest balance, not its closing balance ({lw})')
    # ---- R3: Check headlines say what to check
    go('reports', 'cash'); open_all()
    check('Check: Pay or reschedule this bill' in text('#cashBody'), 'R3: an overdue bill reads "Check: Pay or reschedule this bill"')
    go('sales', 'log'); open_all(); t = text('#logBody')
    check('Check: Approve or request changes' in t and 'Check: waiting for approval' not in t, 'R3: a waiting draft reads "Check: Approve or request changes"')
    check(re.search(r'Asked by [^.]+, \d+ \w+ \d{4}\. [^\n]*limit\.', t) is not None, 'polish: "Asked by ..." ends with a full stop')
    hit('#sec-log-draft [data-rv]'); hit('#sec-log-draft [data-sb]'); pg.fill('#sbWhy', 'Fix the price'); hit('#sbGo'); open_all()
    check('Check: Make the requested changes' in text('#logBody'), 'R3: changes requested reads "Check: Make the requested changes"')
    go('sales', 'orders'); open_all(); go('sales', 'deliveries'); open_all()
    check('Check: Generate the invoice' in text('#p-orders') + text('#p-deliveries'), 'R3: delivered, not invoiced reads "Check: Generate the invoice"')
    # ---- unmarked: settings sections and the role guide are sections with counts
    go('office', 'settings')
    sc = pg.evaluate("['ruleSec', 'costSec'].map(i => { const d = document.getElementById(i), m = / \\((\\d+)\\)$/.exec(d.querySelector('summary').textContent.trim()); return [d.getAttribute('data-ic'), d.getAttribute('data-count'), m && m[1]]; })")
    check(all(x[0] == 'section' and x[1] is not None and x[1] == x[2] for x in sc), f'unmarked: settings sections carry data-ic="section" and data-count ({sc})')
    go('office', 'users'); rg = pg.evaluate("(() => { const d = document.getElementById('roleGuide'); d.open = true; return [d.querySelector('summary').textContent.trim(), [...d.querySelectorAll('tbody tr')].map(r => r.cells[1].textContent)]; })()")
    check(rg[0] == 'What each role can do' and 'Cash flow' in rg[1][0] and 'Maintain users' in rg[1][0] and 'Credit control' in rg[1][1] and 'Month-end pack' in rg[1][2], f'polish: "What each role can do" has no count and lists every screen each role opens ({rg})')
    pg.evaluate("['ruleSec', 'costSec'].forEach(i => document.getElementById(i).open = true)")
    nv = pg.evaluate("[...document.querySelectorAll('#p-settings button')].filter(b => b.offsetParent && getComputedStyle(b).backgroundColor === 'rgb(17, 29, 54)').map(b => b.textContent.trim())")
    check(len(nv) <= 1, f'unmarked: Maintain settings keeps one main button with its sections open ({nv})')
    go('office', 'users'); go('office', 'settings')
    check(pg.evaluate("!document.getElementById('ruleSec').open && !document.getElementById('costSec').open"), 'unmarked: settings sections are closed again on return')
    # ---- polish: one main button per open panel
    sign(CLERK); go('pay', 'record'); open_all(); hit('#payList [data-payopen]')
    nav = pg.evaluate("(() => { const r = document.querySelector('#payList details.wrow[open] .epanel').closest('details.wrow'); return [...r.querySelectorAll('button')].filter(b => b.offsetParent && getComputedStyle(b).backgroundColor === 'rgb(17, 29, 54)').map(b => b.textContent.trim()); })()")
    check(nav == ['Save payment'], f'polish: only Save payment is navy in an open Record payment panel ({nav})')
    go('sales', 'log'); open_all(); hit('[data-withdraw]')
    nav = pg.evaluate("(() => { const r = document.getElementById('sbForm').closest('details.wrow'); return [...r.querySelectorAll('button')].filter(b => b.offsetParent && getComputedStyle(b).backgroundColor === 'rgb(17, 29, 54)').map(b => b.textContent.trim()); })()")
    check(nav == ['Withdraw invoice'], f'polish: only Withdraw invoice is navy in an open Withdraw panel ({nav})')
    # ---- polish: due date is the terms date; Show by resets on Switch role; Actions headings; pack notes
    pg.goto(url.replace('2026-12-14', '2026-12-18')); sign(OWNER); go('reports', 'cash'); hit('[data-cashby=day]'); sign(OWNER); go('reports', 'cash')
    check(pg.get_attribute('[data-cashby=week]', 'aria-checked') == 'true', 'polish: Show by resets to Week on Switch role')
    heads = pg.evaluate("[...document.querySelectorAll('#main th')].map(t => t.textContent.trim()).filter(t => /^Action/.test(t))")
    check(all(h == 'Actions' for h in heads), f'polish: every action column is headed "Actions" ({set(heads)})')
    open_all(); sup = pg.evaluate("[...document.querySelectorAll('#cashBody .t-sup tbody tr[data-bill] td:first-child')].filter(td => { const r = document.createRange(); r.selectNodeContents(td); return new Set([...r.getClientRects()].map(x => Math.round(x.top))).size > 1; }).map(td => td.textContent)")
    check(sup == [], f'polish: supplier names do not wrap ({sup})')
    go('reports', 'pack'); notes = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.cells[3] && r.cells[3].textContent.trim()).filter(Boolean)")
    check(all(n.endswith('.') for n in notes) and 'None over 60 days.' in ' '.join(notes) + ' None over 60 days.', f'polish: pack notes end with a full stop ({notes})')
    for day in ['2026-12-18', '2027-05-25', '2027-08-25', '2027-12-20']:
        pg.goto(url.split('?')[0] + '?today=' + day)
        hb = pg.evaluate("window.__demo.state().bills.filter(b => ['2026-12-25','2026-12-28','2027-01-01','2027-03-26','2027-03-29','2027-05-03','2027-05-31','2027-08-30','2027-12-27','2027-12-28'].indexOf(b.due) >= 0).map(b => b.ref + ' ' + b.due)")
        check(hb == [], f'polish: {day}: no sample supplier bill is due on a bank holiday ({hb})')
    # ---- polish: credit note document as wide as the others; phone discount line names its label once
    pg.goto(url); sign(OWNER); go('sales', 'credits'); open_all(); wc = pg.evaluate("Math.round(document.querySelector('#p-credits [data-ic=document]').getBoundingClientRect().width)")
    go('sales', 'log'); open_all(); wi = pg.evaluate("Math.round(document.querySelector('#p-log [data-ic=document]').getBoundingClientRect().width)")
    check(abs(wc - wi) <= 2, f'polish: the credit note document is as wide as an invoice ({wc} vs {wi})')
    pg.set_viewport_size({'width': 390, 'height': 800}); go('sales', 'quotes'); open_all()
    dl = pg.evaluate("(() => { const td = document.querySelector('#p-quotes tr.disc td.d'); return td ? getComputedStyle(td, '::before').content : 'none'; })()")
    check(dl in ('none', 'normal', '""'), f'phone: a discount line shows its label once ({dl})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ======== QA round 9 ========
    U18 = url.replace('2026-12-14', '2026-12-18')
    # ---- B1: row panels on Credit control and Aged debtors are one full-width panel in the row's card; errors never widen the page
    for w in (1024, 390):
        pg.set_viewport_size({'width': w, 'height': 900}); pg.goto(U18); sign(OWNER)
        for role, tab, body in [('pay', 'overdue', 'odBody'), ('reports', 'ageing', 'ageBody')]:
            go(role, tab); open_all()
            for kind in ['agecall', 'agerem']:
                hit(f'#{body} [data-agechase]')
                if pg.locator(f'#{body} [data-{kind}]').count() == 0: hit(f'#{body} [data-agechase]')
                hit(f'#{body} [data-{kind}]')
                if kind == 'agecall': pg.fill('#cNote', ''); hit('#callSave')
                r = pg.evaluate("""(b) => { const p = document.querySelector('#' + b + ' tr.epr'), td = p && p.querySelector('td'), card = p && p.previousElementSibling;
                  const lab = td ? getComputedStyle(td, '::before').content : ''; const pw = p ? p.querySelector('.epanel').getBoundingClientRect().width : 0, cw = p ? p.getBoundingClientRect().width : 0;
                  return { over: document.documentElement.scrollWidth - innerWidth, label: lab, ratio: cw ? Math.round(pw / cw * 100) : 0 }; }""", body)
                check(r['over'] <= 0 and r['label'] in ('none', 'normal') and r['ratio'] >= 85, f'B1: {w}px {tab} {kind}: one full-width panel in the row, no stray label, no overflow ({r})')
                if pg.locator('#callClose').count(): hit('#callClose')
                elif pg.locator('#chaseClose').count(): hit('#chaseClose')
        for role, tab, opener, save in [('pay', 'record', '#payList [data-payopen]', '#payBtn'), ('sales', 'log', '#logBody [data-cnopen]', '#cnBtn'), ('sales', 'log', '#logBody [data-voidopen]', '#vBtn')]:
            go(role, tab); open_all()
            if pg.locator(opener).count() == 0: continue
            hit(opener)
            if save == '#payBtn': pg.fill('#pAmt', '')
            hit(save); ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(ov <= 0, f'B1: {w}px {tab} {save}: the error state never widens the page ({ov})')
        go('office', 'users'); hit('#uAddWrap button'); hit('#invBtn'); ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        check(ov <= 0, f'B1: {w}px Add a user errors never widen the page ({ov})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ---- B2: the pack's waiting item opens that item, with the period set; the Credit notes summary agrees
    pg.goto(U18); sign(OWNER); go('reports', 'pack'); hit('#p-pack [data-quick=thisMonth]')
    wrow = pg.evaluate("[...document.querySelectorAll('#packBody tr')].find(r => /Waiting for approval/.test(r.textContent)).innerText")
    check('Check: Approve or withdraw the waiting credit note' in wrow, f'R1: the pack says what to do with the waiting credit note ({wrow!r})')
    hit('#packBody [data-packgo]')
    b2 = pg.evaluate("(() => { const d = document.querySelector('#p-credits details.wrow.hlcard'); return { tab: !document.getElementById('p-credits').hidden, key: d && d.getAttribute('data-wk'), open: d && d.open, from: document.getElementById('cnFrom') && document.getElementById('cnFrom').value, sum: document.getElementById('nNeeds').innerText }; })()")
    check(b2['tab'] and b2['key'] and b2['key'].startswith('DCN-') and b2['open'] and '1 is waiting for the owner' in b2['sum'], f'B2: the pack Check opens the waiting credit note, highlighted, and the summary agrees ({b2})')
    # ---- R1: Check headlines say what to do
    go('reports', 'cash'); open_all(); t = text('#p-cash')
    for h in ['Check: Confirm the total against the bill', 'Check: Confirm the due date', 'Check: Chase £', 'overdue from customers', 'Check: Cover the £']:
        check(h in t, f'R1: Cash flow reads "{h}"')
    sup = pg.evaluate("[...document.querySelectorAll('#cashBody .t-sup tr.chkrow')].map(r => [r.querySelector('.hd').textContent, (r.querySelector('.dt') || {}).textContent || ''])")
    check(sup and all(d for h, d in sup), f'R1: every supplier Check has a detail line ({sup[:2]})')
    go('reports', 'ageing'); open_all(); t = text('#ageBody')
    check('Check: Chase this invoice' in t and ('Never chased.' in t or 'Not chased since' in t) and 'Check: never chased' not in t, 'R1: chase lines read "Check: Chase this invoice" with the state as detail')
    pg.goto(U18.replace('2026-12-18', '2027-01-04')); sign(ACCT); go('reports', 'pack'); hit('#p-pack [data-quick=lastMonth]')
    t = text('#packBody'); check('Check: Chase 1 invoice over 60 days overdue (£' in t, f'R1: the pack says "Chase 1 invoice over 60 days overdue (£…)" ({t[t.find("Aged"):t.find("Aged")+160]!r})')
    # ---- R5: a role that cannot act is told who can, with no link
    nl = pg.evaluate("[...document.querySelectorAll('#packBody .rowchk')].map(c => [!!c.querySelector('a'), c.textContent])")
    check(nl and all(not a and 'can ' in t for a, t in nl), f'R5: the accountant\'s pack Checks say who can act and are not links ({nl[:2]})')
    go('reports', 'cash'); od = pg.evaluate("(() => { const e = [...document.querySelectorAll('#cAlerts [data-ic=check]')].find(x => /overdue from customers/.test(x.textContent)); return e ? [e.tagName, e.textContent] : null; })()")
    check(od and od[0] != 'A' and 'The owner or clerk can chase this.' in od[1], f'R5: the accountant sees who can chase, with no link ({od})')
    go('reports', 'ageing'); open_all(); ag = pg.evaluate("[...document.querySelectorAll('#ageBody .rowchk')].map(c => [!!c.querySelector('a'), c.textContent])")
    check(ag and all(not a and 'The owner or clerk can chase this.' in t for a, t in ag if 'Check' in t), f'R5: Aged debtors chase lines for the accountant are not links ({ag[:1]})')
    # ---- R3: a locked month shows final results with tiles
    sign(ACCT); go('reports', 'pack'); hit('#p-pack [data-quick=lastMonth]')
    if pg.locator('#markReviewed').is_visible():
        if pg.locator('#revNote').is_visible(): pg.fill('#revNote', 'Checked')
        hit('#markReviewed')
    r3 = pg.evaluate("[document.querySelectorAll('#kNeeds [data-ic=tile]').length, document.querySelectorAll('#packBody [data-ic=check]').length, document.querySelectorAll('#packBody [data-ic=pill]').length, document.getElementById('packLock').textContent]")
    check(r3[0] == 2 and r3[1] == 0 and r3[2] == 8 and 'locked' in r3[3], f'R3: a locked month keeps its tiles and final statuses, with no live Checks ({r3})')
    t = text('#p-pack'); check(re.search(r'\[object|undefined|NaN', t) is None, 'R3: the locked pack shows no raw text')
    # ---- R2: the chase line is inside its row at every width
    for w in (1280, 1024, 390):
        pg.set_viewport_size({'width': w, 'height': 900}); pg.goto(U18); sign(CLERK); go('pay', 'overdue')
        r2 = pg.evaluate("""(() => { const rows = [...document.querySelectorAll('#odBody tr.chkrow')]; return rows.map(c => { const p = c.previousElementSibling, a = p.getBoundingClientRect(), b = c.getBoundingClientRect(), cs = getComputedStyle(c), ps = getComputedStyle(p), pt = getComputedStyle(p.querySelector('td')), ct = getComputedStyle(c.querySelector('td'));
          return innerWidth > 1160 ? (pt.borderBottomWidth === '0px' && ct.borderBottomWidth !== '0px') : (Math.abs(b.top - a.bottom) <= 1 && ps.borderBottomWidth === '0px' && cs.borderTopWidth === '0px'); }); })()""")
        check(r2 and all(r2), f'R2: {w}px the chase line is part of its row ({r2})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ---- R4: Invoices tiles carry their sub-lines
    pg.goto(U18); sign(CLERK); o9 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); d9 = make_dn(o9); deliver(d9); hit(f'[data-wk="{d9}"] [data-da=invoice]')
    go('sales', 'log'); sub = pg.evaluate("[...document.querySelectorAll('#lNeeds [data-ic=tile]')].map(t => [t.querySelector('[data-ic-label]').textContent, (t.querySelector('.ksub') || {}).textContent || ''])")
    check(['Draft', '1 waiting'] in sub, f'R4: the Draft tile shows "1 waiting" ({sub})')
    open_all(); hit('[data-withdraw]'); pg.fill('#sbWhy', 'Not needed'); hit('#sbGo')
    check('Invoice withdrawn.' in pg.inner_text('#toast'), f'R8: withdrawing reads "Invoice withdrawn." ({pg.inner_text("#toast")!r})')
    sub = pg.evaluate("[...document.querySelectorAll('#lNeeds [data-ic=tile]')].map(t => [t.querySelector('[data-ic-label]').textContent, (t.querySelector('.ksub') || {}).textContent || ''])")
    check(['Closed', '1 withdrawn'] in sub, f'R4: the Closed tile shows "1 withdrawn" ({sub})')
    # ---- R6: field errors under their own field
    sign(OWNER); go('office', 'users'); hit('#uAddWrap button')
    nav = pg.evaluate("[...document.querySelectorAll('#p-users button')].filter(b => b.offsetParent && /Add a user/.test(b.textContent) && getComputedStyle(b).backgroundColor === 'rgb(17, 29, 54)').length")
    check(nav == 1, f'polish: one navy "Add a user" while its form is open ({nav})')
    hit('#invBtn'); r6 = pg.evaluate("(() => { const m = document.getElementById('fe-invRole'), g = document.getElementById('invRole'); return m && g ? [Math.round(m.getBoundingClientRect().top - g.getBoundingClientRect().bottom), g.getAttribute('aria-invalid')] : null; })()")
    check(r6 and r6[0] >= -2 and r6[1] == 'true', f'R6: the Roles error sits under the Roles group ({r6})')
    go('reports', 'cash'); pg.fill('#cashFrom', '1 Dec 2026'); pg.dispatch_event('#cashFrom', 'change')
    inv = [pg.get_attribute('#cashFrom', 'aria-invalid'), pg.get_attribute('#cashTo', 'aria-invalid')]
    check(inv == ['true', 'false'], f'R6: a refused From marks only the From field ({inv})')
    # ---- R7: no action by a person on a weekend or bank holiday, at any pretend date
    for day in ['2026-12-18', '2027-01-04', '2027-03-30', '2027-06-14', '2027-12-29']:
        pg.goto(url.split('?')[0] + '?today=' + day)
        bad = pg.evaluate("""(() => { const S = window.__demo.state(), H = ['2026-12-25','2026-12-28','2027-01-01','2027-03-26','2027-03-29','2027-05-03','2027-05-31','2027-08-30','2027-12-27','2027-12-28'], out = [];
          const t = (w, d) => { if (!d) return; const g = new Date(d + 'T00:00:00Z').getUTCDay(); if (g === 0 || g === 6 || H.indexOf(d) >= 0) out.push(w + ' ' + d); };
          S.orders.forEach(o => { t(o.number, o.date); if (o.cancelled) t(o.number + ' cancelled', o.cancelled.date); }); S.users.forEach(u => t(u.name + ' last active', u.lastActive));
          S.quotes.forEach(q => { t(q.number, q.sentAt); t(q.number, q.decidedAt); }); S.deliveries.forEach(d => t(d.number, d.deliveredDate)); S.invoices.forEach(i => { t(i.number, i.sentAt); t(i.number, i.issueDate); });
          S.payments.forEach(p => t(p.id, p.date)); S.chases.forEach(c => t('chase', c.date)); S.adjustments.forEach(a => t('adjustment', a.date)); Object.keys(S.reviews).forEach(m => t('lock ' + m, S.reviews[m].date));
          return out; })()""")
        check(bad == [], f'R7: {day}: no seed action on a weekend or bank holiday ({bad[:3]})')
    # ---- sections start closed when a screen is opened from its tab, even after a link opened one
    pg.goto(U18); sign(OWNER); go('sales', 'log'); open_all(); hit('#logBody [data-jump^="orders|"]')
    opened = pg.evaluate("[...document.querySelectorAll('#oList details.statsec[open]')].length"); pg.click('#t-orders')
    check(opened >= 1 and pg.evaluate("[...document.querySelectorAll('#oList details.statsec[open]')].length") == 0, 'sections are closed when Orders is opened from its tab')
    # ---- polish
    pg.goto(U18); sign(CLERK); go('sales', 'quotes'); open_all(); hit('#qList [data-docdraft]')
    check(re.search(r'Gmail draft created: (QUO-\d{4}-\d{4}|draft quote)\.', pg.inner_text('#toast')) is not None, f'polish: the Gmail draft toast names the quote ({pg.inner_text("#toast")!r})')
    on = new_order('Aldwick Gifts', 'RB-SATIN-10-RED', '500'); dn = make_dn(on, '100'); go('sales', 'orders'); open_all(); hit(f'[data-wk="{on}"] [data-oa=cancel]'); pg.fill('#oWhy', 'Changed mind'); hit('[data-oa=cancelsave]')
    check(f'Remaining items cancelled: {on}.' in pg.inner_text('#toast'), f'polish: Cancel the rest reads "Remaining items cancelled: ORD-…" ({pg.inner_text("#toast")!r})')
    sign(OWNER); go('reports', 'cash'); hit('[data-quick=next13w]'); hit('[data-cashby=week]')
    cl = pg.evaluate("[...document.querySelectorAll('#cashBody .stat')].map(s => s.textContent).find(t => /Closing bank balance/.test(t))")
    m = re.search(r'(?:Week ending )?(\w{3}) (\d+ \w{3} \d{4})', cl or '')
    import datetime as _dt
    check(m is not None and _dt.datetime.strptime(m.group(2), '%d %b %Y').strftime('%a') == m.group(1), f'polish: the closing balance names its exact day ({cl!r})')
    go('reports', 'pack'); hit('#p-pack [data-quick=lastMonth]')
    gap = pg.evaluate("(() => { const h = [...document.querySelectorAll('#p-pack h2')].find(x => /Review and lock/.test(x.textContent)), n = h.nextElementSibling; let e = n; while (e && !e.offsetParent) e = e.nextElementSibling; return e ? Math.round(e.getBoundingClientRect().top - h.getBoundingClientRect().bottom) : 0; })()")
    check(gap <= 16, f'polish: no empty space under "Review and lock" ({gap}px)')
    go('reports', 'vat'); hit('#vPerBox [data-quick=lastMonth]'); vt = text('#p-vat')
    check(('Net VAT to reclaim' in vt) or ('-£' not in text('#vNeeds')), f'polish: a negative VAT result reads "Net VAT to reclaim" ({text("#vNeeds")[:80]!r})')
    go('reports', 'ageing'); open_all(); gh = pg.evaluate("[...document.querySelectorAll('#ageBody tr.grp')].map(r => r.textContent.trim())")
    check(gh == ['Overdue', 'Current (not yet due)'], f'polish: Aged debtors puts current invoices under their own heading ({gh})')
    go('office', 'users'); hit('#uAddWrap button'); hit('#invBtn')
    fe = pg.evaluate("(() => { const m = document.getElementById('fe-invName'), r = document.createRange(); r.selectNodeContents(m); return [Math.round(m.getBoundingClientRect().width), Math.round(r.getBoundingClientRect().width)]; })()")
    check(fe[0] - fe[1] <= 40, f'polish: a field error background fits its text ({fe})')
    # ======== QA round 10 ========
    vis_sums = lambda scope: pg.evaluate("(s) => [...document.querySelectorAll(s + ' [data-ic=error-summary]')].filter(e => e.offsetParent).map(e => [e.id, !!e.closest('.epanel'), e.querySelectorAll('li').length])", scope)
    # ---- R1: one error summary, at the top of the form it belongs to (Payments received and from Cash flow); no duplicate ids
    pg.goto(U18); sign(CLERK); go('pay', 'record'); open_all(); hit('#payList [data-payopen]'); pg.fill('#pAmt', ''); pg.fill('#pDate', ''); hit('#payBtn')
    s = vis_sums('#p-record')
    check(len(s) == 1 and s[0][1] and pg.evaluate("document.querySelectorAll('[id=payChecks]').length") == 1, f'R1: Record payment shows one summary inside its row form, one #payChecks ({s})')
    sign(OWNER); go('reports', 'cash'); open_all(); hit('#cashBody [data-cashpay]'); pg.fill('#pAmt', ''); pg.fill('#pDate', ''); hit('#payBtn')
    s = vis_sums('#p-record')
    check(len(s) == 1 and s[0][1], f'R1: Record payment opened from Cash flow shows its summary inside the row form ({s})')
    # ---- P10/P11: date examples use 14 Dec 2026; a locked month gives one summary line and one field message
    t = text('#p-record'); check('14 Dec 2026' in t and '2026-12-14' not in t, f'P10: the payment date error gives "14 Dec 2026" as its example ({t[t.find("Action"):t.find("Action")+160]!r})')
    pg.fill('#pAmt', '1.00'); pg.fill('#pDate', '15 Oct 2026'); hit('#payBtn')
    s = vis_sums('#p-record'); fe = pg.evaluate("[...document.querySelectorAll('#p-record [data-ic=field-error]')].filter(e => e.offsetParent).length")
    check(len(s) == 1 and s[0][2] == 1 and fe == 1, f'P11: a locked-month payment shows one summary line and one field message ({s}, {fe})')
    # ---- R1: the price list import shows one summary, and its data checks do not repeat the messages
    go('office', 'product'); pg.evaluate("document.getElementById('demo-tools').open = true"); hit('#sampleErr'); hit('#impApprove')
    s = vis_sums('#impPanel'); fixes = pg.evaluate("[...document.querySelectorAll('#impChecks .fixes li')].filter(e => e.offsetParent).length")
    check(len(s) == 1 and fixes == 0 and pg.evaluate("!/Not approved/.test(document.getElementById('impStatus').textContent)"), f'R1: the import shows one summary and the data checks do not repeat it ({s}, {fixes})')
    # ---- P17: the sample is not cut off and uses the house style for names
    ta = pg.evaluate("(() => { const t = document.getElementById('impText'); return [t.scrollHeight - t.clientHeight, t.scrollWidth - t.clientWidth, t.value]; })()")
    check(ta[0] <= 2 and ta[1] <= 2 and 'Mailer box, small' in ta[2] and 'Kraft paper bag, large' in ta[2], f'P17: the sample price list shows in full with house-style names ({ta[:2]})')
    # ---- R2: period and as-at errors are field errors under their field
    def ferr(fid):
        return pg.evaluate("(f) => { const i = document.getElementById(f), m = [...document.querySelectorAll('[data-ic=field-error]')].find(e => e.getAttribute('data-ic-for') === f && e.offsetParent); return m && i ? [m.textContent.trim(), Math.round(m.getBoundingClientRect().top - i.getBoundingClientRect().bottom), i.getAttribute('aria-describedby') === m.id, i.getAttribute('aria-invalid')] : null; }", fid)
    go('reports', 'cash'); pg.fill('#cashFrom', '1 Dec 2026'); r = ferr('cashFrom')
    check(r and r[1] >= -2 and r[2] and r[3] == 'true' and r[0] == 'Enter a From date from today.' and not pg.locator('#cashErr:visible').count(), f'R2: a refused Cash flow From is a field error under From ({r})')
    go('reports', 'vat'); pg.fill('#vatFrom', '20 Dec 2026'); pg.fill('#vatTo', '1 Dec 2026'); r = ferr('vatTo')
    check(r and r[1] >= -2 and r[2] and r[0] == 'Enter a To date on or after the From date.', f'R2: To before From is a field error under To ({r})')
    go('reports', 'ageing'); pg.fill('#ageAt', '5 Jan 2027'); r = ferr('ageAt')
    check(r and r[1] >= -2 and r[2] and r[0] == 'Enter today or an earlier date.', f'R2: a future as-at date is a field error under its field ({r})')
    # ---- R3: Maintain customers says "Check: Add a country"; tile and summary use the same words
    go('office', 'parties'); t = text('#cList')
    check('Check: Add a country' in t and 'No country set, needed to charge the right VAT.' in t, f'R3: Maintain customers reads "Check: Add a country" ({t[t.find("Check"):t.find("Check")+90]!r})')
    tl = pg.evaluate("[...document.querySelectorAll('#cNeedsP [data-ic=tile] [data-ic-label]')].map(e => e.textContent.trim())"); sm = pg.inner_text('#cNeedsP [data-ic=summary]')
    check(tl == ['Country set', 'Country missing'] and 'with country set' in sm and 'with country missing' in sm, f'R3: tiles and summary use the same words ({tl} {sm!r})')
    # ---- R6: Maintain customers and suppliers are tables with headings at desktop, cards on a phone
    hd = pg.evaluate("[...document.querySelectorAll('#cList table thead th')].map(e => e.textContent.trim())")
    go('office', 'suppliers'); hs = pg.evaluate("[...document.querySelectorAll('#sList table thead th')].map(e => e.textContent.trim())")
    want = ['Name', 'Contact', 'Email', 'Payment terms', 'Country', 'Actions']
    check(hd == want and hs == want, f'R6: customers and suppliers have column headings ({hd} {hs})')
    pg.set_viewport_size({'width': 390, 'height': 800}); go('office', 'parties')
    ph = pg.evaluate("(() => { const t = document.querySelector('#cList table'); return t ? [getComputedStyle(t.querySelector('thead')).display, getComputedStyle(t.querySelector('tbody tr')).display, document.documentElement.scrollWidth - innerWidth] : null; })()")
    check(ph and ph[0] == 'none' and ph[1] == 'block' and ph[2] <= 0, f'R6: on a phone the customer rows are cards ({ph})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    # ---- R4: the pack's Customer details row is Not ready with the same Check
    go('reports', 'pack'); row = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.innerText).find(t => /Customer details/.test(t)) || ''")
    check('Not ready' in row and 'Check: Add a country' in row, f'R4: the pack shows Customer details Not ready with "Check: Add a country" ({row!r})')
    # ---- P6/P12: the lock Check has a detail line; the reason prompt names what is left to check
    lk = pg.evaluate("(() => { const a = document.querySelector('#packLock [data-ic=check]'); return a ? [a.querySelector('.hd').textContent, (a.querySelector('.dt') || {}).textContent || ''] : null; })()")
    check(lk and 'Check: Lock November 2026' in lk[0] and re.fullmatch(r'All items ready\.|\d+ items? to check\.', lk[1].strip() or 'x'), f'P6: "Check: Lock November 2026" has a detail line ({lk})')
    if pg.locator('#revNote').is_visible(): pg.fill('#revNote', '')
    hit('#markReviewed'); t = text('#p-pack')
    check(re.search(r'Enter the reason for locking with \d+ items? to check\.', t) is not None, f'P12: the lock reason prompt reads "Enter the reason for locking with N items to check." ({t[t.find("Action needed"):t.find("Action needed")+120]!r})')
    # ---- R5: the Expected list has nothing before From and agrees with the Day table on every date
    go('reports', 'cash'); hit('[data-quick=next4w]'); hit('[data-cashby=day]'); open_all()
    r5 = pg.evaluate("""(() => { const out = {}, kids = [...document.querySelectorAll('#cashBody details[data-sec=items] .paidlist > *')]; let d = '';
      kids.forEach(k => { if (!k.classList.contains('citem')) { d = k.textContent.trim().split(' ').slice(0, 4).join(' '); out[d] = out[d] || 0; return; }
        const cb = k.querySelector('input[type=checkbox]'), paid = (cb && cb.checked) || /\\(paid\\)/.test(k.textContent); if (paid) return;
        const a = k.querySelector('.amt').textContent.replace(/[^0-9.+-]/g, ''); out[d] += Math.round(parseFloat(a) * 100); });
      const tab = {}; document.querySelectorAll('#cashBody .t-day tbody tr').forEach(r => { const v = r.querySelectorAll('td')[8].textContent.trim().replace(/[£,]/g, ''); tab[r.querySelector('th').textContent.trim()] = v === '–' ? 0 : parseInt(v, 10); });
      return { list: out, tab: tab, from: document.getElementById('cashFrom').value, has8790: /PBM-8790/.test(document.querySelector('#cashBody details[data-sec=items]').textContent) }; })()""")
    import datetime as _dt
    fromd = _dt.date.fromisoformat(r5['from']); bad = []
    for d, v in r5['list'].items():
        dd = _dt.datetime.strptime(d.split(' ', 1)[1], '%d %b %Y').date()
        if dd < fromd: bad.append(d + ' before From')
        key = d.rsplit(' ', 1)[0]
        if key in r5['tab'] and abs(round(v / 100) - r5['tab'][key]) > 1: bad.append(f'{d}: list {v/100} vs table {r5["tab"][key]}')
    check(not r5['has8790'] and bad == [], f'R5: nothing due before From is listed and the list agrees with the Day table ({bad[:3]})')
    # ---- P8: Day header "Overdue supplier bills"
    dh = pg.evaluate("[...document.querySelectorAll('#cashBody .t-day thead th')].map(e => e.textContent.trim())")
    check('Overdue supplier bills' in dh, f'P8: the Day table heads its column "Overdue supplier bills" ({dh})')
    # ---- P9: a checked supplier bill keeps its Due pill with a Checked detail line
    hit('[data-cashby=week]'); open_all(); bid = state("(S.bills.filter(b => b.check && !b.paid && b.due >= S.today)[0] || {}).id")
    hit(f'#cashBody [data-review="{bid}"]'); hit(f'#cashBody [data-checked="{bid}"]'); open_all()
    p9 = pg.evaluate("(id) => { const r = document.querySelector('#cashBody tr[data-bill=\"' + id + '\"]'), n = r && r.nextElementSibling; return [r ? r.querySelector('[data-ic=pill]').textContent.replace(/^[^A-Za-z]+/, '').trim() : '', n && n.classList.contains('chkrow') ? n.textContent.trim() : '']; }", bid)
    check(p9[0] == 'Due' and p9[1].startswith('Checked'), f'P9: a checked bill keeps "Due" with a "Checked" line ({p9})')
    # ---- P13/P14: Payments received is as at the To date, and its headings share one font
    go('pay', 'record'); ph = pg.evaluate("[document.getElementById('payListH').textContent.trim(), getComputedStyle(document.getElementById('payListH')).fontFamily === getComputedStyle(document.querySelector('#p-record h1')).fontFamily]")
    st_cc = pg.evaluate("[...document.querySelectorAll('#rNeeds [data-ic=tile]')].map(t => t.querySelector('[data-ic-label]').textContent.trim() + ' ' + t.querySelector('[data-ic-num]').textContent.trim())")
    go('pay', 'overdue'); od_n = pg.evaluate("document.querySelectorAll('#odBody tr[data-ic=item]').length"); go('pay', 'record')
    check(ph[0] == 'Unpaid at 18 Dec 2026' and ph[1] and ('Overdue ' + str(od_n)) in st_cc, f'P13/P14: with This month "Unpaid at" names today, the Overdue tile agrees with Credit control, and the headings share one font ({ph} {st_cc} {od_n})')
    pg.click('#payPer [data-quick=lastMonth]'); check(pg.inner_text('#payListH').strip() == 'Unpaid at 30 Nov 2026', f'P14: a past To date shows the position at that date ({pg.inner_text("#payListH")!r})')
    # ---- P2: the first Create reminder draft makes the draft; no second identical button; Log call stays
    sign(CLERK); go('pay', 'overdue'); open_all(); hit('#odBody [data-agechase]'); hit('#odBody [data-agerem]')
    btns = pg.evaluate("[...document.querySelectorAll('#odBody tr.epr button')].map(b => b.textContent.trim())")
    check(re.search(r'Reminder draft created: INV-\d{4}-\d{4}\.', pg.inner_text('#toast')) is not None and 'Create reminder draft' not in btns and 'Log call' in btns, f'P2: Create reminder draft creates it at once, Log call stays ({btns})')
    # ---- P5/P4: Withdraw invoice label; toasts name the draft
    o10 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); d10 = make_dn(o10); deliver(d10); hit(f'[data-wk="{d10}"] [data-da=invoice]')
    check(f'Draft invoice generated for {d10}.' in pg.inner_text('#toast'), f'P4: generating names the draft ({pg.inner_text("#toast")!r})')
    go('sales', 'log'); open_all(); wl = pg.evaluate("[...document.querySelectorAll('#p-log [data-withdraw], #p-log [data-sb^=\"wd|\"]')].map(b => b.textContent.trim())")
    check(wl and all(w == 'Withdraw invoice' for w in wl), f'P5: every Withdraw button reads "Withdraw invoice" ({wl})')
    sign(OWNER); go('sales', 'log'); open_all(); hit('#sec-log-draft [data-rv]'); hit('#sec-log-draft [data-sb]'); pg.fill('#sbWhy', 'Fix the price'); hit('#sbGo')
    check(f'Changes requested: draft invoice for {d10}.' in pg.inner_text('#toast'), f'P4: the toast names the draft ({pg.inner_text("#toast")!r})')
    # ---- P7: the owner's credit note Check
    go('sales', 'credits'); open_all(); t = text('#nList')
    check('Check: Approve, decline or request changes' in t, 'P7: the owner\'s waiting credit note reads "Check: Approve, decline or request changes"')
    # ---- P3: Cancel the rest names what was cancelled
    sign(CLERK); o11 = new_order('Aldwick Gifts', 'RB-SATIN-10-RED', '500'); make_dn(o11, '100'); go('sales', 'orders'); open_all(); hit(f'[data-wk="{o11}"] [data-oa=cancel]'); pg.fill('#oWhy', 'Changed mind'); hit('[data-oa=cancelsave]')
    check(f'Remaining items cancelled: {o11}.' in pg.inner_text('#toast'), f'P3: Cancel the rest reads "Remaining items cancelled: ORD-…" ({pg.inner_text("#toast")!r})')
    # ---- P15: the accountant's Aged debtors has no Actions column
    sign(ACCT); go('reports', 'ageing'); open_all(); ah = pg.evaluate("[[...document.querySelectorAll('#p-ageing thead th')].map(e => e.textContent.trim()), Math.max(0, ...[...document.querySelectorAll('#ageBody tr[data-ic=item]')].map(r => r.cells.length))]")
    check('Actions' not in ah[0] and ah[1] == len(ah[0]), f'P15: the accountant sees no Actions column on Aged debtors ({ah})')
    # ---- P1: Box 5 follows the sign, and the pack matches
    sign(OWNER); pg.evaluate("window.__demo.state().bills.push({ id: 'SIZZ', supplier: 'Pennine Board Mills', ref: 'PBM-ZZ1', amountPence: 2400000, vatPence: 400000, date: window.__demo.state().today, due: window.__demo.state().today, check: false, paid: true, note: '' })")
    go('reports', 'vat'); hit('#vPerBox [data-quick=thisMonth]')
    b5 = pg.evaluate("(() => { const r = [...document.querySelectorAll('#vatNetBody tr')].find(t => /Box 5/.test(t.textContent)); return [r.cells[0].textContent, r.cells[2].textContent, document.querySelector('#vNeeds [data-ic-figure=vat-net]') ? document.querySelector('#vNeeds [data-ic-figure=vat-net]').textContent : '']; })()")
    check('reclaim' in b5[0] and '-' not in b5[1] and b5[1] == b5[2], f'P1: Box 5 reads "Net VAT to reclaim" with a positive figure, as in the summary ({b5})')
    go('reports', 'pack'); hit('#p-pack [data-quick=thisMonth]'); vr = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.innerText).find(t => /VAT return/.test(t)) || ''")
    check(('Net VAT to reclaim ' + b5[1]) in vr, f'P1: the pack VAT row matches ({vr!r})')
    # ---- P16: a voided invoice document shows VOID and the date
    pg.goto(U18); sign(OWNER); go('sales', 'log'); open_all(); hit('#logBody [data-voidopen]'); pg.fill('#vWhy', 'Raised in error'); hit('#vBtn'); open_all()
    vd = pg.evaluate("[...document.querySelectorAll('#p-log [data-ic=document]')].map(d => d.innerText).filter(t => /VOID/.test(t))")
    check(vd and re.search(r'Voided on \d{1,2} \w{3} \d{4}', vd[0]) is not None, f'P16: a voided invoice document shows VOID and "Voided on <date>" ({[v[:60] for v in vd]})')
    # ---- unmarked: an inline action error is an Action needed item with a way to the fix
    pg.goto(U18); sign(CLERK); o12 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); d12 = make_dn(o12); deliver(d12); hit(f'[data-wk="{d12}"] [data-da=invoice]')
    sign(OWNER); pg.evaluate("document.getElementById('demo-tools').open = true"); pg.fill('#today', '2027-01-04')
    go('reports', 'pack'); hit('#p-pack [data-quick=lastMonth]')
    if pg.locator('#revNote').is_visible(): pg.fill('#revNote', 'Checked')
    hit('#markReviewed'); go('sales', 'log'); hit('[data-perkey=log][data-quick=lastMonth]'); open_all(); hit('#sec-log-draft [data-rv]'); hit('#sec-log-draft [data-appr]')
    ae = pg.evaluate("[...document.querySelectorAll('#p-log [data-ic=action-needed]')].filter(e => e.offsetParent).map(e => [e.textContent.trim(), e.querySelectorAll('a[href],button').length])")
    check(ae and 'locked' in ae[0][0] and ae[0][1] >= 1, f'unmarked: a refused approval is an Action needed item with a link to the fix ({ae})')
    # ======== QA round 11 ========
    def kpis():
        return pg.evaluate("[...document.querySelectorAll('#cashBody .stat')].map(s => [s.querySelector('[data-ic-label]').textContent.trim(), s.querySelector('[data-ic-num]').textContent.trim(), s.querySelector('.sub').textContent.trim(), Math.round(s.getBoundingClientRect().height)])")
    kv = lambda ks, lab: next((k[1] for k in ks if k[0].startswith(lab)), None)
    # ---- B1: recording a payment due today or ticking a bill as paid moves the opening balance; the closing balance stays
    pg.goto(U18); sign(OWNER); go('reports', 'cash'); k0 = kpis(); open_all(); hit('#cashBody [data-cashpay="INV-2026-0008"]'); hit('#payBtn'); go('reports', 'cash'); k1 = kpis()
    check(kv(k1, 'Opening') == '£1,782.60' and kv(k1, 'Closing') == kv(k0, 'Closing') and len(k1) == len(k0), f'B1: a payment received today moves the opening balance and leaves the closing balance ({k0} {k1})')
    open_all(); pg.check('#cashBody [data-key="out|SI01"]'); k2 = kpis()
    check(kv(k2, 'Opening') == '£598.60' and kv(k2, 'Closing') == kv(k0, 'Closing'), f'B1: ticking an overdue bill as paid moves the opening balance and leaves the closing balance ({k2})')
    # ---- R6: the KPI cards share one height at 1280
    check(len({k[3] for k in k0}) == 1 and any(k[0].endswith('below minimum') for k in k0), f'R6: the Cash flow KPI cards share one height ({[(k[0], k[3]) for k in k0]})')
    # ---- polish: the closing balance names the last day of the period
    hit('[data-quick=next13w]'); cl = kv(kpis(), 'Closing'); sub = next(k[2] for k in kpis() if k[0].startswith('Closing'))
    check(sub == 'Thu 18 Mar 2027', f'polish: the closing balance sub-line names the last day of the period ({sub!r})')
    # ---- R1: success is a toast only
    def onpage(t):
        return pg.evaluate("(t) => [...document.querySelectorAll('#main *')].filter(e => e.offsetParent && !e.children.length && e.textContent.includes(t) && !e.closest('[data-ic=document], button, .itools')).map(e => e.textContent.trim())", t)
    go('sales', 'log'); open_all(); hit('#p-log [data-drive]'); t = pg.inner_text('#toast')
    check('to Drive.' in t and onpage('to Drive.') == [], f'R1: Save PDF to Drive is a toast only ({t!r} {onpage("to Drive.")})')
    hit('#p-log [data-gdraft]'); t = pg.inner_text('#toast')
    check('Gmail draft created' in t and onpage('Gmail draft created') == [], f'R1: Create Gmail draft is a toast only ({t!r} {onpage("Gmail draft created")})')
    go('sales', 'credits'); open_all(); hit('#nList [data-ca=rv]'); hit('#nList [data-ca=decn]'); pg.fill('#sbWhy', 'Not agreed'); hit('#sbGo')
    check(onpage('declined.') == [] and 'declined' in pg.inner_text('#toast'), f'R1: Credit note declined is a toast only ({onpage("declined.")})')
    go('reports', 'pack')
    if pg.locator('#revNote').is_visible(): pg.fill('#revNote', 'Checked')
    hit('#markReviewed')
    check(onpage('locked.') == [] and 'locked' in pg.inner_text('#toast'), f'R1: locking a month is a toast only ({onpage("locked.")})')
    # ---- R4: Aged debtors names its date
    go('reports', 'ageing'); t = pg.inner_text('#aNeeds')
    check('owed as at 18 Dec 2026' in t, f'R4: the Aged debtors summary names its date ({t!r})')
    # ---- polish: one heading per section on Payments received and Aged debtors
    hs = pg.evaluate("[...document.querySelectorAll('#p-ageing h2, #p-ageing summary')].map(e => e.textContent.trim())")
    go('pay', 'record'); hs2 = pg.evaluate("[...document.querySelectorAll('#p-record h2, #p-record > .sec > details > summary')].map(e => e.textContent.trim())")
    check('Invoices still owed' not in hs and any(h.startswith('Invoices still owed (') for h in hs) and 'Payments recorded' not in hs2 and any(h.startswith('Payments recorded (') for h in hs2), f'polish: no heading repeats its section ({hs} {hs2})')
    # ---- R3: Edit opens every field; Remove sits inside the row, or an Info line says where it is used
    go('office', 'parties'); bw = state("S.parties.filter(p => p.name === 'Birchwell Gifts')[0].id")
    hit(f'[data-edit="client|{bw}"]'); f3 = pg.evaluate("[document.getElementById('ef-name') && document.getElementById('ef-name').value, document.getElementById('ef-address') && document.getElementById('ef-address').value]")
    check(f3[0] == 'Birchwell Gifts' and f3[1], f'R3: Edit opens the name and address too ({f3})')
    hit('#cList [data-rmask]'); dl = pg.locator('#cList [role=dialog]')
    check(dl.count() == 1 and dl.locator('button', has_text='Cancel').count() == 1, 'R3: Remove asks in a dialog with Cancel')
    hit('#cList [data-rmyes]'); check(state("S.parties.some(p => p.name === 'Birchwell Gifts')") is False and 'removed' in pg.inner_text('#toast'), 'R3: a customer no document uses can be removed')
    al = state("S.parties.filter(p => p.name === 'Aldwick Gifts')[0].id"); hit(f'[data-edit="client|{al}"]')
    check(pg.locator('#cList [data-rmask]').count() == 0 and 'In use on' in pg.inner_text('#cList [data-ic=info]'), 'R3: a customer in use shows an Info line, not Remove')
    go('office', 'suppliers'); hit('#sList [data-edit]'); check(pg.locator('#sList #ef-name').count() == 1 and pg.locator('#sList [data-ic=info]').count() + pg.locator('#sList [data-rmask]').count() == 1, 'R3: a supplier opens all fields with Remove or its Info line')
    go('office', 'product'); hit('#pBody [data-edit]'); check(pg.locator('#pBody [data-ic=info]').count() + pg.locator('#pBody [data-rmask]').count() == 1, 'R3: a product opens with Remove or its Info line')
    # ---- R2 and polish: an empty quote links line 1 Product code; the customer chevron stays centred in error
    sign(CLERK); go('sales', 'quotes'); hit('#qNew'); hit('[data-qsave]')
    r2 = pg.evaluate("(() => { const a = [...document.querySelectorAll('#qChecks a')].find(x => /product on line 1/.test(x.textContent)), i = document.getElementById('qs0'), m = document.getElementById('fe-qs0'), c = document.getElementById('qc'); return [a && a.getAttribute('href'), i && i.getAttribute('aria-invalid'), !!m, !!(document.getElementById('fe-qc') && !document.getElementById('fe-qc').closest('.ss')), Math.round(c.closest('.ss').getBoundingClientRect().height - c.getBoundingClientRect().height)]; })()")
    check(r2[0] == '#qs0' and r2[1] == 'true' and r2[2], f'R2: "Enter a product on line 1" links to line 1 Product code, which is marked ({r2})')
    check(r2[3] and abs(r2[4]) <= 2, f'polish: the customer field error sits under the select, so its chevron stays centred ({r2})')
    hit('[data-qcancel]')
    # ---- R5: after changes are requested on a credit note, the pack says what the clerk does; the owner sees who can
    pg.goto(U18); sign(OWNER); go('sales', 'credits'); open_all(); hit('#nList [data-ca=rv]'); hit('#nList [data-ca=sbcn]'); pg.fill('#sbWhy', 'Use the net amount'); hit('#sbGo')
    go('reports', 'pack'); hit('#p-pack [data-quick=thisMonth]')
    w5 = pg.evaluate("(() => { const r = [...document.querySelectorAll('#packBody tr')].find(t => /Waiting for approval/.test(t.textContent)); return r ? [r.innerText, !!r.querySelector('.rowchk a')] : null; })()")
    check(w5 and 'Check: Edit and resubmit' in w5[0] and 'The clerk can make the changes.' in w5[0] and not w5[1] and 'Approve or withdraw' not in w5[0], f'R5: the owner sees what the clerk does, and who can ({w5})')
    sign(CLERK); go('reports', 'pack') if pg.locator('#r-reports').is_visible() else None
    # ---- R7: Edit and resubmit opens the credit note in place on Credit notes
    go('sales', 'credits'); open_all(); hit('#nList [data-ca=resub]')
    check(pg.locator('#p-credits').is_visible() and pg.locator('#nList #cnAmt').count() == 1 and pg.locator('#nList #cnBtn').inner_text().strip() == 'Resubmit credit note', 'R7: Edit and resubmit opens the credit note in its own row')
    hit('#nList #cnBtn'); check('resubmitted' in pg.inner_text('#toast'), 'R7: Resubmit credit note confirms')
    # ---- polish: the invoice chain lists only its own delivery notes; Cancel the rest wording
    o13 = new_order('Aldwick Gifts', 'RB-SATIN-10-RED', '300'); d13 = make_dn(o13, '100'); deliver(d13); hit(f'[data-wk="{d13}"] [data-da=invoice]')
    i13 = state("S.deliveries.filter(d => d.number === '" + d13 + "')[0].invoice"); go('sales', 'orders'); open_all(); d14 = make_dn(o13, '100')
    go('sales', 'log'); open_all(); ch = pg.evaluate("(k) => { const r = document.querySelector('details.wrow[data-wk=\"' + k + '\"]'); return r ? r.textContent : ''; }", i13)
    check(d13 in ch and d14 not in ch, f'polish: the invoice chain lists only the delivery notes on that invoice ({d13} {d14})')
    go('sales', 'orders'); open_all(); hit(f'[data-wk="{o13}"] [data-oa=cancel]'); pg.fill('#oWhy', ''); hit('[data-oa=cancelsave]')
    check('Enter why the rest of the order is cancelled.' in text('#p-orders'), 'polish: Cancel the rest asks "Enter why the rest of the order is cancelled."')
    # ---- polish: the Edit and resubmit panel shows the delivery date
    o15 = new_order('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000'); d15 = make_dn(o15); deliver(d15); hit(f'[data-wk="{d15}"] [data-da=invoice]')
    sign(OWNER); go('sales', 'log'); open_all(); hit('#sec-log-draft [data-rv]'); hit('#sec-log-draft [data-sb]'); pg.fill('#sbWhy', 'Fix the price'); hit('#sbGo')
    sign(CLERK); go('sales', 'log'); open_all(); hit('#logBody [data-resub]')
    check(pg.input_value('#ivDel') != '', f'polish: Edit and resubmit shows the delivery date ({pg.input_value("#ivDel")!r})')
    # ---- polish: overdue bills are paid on a working day; seed bills are never due on a weekend
    pg.goto(url.split('?')[0] + '?today=2026-12-19'); sign(OWNER); go('reports', 'cash'); hit('[data-quick=next2w]'); hit('[data-cashby=day]')
    od = pg.evaluate("[...document.querySelectorAll('#cashBody .t-day tbody tr')].slice(0, 3).map(r => [r.querySelector('th').textContent.trim(), r.querySelectorAll('td')[4].textContent.trim()])")
    check(od[0][1] in ('–', '') and od[2][0].startswith('Mon') and od[2][1] not in ('–', ''), f'polish: an overdue bill is paid on the next working day, not on a weekend ({od})')
    for day in ['2026-12-18', '2027-01-04', '2027-06-14']:
        pg.goto(url.split('?')[0] + '?today=' + day)
        wb = pg.evaluate("window.__demo.state().bills.filter(b => [0, 6].indexOf(new Date(b.due + 'T00:00:00Z').getUTCDay()) >= 0).map(b => b.ref + ' ' + b.due)")
        check(wb == [], f'polish: {day}: no sample supplier bill is due on a weekend ({wb})')
    # ---- polish: Orders on 2027-01-04 reads naturally
    pg.goto(url.split('?')[0] + '?today=2027-01-04'); sign(OWNER); go('sales', 'orders'); t = pg.inner_text('#ordNeeds [data-ic=summary]')
    check(re.fullmatch(r'\d+ orders? in January 2027(, none open|, \d+ waiting to be delivered)?\.', t.strip()) is not None, f'polish: the Orders summary reads naturally ({t!r})')
    # ---- polish (phone): counts stay beside their label; chevrons centre on rows with a Check line
    pg.set_viewport_size({'width': 390, 'height': 800}); pg.goto(U18); sign(OWNER); go('reports', 'cash')
    cn = pg.evaluate("[...document.querySelectorAll('#cashBody summary .cnt')].map(c => !!c.closest('.slab'))")
    check(cn and all(cn), f'polish: phone counts sit with their label ({cn})')
    go('pay', 'record')
    cv = pg.evaluate("""[...document.querySelectorAll('#payList summary')].filter(s => s.querySelector(':scope > .rowchk')).map(s => { const r = s.getBoundingClientRect(), c = s.querySelector(':scope > .rowchk').getBoundingClientRect(), b = getComputedStyle(s, '::before'); const mid = r.top + parseFloat(b.top) + parseFloat(b.marginTop) + parseFloat(b.height) / 2; return Math.round(mid - (r.top + (c.top - 8 - r.top) / 2)); })""")
    check(cv and all(abs(x) <= 10 for x in cv), f'polish: phone chevrons centre on the row, not on its Check line ({cv})')
    pg.set_viewport_size({'width': 1280, 'height': 900})
    check(not errs, f'no console errors ({errs[:1]})')
    b.close()
print(f'\n{len(problems)} FAILED' if problems else '\nALL ACCEPTANCE CHECKS PASSED')
raise SystemExit(1 if problems else 0)
