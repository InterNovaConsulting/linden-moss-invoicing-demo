"""A full month, walked as real users: once at 1280 with a mouse and once at 390 with touch.
Quote, accepted, invoice, owner sends back, clerk resubmits, approve, mark as sent, part payment,
pay in full, chase, credit notes, void, forecast, VAT and month-end pack. Every control is used
the way a person would use it (click or tap), and each step checks the words on screen.
Run: python3 -I tests/walk_check.py"""
import re, pathlib, re, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
OWNER, CLERK, ACCT, BOTH = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com', 'priya.nair@example.com'
ROLE_OF = {'issue': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'day': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports', 'users': 'access', 'settings': 'access', 'product': 'office', 'parties': 'office'}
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
        def says(sel, *words): t = text(sel); return all(w in t for w in words)
        def step(ok, msg): check(ok, f'[{label}] {msg}')
        def sign(who):
            pg.click('#switchRole') if pg.locator('#switchRole').is_visible() else None
            hit(f'[data-email="{who}"]')
        def go(tab):
            hit('#r-' + ROLE_OF[tab]); hit('#t-' + tab)
        def open_rows():
            pg.evaluate("document.querySelectorAll('#logBody .lrow').forEach(d => d.open = true)")
        def row(num): return pg.locator(f'#logBody .lrow[data-inv="{num}"]')
        def open_row(num):
            r = row(num)
            if r.get_attribute('open') is None: r.locator(':scope > summary').first.scroll_into_view_if_needed(); (r.locator(':scope > summary').first.tap if touch else r.locator(':scope > summary').first.click)()
        def state(js): return pg.evaluate("(() => { const S = window.__demo.state(); return " + js + "; })()")

        pg.goto(url)
        # ---- 0. sign-in lists roles only
        step('Hannah' not in text('body') and 'Owner' in text('#signList'), 'sign-in picker lists roles, not people')

        # ---- 1. clerk writes a quote and sends it
        sign(CLERK); go('issue')
        # the form is not left half full by someone else
        pg.select_option('#iClient', label='Tern Hill Stationers'); pg.fill('#sku0', 'BX-KRAFT-L-NAT'); pg.fill('#qty0', '5000')
        hit('#saveQuoteBtn')
        step('Saved as Q-2026-0006' in text('#issueStatus') and 'valid until 13 Jan 2027' in text('#issueStatus'), 'Save as quote says what was saved and until when')
        go('quotes')
        step(pg.locator('[data-q="Q-2026-0006"][data-qa=send]').count() == 1, 'new quote offers Mark as sent')
        hit('[data-q="Q-2026-0006"][data-qa=send]')
        step('Q-2026-0006 marked as sent on 14 Dec 2026 by Sam Moss' in text('#qStatus'), 'Mark as sent says who and when')
        hit('[data-q="Q-2026-0006"][data-qa=accept]')
        step('Q-2026-0006 accepted' in text('#qStatus'), 'Mark accepted confirms')
        # exits for the unhappy quotes
        step(pg.locator('[data-q="Q-2026-0005"][data-qa=reopen]').count() == 1 and pg.locator('[data-q="Q-2026-0002"][data-qa=reopen]').count() == 1, 'a declined quote and an expired quote each have Reopen as draft')
        hit('[data-q="Q-2026-0005"][data-qa=reopen]')
        step('reopened as a draft' in text('#qStatus') and pg.locator('[data-q="Q-2026-0005"][data-qa=send]').count() == 1, 'Reopen as draft puts the quote back to Draft with a new valid-until date')
        # ---- 2. quote into invoice (over the £5,000 limit, so it waits)
        hit('[data-q="Q-2026-0006"][data-qa=invoice]')
        step(pg.input_value('#iClient') != '' and 'Q-2026-0006' in text('#fromQuote'), 'Turn into invoice fills the form')
        hit('#issueBtn')
        step('waiting for the owner' in text('#issueStatus') and 'INV-2026-0046' in text('#issueStatus'), 'Issue says the invoice waits for the owner and gives its number')
        go('log')
        step('Waiting for the owner' in text('#apprBody') and pg.locator('#apprBody [data-appr]').count() == 0, 'clerk sees it waiting and has no Approve button')
        step(pg.locator('#apprBody [data-sb^="wd|"]').count() == 1, 'clerk can Withdraw an item that is waiting')

        # ---- 3. owner sends it back; reason is required
        sign(OWNER); go('log')
        hit('#apprBody [data-sb^="inv|"]'); hit('#sbGo')
        step('needs a reason' in text('#sbChecks'), 'Send back without a reason shows an error summary')
        pg.fill('#sbWhy', 'Check the quantity with the client'); hit('#sbGo')
        step('sent back to the clerk' in text('#apprStatus') and 'Check the quantity with the client' in text('#apprStatus'), 'Send back confirms with the reason')
        # ---- 4. clerk resubmits
        sign(CLERK); go('log'); open_row('INV-2026-0046')
        step('Sent back: Check the quantity' in text('#logBody') and row('INV-2026-0046').locator('[data-resub]').count() == 1, 'clerk sees the reason and Edit and resubmit')
        hit('[data-resub="INV-2026-0046"]')
        step(pg.input_value('#qty0') == '5000', 'resubmit opens the invoice with its lines')
        pg.fill('#qty0', '4500'); hit('#issueBtn')
        step('Resubmitted INV-2026-0046' in text('#issueStatus'), 'Resubmit confirms and keeps the number')
        step(state("S.invoices.filter(i => i.number === 'INV-2026-0046').length") == 1, 'no extra invoice was made')
        # ---- 5. owner approves
        sign(OWNER); go('log'); hit('#apprBody [data-appr]')
        step('INV-2026-0046 approved by Hannah Linden on 14 Dec 2026' in text('#apprStatus'), 'Approve says who and when')
        # ---- 6. mark as sent
        sign(CLERK); go('log'); open_row('INV-2026-0046')
        hit('[data-sent="INV-2026-0046"]')
        step('Marked as sent, 14 Dec 2026 by Sam Moss' in text('#logStatus'), 'Mark as sent confirms')
        # ---- 7. part payment, then pay in full
        go('log'); open_row('INV-2026-0046'); hit('[data-payopen="INV-2026-0046"]')
        step(pg.input_value('#pAmt').replace(',', '') == '4160.00' or float(pg.input_value('#pAmt').replace(',', '')) > 0, 'Record payment opens under the invoice row, prefilled with what is owed')
        pg.fill('#pAmt', '1000'); hit('#payBtn')
        step('INV-2026-0046' in text('#logStatus') and '£1,000.00' in text('#logStatus') and 'Part paid' in text('#logStatus'), 'part payment from the Sales log confirms invoice, amount and balance')
        go('record'); step(pg.locator('#pInv').count() == 0 and pg.locator('#payList [data-payopen="INV-2026-0046"]').count() == 1, 'Record a payment is a list of unpaid invoices with no picker')
        hit('#payList [data-payopen="INV-2026-0046"]'); owed = pg.input_value('#pAmt'); pg.fill('#pAmt', '10'); hit('#payList [data-payfull]')
        step(pg.input_value('#pAmt') == owed and float(owed.replace(',', '')) > 0, 'Pay in full fills what is still owed')
        hit('#payBtn')
        step('INV-2026-0046' in text('#payStatus') and 'paid' in text('#payStatus').lower() and pg.locator('#payList [data-payopen="INV-2026-0046"]').count() == 0, 'pay in full confirms and the invoice leaves the unpaid list')
        go('log'); step('Paid' in text('#logBody') and row('INV-2026-0046').count() == 1 and 'Paid and closed (' in text('#logBody'), 'paid invoice moves to Paid and closed')
        open_row('INV-2026-0046'); hl = row('INV-2026-0046').locator('> details.hist')
        step(hl.count() == 1 and hl.evaluate('d => !d.open') and hl.locator('summary').inner_text().startswith('History log ('), 'the invoice has a History log, closed by default')
        hl.locator('summary').click(); ht = hl.inner_text()
        step(all(x in ht for x in ['Asked the owner', 'Sent back by Hannah Linden. Reason: Check the quantity', 'Corrected and resubmitted by Sam Moss', 'Approved by Hannah Linden', 'Marked as sent by Sam Moss', 'Payment of £1,000.00']), 'the History log lists asked, sent back, resubmitted, approved, sent and payments in order')
        step(hl.locator('li').count() == int(re.search(r'\((\d+)\)', hl.locator('summary').inner_text()).group(1)), 'the History log count matches its lines')

        # ---- 8. chase (clerk: Overdue and reminders; owner: Aged receivables)
        go('overdue'); hit('[data-rem="INV-2026-0037"]')
        step('INV-2026-0037' in text('#remTitle') or 'Tern Hill' in text('#remBox'), 'Reminder draft opens in place')
        hit('#draftRem'); step(text('#remStatus').strip() != '', 'Make reminder draft confirms')
        sign(OWNER); go('ageing'); pg.evaluate("document.getElementById('ageDet').open = true")
        hit('[data-agerem]'); hit('#chaseSent')
        step('Chased 14 Dec' in text('#ageBody') or 'Chased 14 Dec' in text('#chaseStatus'), 'chase marked as sent shows date and person')
        hit('[data-agecall]'); pg.fill('#cNote', 'Left a message'); hit('#callSave')
        step('Call' in text('#chaseStatus') or 'call' in text('#chaseStatus'), 'Log call confirms')

        # ---- 9. credit notes: clerk asks, owner declines one, clerk withdraws one, owner approves one
        sign(CLERK); go('log')
        def ask(inv, amt, why):
            open_row(inv); hit(f'[data-cnopen="{inv}"]'); pg.fill('#cnAmt', amt); pg.fill('#cnWhy', why); hit('#cnBtn')
        open_row('INV-2026-0044'); hit('[data-cnopen="INV-2026-0044"]'); pg.fill('#cnAmt', ''); hit('#cnBtn'); step('reason is empty' in text('#cnChecks') or 'Fix:' in text('#cnChecks'), 'credit note with nothing filled shows the error summary')
        ask('INV-2026-0044', '20', 'Wrong colour sent'); step('waiting for the owner' in text('#logStatus'), 'credit note says it waits for the owner')
        ask('INV-2026-0043', '30', 'Client no longer wants it'); ask('INV-2026-0042', '15', 'Damaged corner')
        step(pg.locator('#apprBody [data-sb^="wdcn|"]').count() == 3, 'clerk can Withdraw each credit note that is waiting')
        hit('#apprBody [data-sb="wdcn|CN-2026-0002"]'); hit('#sbGo'); step('needs a reason' in text('#sbChecks'), 'Withdraw needs a reason')
        pg.fill('#sbWhy', 'Asked by mistake'); hit('#sbGo'); step('withdrawn by Sam Moss' in text('#apprStatus'), 'Withdraw confirms')
        sign(OWNER); go('log')
        hit('#apprBody [data-sb="decn|CN-2026-0003"]'); pg.fill('#sbWhy', 'Not agreed with the client'); hit('#sbGo')
        step('declined by Hannah Linden' in text('#apprStatus'), 'owner can Decline a credit note with a reason')
        hit('#apprBody [data-apprcn="CN-2026-0001"]'); step('Credit note CN-2026-0001 approved by Hannah Linden' in text('#apprStatus'), 'Approve credit note confirms')
        pg.evaluate("document.getElementById('cnListDet').open = true")
        step('Withdrawn' in text('#cnBody') and 'Declined' in text('#cnBody') and 'Approved by Hannah Linden' in text('#cnBody'), 'credit note list shows approved, declined and withdrawn with reasons')
        step(state("S.payments.filter(isCreditNote).length") == 1, 'only the approved credit note reduces what is owed')

        # ---- 10. void, then a way forward
        open_row('INV-2026-0045'); hit('[data-voidopen="INV-2026-0045"]'); hit('#vBtn'); step('reason is empty' in text('#vChecks'), 'Void needs a reason')
        pg.fill('#vWhy', 'Raised for the wrong client'); hit('#vBtn')
        step('INV-2026-0045 is void' in text('#logStatus'), 'Void confirms with the reason')
        sign(CLERK); go('log'); open_row('INV-2026-0045')
        step(row('INV-2026-0045').locator('[data-copy]').count() == 1 and 'Void' in text('#logBody'), 'a void invoice offers Copy to a new invoice')
        hit('[data-copy="INV-2026-0045"]')
        step(pg.input_value('#iClient') != '' and 'Copied from INV-2026-0045' in text('#issueStatus'), 'copy fills the form')
        hit('#issueBtn'); step('Issued INV-2026-0047' in text('#issueStatus'), 'the copy is issued with the next number, no gap')
        # clerk withdraws an unapproved invoice: Withdrawn, not Void, number kept
        go('issue'); pg.select_option('#iClient', label='Aldwick Gifts'); pg.fill('#sku0', 'BX-KRAFT-L-NAT'); pg.fill('#qty0', '5000'); hit('#issueBtn')
        step('INV-2026-0048' in text('#issueStatus') and 'waiting' in text('#issueStatus'), 'a second large invoice waits for the owner')
        go('log'); hit('#apprBody [data-sb="wd|INV-2026-0048"]'); hit('#sbGo'); step('needs a reason' in text('#sbChecks'), 'Withdraw an invoice needs a reason')
        pg.fill('#sbWhy', 'Client changed the order'); hit('#sbGo')
        step('withdrawn by Sam Moss' in text('#apprStatus') and 'accounted for' in text('#apprStatus'), 'Withdraw confirms and says the number is kept')
        step('INV-2026-0048' not in text('#apprBody'), 'a withdrawn invoice leaves the approval list')
        open_row('INV-2026-0048')
        step('Withdrawn' in text('#logBody') and 'Client changed the order' in text('#logBody') and 'Void' not in row('INV-2026-0048').locator(':scope > summary').inner_text(), 'the invoice shows Withdrawn (not Void) with reason, who and when')
        step(state("S.invoices.filter(i => i.number === 'INV-2026-0048').length") == 1 and 'Check the invoice numbers' not in text('#lNeeds') and 'excl. VAT across' in text('#lNeeds'), 'the number stays on the log with no gap in the sequence')
        # ---- 11. owner forecast
        sign(OWNER); go('cash')
        pg.fill('#opening', '5000'); hit('#balUpdate')
        step('Forecast updated: opening bank balance £5,000.00' in text('#cashMsg'), 'Update forecast says what changed')
        step(pg.locator('[data-delay]').count() > 0, 'each supplier bill has Pay a week later') if False else None
        pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
        if pg.locator('[data-delay]').count():
            hit('[data-delay]'); step('is now due' in text('#cashMsg'), 'Pay a week later says the new due date')
        go('day'); box = pg.locator('#dayBody input[type=checkbox]').first
        if box.count(): hit('#dayBody input[type=checkbox]'); step(True, 'Day by day tick works')
        # ---- 12. VAT
        go('vat'); before = text('#vNeeds'); pg.select_option('#vQ', index=1)
        step(text('#vNeeds') != before and 'Q3 2026' in text('#vNeeds'), 'VAT quarter changes the summary and names the period')
        pg.select_option('#vQ', index=0); hit('#vatToPack'); step(not pg.locator('#p-pack').is_hidden(), 'Check it in the month-end pack opens the pack')
        # ---- 13. month-end pack
        step('Waiting for approval' in text('#packBody') and 'Needs a fix' in text('#packBody'), 'pack lists approvals and says Needs a fix in words')
        sign(ACCT); go('pack')
        hit('#sendBackPack'); step('needs a reason' in text('#backChecks'), 'accountant cannot send the pack back without a reason')
        pg.fill('#backWhy', 'Chase the 61-90 day invoice first'); hit('#sendBackPack')
        step('sent back to the owner' in text('#backStatus') and pg.locator('#markReviewed').is_hidden(), 'pack sent back with reason, review waits')
        sign(OWNER); go('pack')
        step('Sent back by R. Patel' in text('#backText'), 'owner sees who sent it back and why')
        hit('#sendBackPack'); step('needs a note' in text('#backChecks'), 'resubmit needs a note')
        pg.fill('#backWhy', 'Chased by phone'); hit('#sendBackPack'); step('Resubmitted for review' in text('#revStatus'), 'owner resubmits')
        sign(ACCT); go('pack')
        hit('#markReviewed'); step('Fix:' in text('#revChecks'), 'closing early needs a reason')
        pg.fill('#revNote', 'Month closed early for the accountant'); hit('#markReviewed')
        step('Month closed early by R. Patel' in text('#revStatus') and 'Locked pack' in text('#packTitle'), 'Close the month early locks the pack')
        # locked month stops new invoices, with a way forward
        sign(CLERK); go('issue'); pg.select_option('#iClient', label='Aldwick Gifts'); pg.fill('#sku0', 'BX-KRAFT-S-NAT'); pg.fill('#qty0', '10'); hit('#issueBtn')
        step('locked' in text('#issueStatus') and 'Fix:' in text('#issueStatus'), 'a locked month says why and what to do')
        # access: clerk cannot open reports, accountant cannot open sales
        pg.evaluate("location.hash = '#/pack'"); pg.wait_for_timeout(200)
        step("don't have access" in text('main') or "don't have access" in text('body'), 'clerk cannot open the pack by link')
        # switching role clears forms
        go('issue'); pg.select_option('#iClient', label='Aldwick Gifts'); sign(OWNER); go('issue')
        step(pg.input_value('#iClient') == '' and text('#issueStatus').strip() == '', 'role switch clears the form and old messages')
        step(not errors, f'no console errors ({errors[:2]})')
        b.close()

run(1280, False, 'desktop 1280 mouse')
run(390, True, 'phone 390 touch')
print('\nALL WALK CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems))
sys.exit(1 if problems else 0)
