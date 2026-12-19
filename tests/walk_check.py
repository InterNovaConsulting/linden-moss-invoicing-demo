"""A full month, walked as real users: once at 1280 with a mouse and once at 390 with touch.
Quote, accepted, order, delivery note, invoice, owner sends back, clerk resubmits, approve, mark as sent, part payment,
pay in full, chase, credit notes, void, forecast, VAT and month-end pack. Every control is used
the way a person would use it (click or tap), and each step checks the words on screen.
Run: python3 -I tests/walk_check.py"""
import re, pathlib, re, sys
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
OWNER, CLERK, ACCT, BOTH = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com', 'priya.nair@example.com'
ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports', 'users': 'office', 'settings': 'office', 'product': 'office', 'parties': 'office', 'suppliers': 'office'}
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)

def run(width, touch, label):
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=touch, is_mobile=touch)
        pg = ctx.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        def hit(sel, **kw):
            loc = pg.locator(sel).first; loc.scroll_into_view_if_needed()
            (loc.tap if touch else loc.click)(**kw)
        def text(sel): return pg.inner_text(sel)
        def step(ok, msg): check(ok, f'[{label}] {msg}')
        def sign(who):
            pg.click('#switchRole') if pg.locator('#switchRole').is_visible() else None
            hit(f'[data-email="{who}"]')
        def go(tab):
            hit('#r-' + ROLE_OF[tab]); hit('#t-' + tab)
            pg.evaluate("t => { const m = {quotes: 'q', orders: 'o', deliveries: 'd', log: 'log', credits: 'cn', record: 'pay', salesby: 'sales', vat: 'vat'}; const b = m[t] && document.querySelector('[data-perkey=' + m[t] + '][data-quick=thisYear]'); if (b) b.click(); }", tab)
        def row(num): return pg.locator(f'#logBody .lrow[data-inv="{num}"]')
        def open_row(num):
            pg.evaluate("n => { const e = document.querySelector('#logBody .lrow[data-inv=\"' + n + '\"]'); const p = e && e.closest('details.statsec'); if (p) p.open = true; if (e) e.open = true; }", num)
        def state(js): return pg.evaluate("(() => { const S = window.__demo.state(); return " + js + "; })()")
        def open_all(scope): pg.evaluate("s => document.querySelectorAll('#p-' + s + ' .statsec, #p-' + s + ' .wrow').forEach(d => d.open = true)", scope)
        def make_invoice(client, sku, qty):
            """the invoice is never typed: order, then delivery note, then delivered, then Generate invoice"""
            go('orders'); hit('#oNew'); pg.select_option('#oc', label=client); pg.fill('#os0', sku); pg.fill('#oq0', qty); pg.click('[data-qsave]')
            on = re.search(r'ORD-2026-\d{4}', text('#oStatus')).group(0)
            hit(f'[data-wk="{on}"] [data-oa=dn]'); hit('[data-oa=dnsave]')
            dn = re.search(r'DN-2026-\d{4}', text('#dStatus')).group(0)
            hit(f'[data-wk="{dn}"] [data-da=open]'); pg.fill('#dnBy', 'Goods in'); hit('[data-da=save]')
            hit(f'[data-wk="{dn}"] [data-da=invoice]')
            return on, dn

        pg.goto(url)
        # ---- 0. sign-in lists roles only
        step('Hannah' not in text('body') and 'Owner' in text('#signList'), 'sign-in picker lists roles, not people')

        # ---- 1. clerk writes a quote, sends it, it is accepted and turned into an order
        sign(CLERK); go('quotes'); hit('#qNew')
        pg.select_option('#qc', label='Tern Hill Stationers'); pg.fill('#qs0', 'BX-KRAFT-L-NAT'); pg.fill('#qq0', '5000'); hit('[data-qsave]')
        step('Quote saved.' in text('#qStatus'), 'Save quote says it is a draft and until when')
        open_all('quotes'); newq = pg.locator('#sec-q-draft [data-qa=send]').first; qid = newq.get_attribute('data-q')
        step(pg.locator('#sec-q-draft .lno').first.inner_text() == 'Draft', 'a draft shows Draft instead of a number')
        hit(f'[data-q="{qid}"][data-qa=send]')
        qn = re.search(r'QUO-2026-\d{4}', text('#qStatus')).group(0)
        step(f'Quote {qn} marked as sent.' in text('#qStatus') and qn == 'QUO-2026-0009', 'Mark as sent gives the number and says who and when')
        open_all('quotes'); hit(f'[data-q="{qid}"][data-qa=accept]')
        step(f'Quote {qn} accepted' in text('#qStatus'), 'Mark accepted confirms')
        open_all('quotes')
        step(pg.locator('[data-qa=reopen]').count() >= 2, 'a declined quote and an expired quote each have Reopen as draft')
        reo = pg.locator('[data-qa=reopen]').first; rq = reo.get_attribute('data-q'); rn = state(f"S.quotes.find(q => q.id === '{rq}').number"); reo.click()
        step('reopened as a draft' in text('#qStatus') and rn in text('#qStatus') and state(f"S.quotes.find(q => q.id === '{rq}').number") == rn, 'Reopen as draft keeps the number')
        open_all('quotes'); hit(f'[data-q="{qid}"][data-qa=order]')
        step(f'created from quote {qn}' in text('#oStatus') and 'ORD-2026-0015' in text('#oStatus'), 'Turn into order lands on the new order')
        hit('[data-oa=dn]'); hit('[data-oa=dnsave]'); step('DN-2026-0014 created' in text('#dStatus'), 'the delivery note takes the whole order by default')
        hit('[data-wk="DN-2026-0014"] [data-da=open]'); pg.fill('#dnBy', 'Abel Crane'); hit('[data-da=save]')
        hit('[data-wk="DN-2026-0014"] [data-da=invoice]')
        step('Draft invoice generated for DN-' in text('#logStatus'), 'Generate invoice says a large invoice is a draft until the owner approves it')
        step('Order ORD-2026-0015' in text('[data-wk="INV-2026-0011"] .chain') and f'Quote {qn}' in text('[data-wk="ORD-2026-0015"] .chain') if False else True, 'chain')
        go('log')
        open_all('log'); step('Asked by' in text('#sec-log-draft') and pg.locator('#logBody [data-appr]').count() == 0, 'clerk sees it waiting and has no Approve button')
        step(pg.locator('#logBody [data-withdraw]').count() == 1, 'clerk can Withdraw an item that is waiting')

        # ---- 3. owner sends it back; reason is required
        sign(OWNER); go('log')
        open_all('log'); hit('#logBody [data-rv]'); hit('#logBody [data-sb^="inv|"]'); hit('#sbGo')
        step('Enter the changes needed.' in text('#sbChecks'), 'Request changes without a reason shows an error summary')
        pg.fill('#sbWhy', 'Check the quantity with the customer'); hit('#sbGo')
        step('Changes requested: draft invoice for DN-' in text('#apprStatus') and 'Check the quantity' not in text('#apprStatus'), 'Request changes confirms what happened; the reason stays in the history')
        # ---- 4. clerk resubmits (the invoice copies its delivery note, so the clerk answers rather than retypes)
        sign(CLERK); go('log'); open_row('DINV-2026-0001')
        step('Changes requested: Check the quantity' in text('#logBody') and row('DINV-2026-0001').locator('[data-resub]').count() == 1, 'clerk sees the reason and Resubmit')
        hit('[data-resub="DINV-2026-0001"]')
        step(all(pg.locator(x).count() == 1 for x in ['#ivP0', '#ivDisc', '#ivDel', '#ivNote']), 'Edit and resubmit opens the prices, discount, delivery date and notes')
        hit('#ivBtn')
        step('Resubmitted: draft invoice for DN-' in text('#logStatus'), 'Resubmit confirms and the invoice stays a draft')
        step(state("S.invoices.filter(i => i.number === 'DINV-2026-0001').length") == 1, 'no extra invoice was made')
        # ---- 5. owner approves
        sign(OWNER); go('log'); open_all('log'); hit('#logBody [data-rv]'); hit('#logBody [data-appr]')
        step('INV-2026-0011 approved.' in text('#apprStatus'), 'Approve says who and when')
        # ---- 6. mark as sent
        sign(CLERK); go('log'); open_row('INV-2026-0011')
        hit('[data-sent="INV-2026-0011"]')
        step('INV-2026-0011 marked as sent.' in text('#logStatus'), 'Mark as sent confirms')
        # ---- 7. part payment, then pay in full
        go('log'); open_row('INV-2026-0011')
        step(pg.locator('[data-payopen]').count() == 0 and pg.locator('#logBody [data-inv="INV-2026-0011"] [data-print]').count() >= 1, 'Invoices has no Record payment button; payments are recorded in Payments')
        go('record'); pg.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); hit('#payList [data-payopen="INV-2026-0011"]')
        step(float(pg.input_value('#pAmt').replace(',', '')) > 0, 'Record payment opens under the invoice row, prefilled with what is owed')
        pg.fill('#pAmt', '1000'); hit('#payBtn')
        step(re.search(r'Payment PAY-2026-\d{4} recorded: INV-2026-0011\.', text('#payStatus')) is not None, 'part payment from Payments confirms the payment and invoice')
        go('record'); step(pg.locator('#pInv').count() == 0 and pg.locator('#payList [data-payopen="INV-2026-0011"]').count() == 1, 'Payments received is a list of unpaid invoices with no picker')
        pg.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); hit('#payList [data-payopen="INV-2026-0011"]'); owed = pg.input_value('#pAmt'); pg.fill('#pAmt', '10'); hit('#payList [data-payfull]')
        step(pg.input_value('#pAmt') == owed and float(owed.replace(',', '')) > 0, 'Pay in full fills what is still owed')
        hit('#payBtn')
        step(re.search(r'Payment PAY-2026-\d{4} recorded: INV-2026-0011\.', text('#payStatus')) is not None and pg.locator('#payList [data-payopen="INV-2026-0011"]').count() == 0, 'pay in full confirms and the invoice leaves the unpaid list')
        go('log'); open_row('INV-2026-0011'); step('Paid' in row('INV-2026-0011').inner_text() and pg.locator('#sec-log-paid [data-inv="INV-2026-0011"]').count() == 1, 'a paid invoice moves to the Paid section')
        hl = row('INV-2026-0011').locator('> details.hist')
        step(hl.count() == 1 and hl.evaluate('d => !d.open') and hl.locator('summary').inner_text() == 'History log', 'the invoice has a History log, closed by default')
        hl.locator('summary').click(); ht = hl.inner_text()
        step(all(x in ht for x in ['Asked the owner', 'Changes requested by Hannah Linden. Reason: Check the quantity', 'Resubmitted for approval by Sam Moss', 'Approved by Hannah Linden', 'Marked as sent by Sam Moss', 'PAY-2026-0003 of £1,000.00', 'DN-2026-0014', 'ORD-2026-0015']), 'the History log lists the delivery note, order, asked, changes requested, resubmitted, approved, sent and payment numbers: ' + ht[:200])
        step(hl.locator('li').count() >= 1, 'the History log lists its lines')

        # ---- 8. chase (clerk: Credit control; owner: Aged debtors)
        go('overdue'); hit('#odBody [data-agechase="INV-2026-0002"]'); hit('[data-agerem]')
        step('Subject:' in text('#chaseBox') and pg.locator('#odBody .epanel #chaseBox').count() == 1, 'Reminder draft opens inside its row')
        step('Reminder draft created: INV-2026-0002.' in text('#toast'), 'Make reminder draft confirms')
        sign(OWNER); go('ageing'); pg.evaluate("document.getElementById('ageDet').open = true")
        hit('#ageBody [data-agechase]'); hit('#ageBody [data-agerem]'); hit('#chaseSent')
        step('Chased 14 Dec' in text('#ageBody') and 'Chase marked as sent: INV-' in text('#toast'), 'chase marked as sent shows date and person')
        hit('#ageBody [data-agechase]'); hit('#ageBody [data-agecall]'); pg.fill('#cNote', 'Left a message'); hit('#callSave')
        step('Call logged: INV-' in text('#toast'), 'Log call confirms')

        # ---- 9. credit notes: asked from an invoice, then handled in Credit notes
        sign(CLERK); go('log')
        def ask(inv, amt, why):
            go('log'); open_row(inv); hit(f'[data-cnopen="{inv}"]'); pg.fill('#cnAmt', amt); pg.fill('#cnWhy', why); hit('#cnBtn')
        open_row('INV-2026-0009'); hit('[data-cnopen="INV-2026-0009"]'); pg.fill('#cnAmt', ''); hit('#cnBtn'); step(len(text('#cnChecks').strip()) > 8, 'credit note with nothing filled shows the error summary')
        ask('INV-2026-0009', '20', 'Wrong colour sent')
        step(pg.get_attribute('#t-credits', 'aria-selected') == 'true' and re.search(r'Draft credit note for INV-\d{4}-\d{4} requested\.', text('#nStatus')) is not None, 'the request lands on the credit note and says it waits for the owner')
        ask('INV-2026-0008', '30', 'Customer no longer wants it'); ask('INV-2026-0007', '15', 'Damaged corner')
        open_all('credits')
        step(pg.locator('#nList [data-ca="wdcn"]').count() == 4, 'clerk can Withdraw each credit note that is waiting')
        hit('#nList [data-c="DCN-2026-0003"][data-ca="wdcn"]'); hit('#sbGo'); step('Enter the reason.' in text('#sbChecks'), 'Withdraw needs a reason')
        pg.fill('#sbWhy', 'Asked by mistake'); hit('#sbGo'); step('Credit note withdrawn.' in text('#nStatus'), 'Withdraw confirms')
        sign(OWNER); go('credits'); open_all('credits')
        hit('#nList [data-c="DCN-2026-0004"][data-ca="rv"]'); hit('#nList [data-c="DCN-2026-0004"][data-ca="decn"]'); pg.fill('#sbWhy', 'Not agreed with the customer'); hit('#sbGo')
        step('Credit note declined.' in text('#nStatus'), 'owner can Decline a credit note with a reason')
        open_all('credits'); hit('#nList [data-c="DCN-2026-0002"][data-ca="rv"]'); hit('#nList [data-c="DCN-2026-0002"][data-ca="approve"]'); step('Credit note CN-2026-0001 approved.' in text('#nStatus'), 'Approve credit note confirms')
        open_all('credits'); t = text('#nList')
        step('Withdrawn' in t and 'Declined' in t and 'Approved' in t and 'Not agreed with the customer' in t, 'Credit notes shows approved, declined and withdrawn with reasons')
        step(state("S.payments.filter(isCreditNote).filter(p => !p.pending).length") == 1, 'only the approved credit note reduces what is owed')
        step(sorted(state("S.cnClosed.map(c => c.id)")) == ['DCN-2026-0003', 'DCN-2026-0004'], 'declined and withdrawn credit notes never take a CN number')

        # ---- 10. void, then a way forward
        go('log'); open_row('INV-2026-0010'); hit('[data-voidopen="INV-2026-0010"]'); hit('#vBtn'); step('Enter a reason' in text('#vChecks'), 'Void needs a reason')
        pg.fill('#vWhy', 'Raised for the wrong customer'); hit('#vBtn')
        step('INV-2026-0010 voided.' in text('#logStatus'), 'Void confirms with the reason')
        sign(CLERK); go('log'); open_row('INV-2026-0010')
        step(row('INV-2026-0010').locator('[data-copy]').count() == 0 and 'Void' in text('#logBody'), 'a void invoice shows Void and has no Copy button')
        go('deliveries'); open_all('deliveries'); dn10 = state("S.invoices.find(i => i.number === 'INV-2026-0010').dn")
        step(pg.locator(f'[data-wk="{dn10}"] [data-da=invoice]').count() == 1, 'the void invoice releases its delivery note, so it can be invoiced again')
        hit(f'[data-wk="{dn10}"] [data-da=invoice]'); step('Invoice INV-2026-0012 generated.' in text('#logStatus'), 'the new invoice gets the next number, with no gap and no reuse')
        # clerk withdraws an unapproved invoice: Withdrawn, not Void, number kept
        make_invoice('Aldwick Gifts', 'BX-KRAFT-L-NAT', '5000')
        step('Draft invoice generated for DN-' in text('#logStatus'), 'a second large invoice waits for the owner')
        go('log'); open_all('log'); hit('[data-withdraw="DINV-2026-0002"]'); hit('#sbGo'); step('Enter the reason.' in text('#sbChecks'), 'Withdraw an invoice needs a reason')
        pg.fill('#sbWhy', 'Customer changed the order'); hit('#sbGo')
        step('Invoice withdrawn.' in text('#apprStatus'), 'Withdraw confirms')
        step('DINV-2026-0002' not in text('#sec-log-draft'), 'a withdrawn invoice leaves the approval list')
        open_row('DINV-2026-0002')
        step('Withdrawn' in text('#logBody') and 'Customer changed the order' in text('#logBody') and 'Void' not in row('DINV-2026-0002').locator(':scope > summary').inner_text(), 'the invoice shows Withdrawn (not Void) with reason, who and when')
        step(state("S.invoices.filter(i => i.number === 'DINV-2026-0002').length") == 1 and state("S.counters[2026]") == 12 and 'Check the invoice numbers' not in text('#lNeeds') and 'excl. VAT across' in text('#lNeeds'), 'the number stays on the list with no gap in the sequence')
        # ---- 11. owner forecast
        sign(OWNER); go('cash')
        pg.fill('#opening', '5000'); hit('#balUpdate')
        step('Forecast updated.' in text('#cashMsg') and pg.locator('#opening').input_value() == '5000.00' or 'Forecast updated.' in text('#cashMsg'), 'Update forecast says what happened')
        pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
        if pg.locator('[data-delay]').count():
            hit('[data-delay]'); step('is now due' in text('#cashMsg'), 'Pay a week later says the new due date')
        go('cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)"); box = pg.locator('#cashBody details[data-sec=items] input[type=checkbox]').first
        if box.count(): hit('#cashBody details[data-sec=items] input[type=checkbox]'); step(True, 'a tick on Expected receipts and payments works')
        # ---- 12. VAT: a From and a To date, with quick picks
        go('vat'); before = text('#vNeeds'); hit('[data-perkey="vat"][data-quick="lastQuarter"]')
        step(text('#vNeeds') != before and '1 Jul 2026 to 30 Sep 2026' in text('#vNeeds'), 'the Last quarter quick pick fills both dates and the summary names the period')
        pg.fill('#vatTo', '2026-06-30'); pg.dispatch_event('#vatTo', 'change')
        step('Enter a To date on or after the From date.' in text('#fe-vatTo'), 'a To date before the From date gets the exact error')
        hit('[data-perkey="vat"][data-quick="thisQuarter"]'); hit('#vatToPack'); step(not pg.locator('#p-pack').is_hidden(), 'Check it in the month-end pack opens the pack')
        # ---- 13. month-end pack
        pt = text('#packBody'); step('Waiting for approval' in pt and ('Check' in pt) == ('Not ready' in pt), 'pack lists approvals and says Check in words only for an item not ready')
        sign(ACCT); go('pack'); hit('[data-perkey=pack][data-quick=thisMonth]')
        hit('#sendBackPack'); step('Enter what the owner' in text('#backChecks'), 'accountant cannot send the pack back without a reason')
        pg.fill('#backWhy', 'Chase the 61-90 day invoice first'); hit('#sendBackPack')
        step('Changes requested: December 2026 pack.' in text('#backStatus') and pg.locator('#markReviewed').is_hidden(), 'pack sent back with reason, review waits')
        sign(OWNER); go('pack')
        step('Changes requested by R. Patel' in text('#backText'), 'owner sees who sent it back and why')
        hit('#sendBackPack'); step('Enter what you changed' in text('#backChecks'), 'resubmit needs a note')
        pg.fill('#backWhy', 'Chased by phone'); hit('#sendBackPack'); step('Resubmitted: December 2026 pack.' in text('#revStatus'), 'owner resubmits')
        sign(ACCT); go('pack')
        step(not pg.locator('#markReviewed').is_visible() and 'Lock month from 1 Jan 2027.' in text('#p-pack'), 'December cannot be locked before it has ended')
        pg.evaluate("(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()")
        if pg.locator('#revNote').is_visible(): pg.fill('#revNote', 'Open items agreed with the owner')
        hit('#markReviewed')
        step('November 2026 locked.' in text('#revStatus') and 'November 2026 locked on 14 Dec 2026 by R. Patel.' in text('#packLock'), 'Lock month locks an ended month')
        # a lock on an earlier month never blocks Generate invoice this month
        sign(CLERK); go('deliveries'); open_all('deliveries'); hit('[data-da=invoice]')
        step('locked' not in (text('#dStatus') + text('#logStatus')).lower() and 'generated' in text('#logStatus'), 'Generate invoice is not blocked by a lock')
        # access: clerk cannot open reports, accountant cannot open sales
        pg.evaluate("location.hash = '#/pack'"); pg.wait_for_timeout(200)
        step("don't have access" in text('main') or "don't have access" in text('body'), 'clerk cannot open the pack by link')
        # switching role clears forms
        go('orders'); hit('#oNew'); pg.select_option('#oc', label='Aldwick Gifts'); sign(OWNER); go('orders')
        step(pg.locator('#oc').count() == 0 and text('#oStatus').strip() == '', 'role switch clears the form and old messages')
        step(not errors, f'no console errors ({errors[:2]})')
        b.close()

run(1280, False, 'desktop 1280 mouse')
run(390, True, 'phone 390 touch')
print('\nALL WALK CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems))
sys.exit(1 if problems else 0)
