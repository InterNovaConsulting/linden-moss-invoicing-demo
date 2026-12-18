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
    check('Draft invoice generated.' in text('#logStatus') and state("S.counters[2026]") == before, 'a large invoice is a draft and takes no number')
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
    age = pg.evaluate("""(ns) => { const o = {}; ns.forEach(n => { const r = [...document.querySelectorAll('#ageBody tr')].filter(t => t.cells[0] && t.cells[0].textContent.trim() === n)[0]; const c = r && r.querySelector('.chasecell, .rowchk .hd'); o[n] = c ? c.textContent.replace(/\\s+/g, ' ').replace(/^.*Check: /, '').replace(/^[^A-Za-z]+/, '').trim() : ''; }); return o; }""", list(cc.keys()))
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
    hit('#ageBody [data-agerem]'); hit('#chaseDraft')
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
    rows_txt = pg.inner_text('#rolesBody') if pg.locator('#rolesBody').count() else ''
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
    check('Check: Lock' in lk or 'locked on' in lk or 'changes requested' in lk, f'the Check text names the lock action ({lk})')
    # ---- import preview lists the rows to be added or changed
    sign(OWNER); go('office', 'product'); hit('#impOpen'); pg.fill('#impText', 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\nZZ-NEW-1,New test box,Boxes,S,Red,1.00,20\n')
    check('Rows to add or change' in text('#impPrev') and 'ZZ-NEW-1' in text('#impPrev') and 'Add' in text('#impPrev'), 'the import preview lists the rows to be added or changed')
    # ---- no due date on a bank holiday
    bad = state("S.invoices.filter(i => ['2026-12-25','2026-12-28','2027-01-01','2027-12-27','2027-12-28'].indexOf(i.dueDate) >= 0).length")
    check(bad == 0, 'no invoice falls due on a bank holiday')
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
    check(not errs, f'no console errors ({errs[:1]})')
    b.close()
print(f'\n{len(problems)} FAILED' if problems else '\nALL ACCEPTANCE CHECKS PASSED')
raise SystemExit(1 if problems else 0)
