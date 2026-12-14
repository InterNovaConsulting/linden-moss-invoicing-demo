# Invoicing and cash flow in Google Sheets

**Demo build with made-up data.** Linden and Moss Supplies is invented. So are its clients, suppliers, products, prices, VAT rates and dates. VAT rules here are examples, not advice.

## Process map (one page)

The process comes first. On a real job I would agree this map with you in writing before building anything.

| Role | Data in | Work | Information out | Control |
|---|---|---|---|---|
| **Sales** | Client, invoice date, product lines | Write a quote and turn it into an invoice. Save an invoice as a draft. Issue an invoice (the number is given only on Issue). Mark it as sent. Lines go in the Sales log. A credit note changes an issued invoice. Void an invoice made by mistake. | VAT invoice or Export invoice, PDF in Drive, Gmail draft | Checks with a "Fix:" message before issue. Credit notes, invoices over the owner's limit (default £5,000) and any changed price wait for the owner. Discounts come only from the owner's rules. No gaps or repeats in invoice numbers. Locked while issuing. No invoice can be dated in a month that has been reviewed. |
| **Back office** | Supplier price list (CSV or paste), client details | Import a price list, then clear the Data checks. Keep Country, Payment terms and Invoice folder up to date. | Product list, client list | Approve import stays off until every check passes: repeated codes, missing VAT rate, price of zero or less, unknown category, unusual characters. |
| **Payments** | Bank statement lines: invoice, date, amount, method | Record each payment against an invoice. Part payments are fine. List what is overdue. | Amount still owed per invoice, reminder drafts | Payment checks: real invoice, real date, not in the future, not more than is owed, not in a reviewed month. Reminders are drafts only. Nothing is sent. |
| **Reports** (owner and accountant) | Sales log, payments, supplier invoices, opening balance | Cash flow forecast for 13 weeks, Day by day, Aged receivables, VAT summary, Sales by client, Month-end pack | One decision per page, and a pack for the accountant | The month-end pack marks each item Ready or Check, with the fix. Owner or accountant marks it as reviewed. That locks the month. |
| **Access** (owner only) | Names and Google account emails | Invite, change a role, remove | Who can see and do what | Removed people are locked out on their next click. The last Owner cannot be removed. |

The client sees only what Sales sends: the invoice and any reminder, after the owner has read it.

### Who can do what

| | Owner | Accounts clerk | Accountant | Clerk and Accountant (one person, both roles) |
|---|---|---|---|---|
| Sales, Back office, Payments | Yes | Yes | No | Yes |
| Quotes, saved drafts, Mark as sent | Yes | Yes | No | Yes |
| Ask for a credit note | Yes (approved at once, with the owner named) | Yes (waits for the owner) | No | Yes (waits for the owner) |
| Approve credit notes and large or changed-price invoices, Void an invoice | Yes | No (sees the status, no button) | No | No (cannot approve their own items) |
| Settings: approval limit, discount rules, cash discount, expected sales and regular costs | Yes | No | No | No |
| Reports and Month-end pack (view, download, email draft) | Yes | No | Yes, read only | Yes, read only |
| Mark the pack as reviewed | Yes | No | Yes | Yes |
| Add an adjustment to a locked month | Yes | No | No | No |
| Users and access | Yes | No | No | No |

A person can hold more than one role. They get the combined access of those roles, and nothing else. In the demo, Priya Nair is both Clerk and Accountant: she sees Sales, Back office, Payments and Reports, but not Access, and she cannot approve anything. On the Users page each role is a checkbox. In the Users sheet the roles sit in one cell, like `clerk, accountant`. The same rule is applied in `Code.gs`, so a changed page cannot get more.

The page is a demo, so its "Sign in as" screen has no password. The role names, the menus and the "You don't have access to this. Ask your admin." message are the real design.

### Invoice life cycle

Every invoice is in one of eleven states. The Sales log shows the state beside each invoice, with the date and person for Sent, Approved and Void. "What each status means" on the Sales log lists them all.

| Status | What it means | Who acts next | Buttons | Where it goes |
|---|---|---|---|---|
| **Draft** | Saved but not issued. No invoice number. Not in any report. | Sales (clerk or owner) | Issue invoice, Delete draft | Issued, or Waiting for approval, with the next number. |
| **Waiting for approval** | Made by the clerk, and over the owner's limit or with a changed price. Left out of the reports. | Owner | Approve, Send back, Void. The clerk can Withdraw it, with a reason. | Issued, once the owner approves. Who approved and when are kept. |
| **Sent back** | The owner pressed Send back and gave a reason. It shows "Sent back: [reason]", keeps its number and stays out of the reports. | Sales (clerk) | Edit and resubmit, or Withdraw (clerk, with a reason). The owner can also Void it. | Waiting for approval again, once the clerk resubmits it, or Void if it is not needed. |
| **Issued** | Numbered and ready to send. Not sent yet. | Sales (clerk or owner) | Print or save as PDF, Make Gmail draft, Mark as sent, Void | Sent. A Gmail draft does not count as sent. |
| **Sent** | Marked as sent, with the date and who sent it. Inside its payment terms. | The client pays | Record a payment, Credit note, Void | Part paid, Paid, Overdue, Credited or Void. |
| **Part paid** | Some money has arrived. Some is still owed. | Payments (clerk or owner) | Record a payment, Credit note | Paid, Overdue or Credited. |
| **Overdue** | Past its due date and still owed. | Payments (clerk or owner) | Send reminder, Log call, Record a payment | Paid or Credited. Listed in Aged receivables. |
| **Paid** | Everything owed has been received. | Nobody | None | Counted in Payments received in the month-end pack. |
| **Credited** | Cancelled in full or part by a credit note. The reason is always kept. A credit note waits for the owner and only reduces what is owed once approved. | Owner approves | Approve credit note | Counted in Credit notes and adjustments in the month-end pack. |
| **Withdrawn** | The clerk took back an invoice that was waiting or sent back and never approved, with a required reason. Shows who and when. The record and its number are kept, never deleted, so numbers stay in sequence and every number is accounted for. | Sales, if the work is still needed | Copy to a new invoice | Left out of every report. |
| **Void** | Cancelled by the owner with a required reason, before any payment. The number stays on the Sales log. | Sales, if the work is still needed | Copy to a new invoice | Left out of every report. The copy opens in the Issue form and gets the next number, so there is no gap. |

A quote has its own five states: **Draft**, **Sent** (Mark as sent records the date and who sent it), **Accepted** (button: Mark accepted), **Declined** (button: Mark declined) and **Expired** (set by itself when a Sent quote passes its valid-until date). A Declined or Expired quote has **Reopen as draft**, which sets a new valid-until date 30 days on. "Turn into invoice" only appears on an Accepted quote. It fills the Issue form, and the quote then shows the invoice number.

**Approval.** The owner sets a limit in Settings (default £5,000 on the total including VAT). An invoice over it, and an invoice with any price that is not the list price, waits for the owner when the clerk issues it. If the owner issues it, the owner is recorded as the approver. Every credit note waits for the owner in the same way. The clerk can see the status and has no Approve button.

**Credit notes and VAT.** An approved credit note lowers Output VAT and net sales in the VAT summary, the pack's VAT line, Sales by client and the forecast's VAT payment, by its net and VAT amounts (waiting ones count for nothing).

**No hidden discounts.** If a line is not at the list price the invoice shows the line at list price and a Discount line under it with the percentage and the reason. Automatic discounts come only from the owner's rules in Settings (a trade customer percentage for named clients, and a volume break by quantity). The larger rule applies. A price typed by hand needs a "Reason for the price change" and the owner's approval. The invoice prints a cash discount line only when Settings has one. Nothing is hard coded.

An issued invoice is never edited. To change one, make a credit note. It needs an amount (no more than is still owed) and a reason.

### The month-end pack is the end product

1. **Preview.** The pack page shows exactly what the accountant gets: eight items, each Ready or Needs a fix, with the fix as a plain sentence beside it. The eighth, Waiting for approval, lists invoices and credit notes the owner has not dealt with yet. It never blocks the pack. On a phone each item is one line. Tap it for the details.
2. **Mark as reviewed.** The owner or the accountant presses it, but only on or after the last day of the month ("You can review this pack from 31 Dec 2026"). To close sooner, use "Close the month early". It needs a reason. If an item still says Check, they must write why it is fine to go ahead.
3. **Lock.** After review the pack is a snapshot: every figure is frozen as it was at review. The page title becomes "Locked pack, reviewed 5 Nov 2026 by R. Patel" and Preview and Heads up wording goes. No invoice or payment can be dated in that month. The page says why, with a "Fix:".
4. **Later changes.** Only a credit note or an adjustment, each with its reason. They are listed under "Changes after review" and counted in the pack. Only the owner adds an adjustment.

### Report periods

- **Sales by client:** Period is This month, Last month, This quarter, Last quarter, This year, or Custom with From and To. The summary line names the period.
- **VAT summary:** pick a VAT return quarter (calendar quarters in this demo: Jan to Mar, Apr to Jun, Jul to Sep, Oct to Dec) or Custom. Linden and Moss are invented, so check your own VAT stagger with your accountant.
- **Aged receivables:** an "As at" date. Only invoices issued by then and payments received by then count. Reminder buttons show for today only. Buckets are Current (not yet due), 1-30, 31-60, 61-90 and 90+ days overdue.
- **Cash flow forecast:** starts from today and runs 13 weeks. Money due on a weekend or a UK bank holiday (25 Dec, 26 Dec, 1 Jan and the substitute days) settles on the next working day, in or out, because banks are closed. Overdue supplier bills are their own line, "Overdue supplier bills", in the first period of both Cash flow and Day by day, and both views use the same figures. VAT paid out is Net VAT due.

Each report page opens with a plain-words summary box. The box has no "Decision:" or "Use this to" line. A short instruction appears only where the page would be unclear without it (for example "Check these totals before they go to your accountant."). Each page has its controls on the same page:
- Cash flow: whether to chase customers sooner, delay a payment, or arrange a short-term facility. The page links to Aged receivables and has a "Pay a week later" button on each supplier bill.
- Aged receivables: who do I chase first? Each overdue row has Send reminder (opens the draft in place), Log call (a date and a note), a Last chased date and a Chased pill. The summary reads, for example, "3 of 5 overdue invoices chased this week".
- VAT summary: do these totals look right before they go to the accountant? "Check it in the month-end pack" goes on to the pack.
- Sales by client: where to spend your time next. This is a planning decision taken away from the page.
- Month-end pack: can the pack go, or must something be fixed first? Download pack, Email draft (a draft only) and Mark as reviewed.

## What it does

An invented small trading company sells packaging and craft materials to shops. The page `docs/index.html` opens on a "Sign in as" screen (demo only). Then it has up to five roles along the top, depending on who signed in. Each has a few calm tabs:

1. **Sales:** Issue an invoice (with Save as draft and Save as quote), Quotes and drafts, Sales log (Mark as sent, Waiting for approval, Void).
2. **Back office:** Products and prices (with Import a price list and Data checks), Clients and suppliers.
3. **Payments:** Record a payment, Overdue and reminders.
4. **Reports:** Cash flow, Day by day, Aged receivables, VAT summary, Sales by client, Month-end pack.
5. **Access** (owner only): Users and access, Settings.

**Web demo only:** the Quotes and drafts, Settings, approval, void and Mark as sent screens exist in the web demo and in the tested shared logic (`src/Core.gs`). Their Google Sheet screens are not built. The Apps Script side only reads the reason for a changed price, from cell E2 of the Issue sheet.

Issuing: pick a client, add lines. Each line shows Quantity, Unit price, VAT rate and Amount excl. VAT. The invoice ends with Total excl. VAT, VAT and Total incl. VAT. UK clients get a VAT invoice. EU and other overseas clients get an Export invoice (the country list and its VAT treatment sit in one table in src/Core.gs). The number (INV-2026-0046 style) is given only when you press Issue. A styled preview can be printed to PDF.

Cash flow: the standard UK 13-week forecast. Other receipts and Other payments come from the expected sales and regular costs the owner sets in Settings (here weekly walk-in sales, rent, wages and insurance), moved off weekends and bank holidays. VAT is the Net VAT due for the quarter, due one month and seven days after it ends. "Where the figures come from" lists every line with its source (a Sales invoice, a Supplier invoice, a Setting, or the VAT summary). Closing = opening + receipts - payments in every week. Weeks run across the page: Receipts (Cash from customers, Other receipts, Total receipts), Payments (Payments to suppliers, VAT, Other payments, Total payments), Net cash flow, Opening bank balance and Closing bank balance. A Minimum cash balance (500.00 here) flags any week that closes below it. Day by day shows the first 2 weeks with tick-as-paid. Ticking an invoice records a payment for what is still owed. On phones each week is a stacked card.

Open `docs/index.html` in any browser (the pictures and logo are copied into `docs/assets/` when you build). Nothing is sent or saved. The small "Demo tools" link at the bottom right of the footer opens "Pretend today is" and "Reset data".

Connecting what is. Creating what's next.

## Terms used

The wording follows HMRC's list of what a VAT invoice must show. Source: https://www.gov.uk/hmrc-internal-manuals/vat-trader-records/vatrec5010 (read on 11 Dec 2026). That page asks for the quantity, the unit price, the rate of VAT and the amount payable excluding VAT for each item, then the gross total excluding VAT and the total VAT.

| Where | Term used | Note |
| --- | --- | --- |
| Lines, invoice, sales log | Quantity, Unit price, VAT rate, Amount excl. VAT | HMRC's per-item particulars. |
| Invoice bottom block | Total excl. VAT, VAT (or Total VAT), Total incl. VAT | HMRC says "gross total amount payable, excluding VAT" and "total amount of VAT chargeable". "Total incl. VAT" is the common matching term. |
| Document type | VAT invoice | HMRC's own name for a full VAT invoice. |
| Overseas clients | Export invoice, no VAT charged | A common trade term. HMRC's page does not name this type, so check the rules with your accountant. |
| Products | Product code, Unit price, VAT rate | |
| Clients | Country, Payment terms, Invoice folder | VAT treatment is worked out from the country (table in src/Core.gs). |
| Cash flow forecast | Opening bank balance, Total receipts, Total payments, Net cash flow, Closing bank balance, Minimum cash balance, Cash from customers, Payments to suppliers | The usual UK 13-week forecast layout. I followed the wording of three published templates and guides: the Barclays cash flow forecast template, the Sage UK cash flow forecast guide and the Simply Business cash flow forecast template. I did not copy them. |
| Invoice status | Draft, Waiting for approval, Issued, Sent, Part paid, Overdue, Paid, Credited, Void | Plain words for where an invoice is. |
| Reports | Aged receivables, Days overdue, Overdue receivables, Receivable, Payable | Standard ledger terms. |
| Aged receivables buckets | Current (not yet due), 1-30, 31-60, 61-90, 90+ days overdue | Source: https://www.xero.com/us/guides/accounts-receivable-aging-report/ (read on 12 Dec 2026), which lists current, 1 to 30, 31 to 60, 61 to 90 and 90+. |
| VAT summary | Output VAT, Input VAT, Net VAT due | Output VAT is VAT on sales. Input VAT is VAT on supplier bills. Net VAT due is the difference. The cash flow VAT payment uses Net VAT due. |
| Cash flow warning | Weeks below minimum cash balance, Minimum cash balance reached | Counts the weeks that close under the minimum you set. No invented labels such as "Lowest point". |
| VAT invoice | Customer name and address, Tax point, Date of issue | HMRC's list (VATREC5010, re-read 12 Dec 2026) asks for the customer's name and address, the time of supply (tax point) and the date of issue. The tax point equals the issue date unless you set another. |
| Bank holidays | England and Wales, 2026 and 2027 | From the gov.uk bank holidays page, read on 12 Dec 2026. Update the list each year. |
| Access | Owner, Accounts clerk, Accountant | Three roles. |
| Settings | Approval limit, Discount rules, Cash discount, Expected sales and regular costs | The owner's rules. A cash discount is an early-payment reduction. If one is offered, the invoice must say so, so it prints only when set. |
| Supplier invoices | Invoice no, Amount due, Due date | |

## Errors and disabled buttons

Main buttons (Issue invoice, Save, Save payment, Make a credit note, Void invoice, Approve import, Send invite) are never greyed out. If something is missing when you press one, an error summary appears at the top of the page. It lists each problem with a link to its field, and each field also shows its own message (the GOV.UK pattern). The few buttons that must stay off (Print, Save PDF, Gmail draft and Mark as sent before an invoice is issued, Draft all reminders when nothing is overdue, view-only fields for the accountant) have the reason written next to them. `00-sign-in`, `01-issue-errors`, `01b-payment-errors` and `01b/01c` on the phone show this.

Every save says so. Client country: "Saved: Germany for Hartley and Finch". Opening and minimum balance: change them, press **Update forecast**, and it says "Forecast updated" (nothing changes until you press it). Mark as sent: "Marked as sent, 14 Dec 2026 by Sam Moss". Older messages are cleared first. The month-end "Close the month early" and "Add an adjustment" use the same error summary as the other forms. The accountant's Day by day and Cash flow pages show plain values, not greyed-out boxes, with one line on top: "View only: the owner changes these." (Only the owner can change them today; the clerk has no Reports tab.) Status pills hold one short sentence and there is one pill per row, for example "Check: total was blurred on the scan", "Below your £500 minimum by £681.90", "Balance goes below zero this week" and "Chased 14 Dec by Sam Moss". Each form says "All fields are required unless they say (optional)".

**Send back.** Next to Approve, the owner has Send back. It asks for a reason (required, with the error summary if empty). The item goes back to the clerk as "Sent back: [reason]". The clerk presses Edit and resubmit, changes it (an invoice keeps its number), and it waits for approval again. Credit notes work the same way.

## Sign-in in a real build

The demo's "Sign in as" screen lists roles only (Owner, Clerk, Accountant, "Clerk and Accountant (both roles)"), with one line above saying it is a demo. The sample person's name shows only after sign-in, in the header. It only picks a role. A real build would work like this:

- Staff sign in with their own Google accounts. The Sheet is shared only with them. The accountant gets view-only access to the Sheet.
- The Apps Script web app runs as the user who opens it. The script asks `Session.getActiveUser().getEmail()` who that is.
- Roles live in a protected Users tab (Name, Email, Role, Status, Last active). Only the owner can edit it. The code sets this with `Sheet.protect()` and takes every other editor off the protection.
- Every menu action and server call starts by looking the person up in the Users tab. A removed or unknown person gets "You don't have access to this. Ask your admin." The page is never trusted on its own.
- A role change or a removal takes effect on the next call, because the Users tab is read each time.
- The pack email is a Gmail draft only. The accountant's address is a Script property (`ACCOUNTANT_EMAIL`).

All of this has been run against mocks only. It has never been run in a real Google account. Whether `getActiveUser()` returns an address depends on how the web app is deployed and on the Workspace domain, so test it with your own accounts first.

## Product images

Each product has a small square picture (48px in tables, 64px on phone cards). Until a photo is added it shows a calm placeholder, never a broken image. Real photos go in `assets/products/` named by product code, for example `BX-KRAFT-M-NAT.jpg`. In Back office each product has Add image, Change and Remove. Files must be JPEG or PNG, 2 MB or smaller, and a wrong file gets a plain "Fix:" message. A price list can have an optional `Image` column with a file name. Use "Add product images" to choose the files. They are matched by file name. The Data checks list any row whose image is missing or the wrong type, and any added image that matches no row. Approve import stays off until all checks pass.

In Google, the pictures live in one Drive folder called "Product images" (its ID goes in the Script property `PRODUCT_IMAGE_FOLDER_ID`). The `Image` column on the Product list holds the file name. "Check the product images" on the menu checks that each named file is in the folder, is a JPEG or PNG and is 2 MB or smaller, and lists files no row uses. It uses documented Drive calls (Folder.getFilesByName, Folder.getFiles, File.getMimeType, File.getSize) and has only run against a mock. The Sheet does not display the pictures.

## Screenshot captions

Desktop files start `desktop-`, phone files start `phone-`.

- `01-issue-errors`: the invoice checks, each with a "Fix:" message.
- `02-issued`: an issued invoice with its number and preview.
- `03-sales-log`: the Sales log.
- `04-products`: Products and prices, with the product list closed as "Products (16)".
- `04b-products-list` and `04c-product-image-added`: the product list with placeholders, then with one photo added (a plain test square).
- `05-clients`: clients, with one that has no country set yet.
- `06-import-errors`: the Data checks catching a repeated code, a zero price, a missing VAT rate, an unknown category and a bad character. Approve import is off.
- `00-sign-in`, `16-users-and-access`, `16b-invite-errors`, `17-no-access`, `18-nav-clerk`, `18b-nav-accountant`, `18c-nav-clerk-and-accountant`: sign-in, the owner's user list, an invite with errors (the empty form, sent), a blocked page, and the menu each role sees.
- `03a-sales-log-open`, `03b-invoice-statuses`, `03c-credit-note`: statuses on the Sales log, the status table, and a credit note with its document preview (number, original invoice, reason, amount excl. VAT, VAT and total incl. VAT).
- `07-cashflow` and `07a-cashflow-day-by-day`: the 13-week forecast (weeks across), then the first 2 weeks day by day.
- `09-record-payment` and `09b-part-payment`: the form filled in, then the part payment recorded.
- `10-overdue-reminders`: overdue invoices and a reminder draft.
- `11-ageing`, `12-vat-summary`, `13-sales-by`, `14-month-end-pack`: the report pages, with As at, VAT quarter and Period controls.
- `07b-cashflow-accountant`: Cash flow as the accountant sees it, view only.
- `11b-ageing-send-reminder` and `11c-ageing-log-call`: Aged receivables with a reminder draft open in place, and the Log call form with its Fix messages.
- `02b-discount-invoice`, `02c-price-change-reason`: a trade customer invoice with Discount lines (percentage and reason), and the reason box a changed price needs.
- `03d-waiting-for-approval-clerk`, `03e-waiting-for-approval-owner`, `03f-approved`, `03i-credit-note-waiting`: an invoice with a changed price waiting, as the clerk sees it (no button) and as the owner sees it (Approve), then approved with who and when, and a clerk credit note waiting.
- `03g-void-invoice`, `03h-mark-as-sent`: Void with its required reason, and Mark as sent with the date and person.
- `19-quotes`, `19b-quote-to-invoice`, `19c-quotes-clerk`: the five quote states, an accepted quote turned into an invoice, and the clerk's view.
- `20-settings`, `20b-settings-errors`: the owner's Settings, and the Fix messages.
- `07c-cashflow-sources`: the forecast with "Where the figures come from" open (every line has its source).
- `09c-pay-in-full`, `11d-chase-marked-sent`: the amount still owed filled in with Pay in full, and a chase marked as sent.
- Phone: `18-quotes`, `19-settings`, `20-waiting-for-approval`, `21-cashflow-sources`, `22-pay-in-full`, `23-discount-invoice`, `24-price-change-reason`.
- `14b-pack-reviewed-locked` and `14c-pack-mark-reviewed`: a locked October pack, and a December pack closed early by the accountant with a reason.

All screenshots are of a demo build with made-up data.

## What is in the folder

- `assets/internova-logo.png`: the final InterNova logo (made for dark backgrounds), loaded by the page header and footer. Swap this one file to change it everywhere.
- `docs/index.html`: the demo page (one file). `docs/FACTS.md`: Google facts I checked, with quotes and links.
- `src/Core.gs`: the shared rules (money, VAT, dates, numbers, checks, invoice page, cash flow). The page uses the same text.
- `src/Code.gs`: the Google parts (menu, lock, sales log, PDF to Drive, Gmail draft, cash flow formulas).
- `src/csv/`: the Sheet layouts with the made-up data (import each as its own tab, including `payments.csv`).
- `tests/`: Node tests and a Playwright page check. `screenshots/`: desktop and phone pictures.
- `build/`: a small helper that rebuilds the CSVs and the page from the seed data. You do not need it to run the demo.

## How a client would use it

1. Make a Google Sheet. Import each CSV as a tab (File > Import > Insert new sheet). Name the tabs exactly as in `Code.gs` (Product list, Clients and suppliers, Sales log, Invoice register, Supplier invoices, Payments). Add a tab called "Issue an invoice" laid out as in `issue_form_layout.csv`.
2. Extensions > Apps Script. Paste in `Core.gs` and `Code.gs`.
3. Project settings > Script properties: add `INVOICE_FOLDER_ID` (the Drive folder for PDFs).
4. Reload the Sheet. A "Linden and Moss" menu appears. Run "Set up the Cash flow tab" once. Google will ask you to allow access. Read the list before you say yes.
5. Daily use: fill the form, "Check this invoice", "Issue this invoice", then "Save PDF" and, if wanted, "Create Gmail draft". The draft is never sent for you.
6. On the Cash flow tab type the bank balance in B1 and tick bills and invoices as paid.
7. Payments: open the Record a payment tab, press Record payment on the paid invoice and then Save payment. For late invoices choose "Make reminder drafts for overdue invoices". They are drafts. You press Send.
8. New price list: paste it into the Price list import tab, choose "Check the price list import", fix what it lists, then "Approve the price list import". Nothing is written until every check passes.
9. Month end: "Build the reports" fills the Overdue, VAT summary, Sales by and Month-end pack tabs. "Mark the month-end pack as reviewed" (owner or accountant) writes a row on the Month-end reviews tab and locks that month. "Make a credit note" writes a Credit note row on Payments with its reason.
10. Access: add a Users tab (`users.csv`) with one row per person. Use their Google account email. Choose "Check the Users tab" to see the problems.

## Cost

Nothing new if you stay inside Google (Sheets, Drive, Gmail, Apps Script). Google's own free or Workspace limits apply. I did not check the figures, so none are quoted.

## Reading supplier invoices (not built)

The supplier list here is seeded sample rows. No real PDF reading happens. How it could work: save supplier PDFs or photos in a Drive folder, have a script copy each into Google Docs, and read the text from the Doc. Google's developer page says Drive uses text recognition (OCR) when converting an **image** to a Doc. Its help page says PDFs and photos can be converted by hand, with a 2 MB limit and text at least 10 pixels high. I could **not** confirm that the same API route works on PDFs, so test with a few of your own PDFs first. A script would then look for the amount and due date. Anything it cannot find clearly gets the "Check" mark, and you confirm it by hand.

## How it was tested

- `npm test` runs 139 Node tests (including a palette-only check, a no-demo-wording check and a logo check): money rounding, VAT (half-penny cases, zero and reduced rates, bad rates), invoice numbering (1,000 in a row, lost counter, new year, gaps and repeats), dates (leap days, UK clock changes, bad dates, UK order), the checks and their "Fix:" messages, the 13-day balance (hand-worked cases, overdue, paid, below zero, bad items, random sums), payments (part payments, overpayment refused), ageing bands and their edges, VAT summary and sales-by sums, and every price list import check.
- Apps Script code runs against **mocks** of Sheets, Lock, Drive and Gmail. It has **never been run in a real Google account**. The Gmail draft step is mock-tested only. Sheet formulas are checked as text only.
- Access tests: each role sees only its own tabs, a blocked page opened by web address is refused, a removed person is locked out, a role change works on the next click, and every Apps Script entry point refuses the wrong role.
- Life cycle tests: statuses, credit notes (reason and amount checks), review, lock and adjustments, on both the page and the Apps Script mocks.
- Report period tests: this and last month, quarter and year; January and leap years; Custom with bad dates; VAT quarters; the As at date; and every weekday shown matches the calendar.
- An overflow test opens every tab, sub-tab and state at 1280, 1024 and 390 pixels wide and fails on text that spills out of its box, anything sticking out of a card or table, a table that scrolls sideways, or a figure shown in the heading font.
- `npm run pagecheck` clicks every path in the page with Chromium (422 checks, 91 screenshots) and watches the console. It also measures the gaps in the browser: space above every section heading (40px desktop, 32px phone), below it (12px), label to field (8px) and between stacked fields (24px) must all be equal. No errors at desktop or phone width. Tables use fixed, standard column widths and stack as cards on phones.

## Chasing, payments and a few small rules

- A reminder draft does not count as chased. "Chased" is set only by **Mark chase as sent**, which records the date and the person. Aged receivables says "chased in the last 7 days". Logging a call uses the same button.
- Record payment opens prefilled with what is still owed. **Pay in full** puts that amount back after a part payment is typed.
- Any heading that contains a figure is set wholly in Open Sans bold, as the portal does, so digits never sit inside Cormorant words.
- In the month-end pack the VAT line says "December only" and points to the VAT summary tab, because the VAT return covers the whole quarter.

## What could go wrong, and how it is handled

- **Two people issue at once.** A script lock makes one wait. If it waits 30 seconds it stops, and no number is used.
- **A save fails half way.** The counter only moves after the rows are written. The next number also looks at the log, so a number is never reused.
- **Someone deletes a log row.** "Check invoice numbers" lists gaps and repeats. It looks between the lowest and highest number only.
- **Client has no country set, product not on the list, no quantity, zero price, odd date.** Refused, with a "Fix:" message. No number is used.
- **Reader unsure about a supplier bill.** Marked "Check". It is still counted, so you do not under-plan.
- **Overdue items.** Listed apart and left out of the running balance, as nobody knows the pay day.
- **Typo in the opening balance.** The table waits and says how to fix it.
- **Rounding.** Money is held in pence. VAT is rounded half up on each line, then added.
- **HTML to PDF may look different from the preview.** Try one invoice first (not verified in Google's docs).

## Handover guide (one page)

1. **Setup** is the five steps above. Allow about 30 minutes.
2. **Change VAT rates or prices:** edit the Product list tab. Rates are in the "VAT rate %" column.
3. **Add a client:** new row on Clients and suppliers, Type "Client". Fill in the payment terms ("30 days") and the country. Without a country you cannot invoice them.
4. **Issue an invoice:** fill the form, Check, Issue. Never type invoice numbers by hand.
5. **Tidy up:** do not delete rows in the Invoice register. If one must go, note why.
6. **New year:** numbers restart at 0001 on the first invoice dated in the new year.
7. **Cash flow:** update B1 each morning. Tick items paid.
8. **If something fails:** read the message. Most say "Fix:". If the lock message appears, wait a minute.
9. **Limits to know:** one currency (£), up to 15 lines per invoice, invoice date within the last 30 days and not in the future.
10. **Export invoices** show no VAT here as an example rule. Check the real rules for your own sales with your accountant.


## Round 3: the owner's review rules (14 Dec 2026)

Rules applied from `common_brief.txt` lines 46 to 62, and what changed here.

- **Every path has an exit.** Declined and Expired quotes: Reopen as draft. Void invoice: Copy to a new invoice. Sent-back invoice or credit note: Edit and resubmit, or the clerk can Withdraw it (reason required; it becomes Withdrawn, never Void, because only the owner voids), or the owner can Void or Decline it. A credit note nobody wants is Withdrawn (clerk) or Declined (owner), kept in the Credit notes list with who, when and why, and never reduces what is owed. Credit note numbers are not reused. The month-end pack has a Waiting for approval item that asks for a fix but never blocks the review. An invoice still waiting in a month that has been locked cannot be approved there: the owner sends it back so the clerk can date it in an open month, or voids it.
- **Every approval can be sent back with a required reason.** Already true for invoices and credit notes. Now also the pack: the accountant has Send back to the owner (reason required). The pack shows who sent it back and why, review waits, and the owner fixes it and presses Resubmit for review with a note of what changed.
- **Every save confirms what changed.** Settings now says what changed ("changed approval limit £5,000.00 to £6,000.00"). Update forecast says the new opening and minimum balances and what they were before.
- **One plain-words pill per row.** The pack pill says Needs a fix instead of Check, with the fix beside it as a sentence. The Google Sheet pack now uses the same words.
- **Lists over about 10 rows.** The Sales log is now two plain sections, Open and Paid and closed, with one collapsed row per invoice (number, date, client, total, one pill), newest first. Tap a row for the amounts, lines, notes and buttons. Kept as tables because comparing rows matters: Aged receivables, Products, Quotes, Payments recorded, Credit notes, the cash flow and the pack.
- **Item names.** Client, supplier and product names are Open Sans 700 everywhere they appear in the page text (not inside the native dropdown lists, which the browser draws).
- **Forms clear on role switch.** Half-filled forms and old confirmation messages are cleared when someone switches role.
- **Credit note errors.** An empty credit note form now lists all three problems, not just the first.
- Checked and already passing, so not changed: no Use this or Decision lines, UK dates and weeks starting on Monday, access by role, no silent disabled buttons (the four invoice buttons that wait for an issued invoice show their reason beside them).

## Round 4: lists, edit panels, KPI tiles and History log (14 Dec 2026)

- **List first, Edit under the row.** Clients, Suppliers, Users and access, Discount rules and Regular costs are lists. Each row has Edit, which opens a pre-filled panel directly under that row with one Save changes and one Cancel. Only one row is open at a time. The old per-row dropdowns and the separate "Change" forms are gone. Saving says what changed ("Saved changes to Aldwick Gifts by Hannah Linden on 14 Dec 2026: country France (was Germany).").
- **Add is one button.** "Add client", "Add supplier", "Invite someone", "Add rule" and "Add line" sit above the list on the right. The form is closed until pressed, opens in place, and Cancel closes it. There was no way to add a client before; there is now.
- **Locked rows say why.** A Removed person shows "Removed. Blocked from signing in." and the only Owner shows "The only Owner cannot be removed." instead of Edit. Product names and prices are locked behind the price list import, so Products has no Edit; the page says so.
- **Settings.** Approval limit and Cash discount are two compact cards, each with one Save changes. Discount rules (n) and Expected sales and regular costs (n) are collapsed sections with counts, so at 1280 everything is on the first screen.
- **Credit note and Void are row actions.** Open an invoice in the Sales log and press Make a credit note or Void invoice. The amount and reason panel opens inside that row. No invoice picker. Record a payment keeps its invoice picker because it is a daily task, not admin.
- **Record payment is a row action.** Open an invoice in the Sales log and press Record payment (only on Sent, Part paid and Overdue invoices, and only for the clerk or owner). A panel opens under that row, prefilled with the amount still owed, today's date and Bank transfer, with Pay in full, a date, a method and one Save payment. The confirmation names the amount, invoice, client, date, person and what is still owed. The Record a payment screen no longer has an invoice picker. It is a list of unpaid invoices (same three statuses, newest first) using the same row action, so a bank statement can be worked through. Its "Still owed" tile opens that list. Payments recorded is still the table below it.
- **Filters.** Products has one plain row (Search, Category, Show) that is always visible, stacked on a phone, with a Clear link only while a filter is active. Importing a price list is one button, "Import a price list", top right of the list; the panel is closed by default.
- **KPI tiles.** Screens that opened with counts or "what needs you" lines now open with one row of equal tiles: Sales log, Quotes and drafts, Users and access, Clients and suppliers, Products, Settings, Overdue reminders, Record a payment, Issue an invoice and Month-end pack. The number is centred in Open Sans bold with a 1 to 3 word label below. Tiles that need attention have only a 2px gold border (no icon). Count tiles stay plain. Zero tiles are quiet but still work. The whole tile is a link to its filtered view ("Showing: Overdue invoices (3), Clear"), works with the keyboard and has a visible focus outline. 2 by 2 on a phone. The report pages (Cash flow, Day by day, Aged receivables, VAT, Sales by client) keep their written summary because they are narrative, not counts.
- **Summary boxes.** Every tab's summary box is one plain line of facts, with no heading and no extra explanation, with a turquoise #31D6CF bar on its left (decorative; the text colour is unchanged). The pattern is the same everywhere, for example "£14,047.00 owed: £9,663.60 current, £4,383.40 overdue." on Aged receivables, "£14,073.00 excl. VAT across 10 invoices: 9 open, 3 overdue, 1 paid." on the Sales log, and "Net VAT due, Q4: £x (output £a less input £b, n invoices)." on VAT summary. On the screens with tiles the box sits under the tile row. The long "What needs your attention" list on Cash flow is gone from the box; the warnings stay in the forecast itself. Nothing in the demo said "changes asked", so no wording needed changing to "Changes requested".
- **History log.** Every per-item record of what happened is called History log and is closed by default, with a count: each invoice (created or issued, asked for approval, sent back with reason, corrected and resubmitted, approved, marked as sent, payments, credit notes, withdrawn or voided), each quote, each credit note (opened from the Credit notes list) and each month-end pack (sent back, resubmitted, reviewed and locked). Nothing is called an audit trail, decision log, activity log or approval log.

New screenshots: desktop `09e` (payment panel in a Sales log row), phone `02d`, desktop `03n`, `03o`, `03p`, `04d`, `05b`, `05c`, `06b`, `16c`, `16d`, `19e`, `20c`, `20d`; phone `02b`, `02c`, `03d`, `03e`, `04b`, `04c`, `13b`, `13c`, `18c`, `24b`, `24c`. They show the history log open, the credit note and void panels inside a row, the products filter and import panel, a client or user being edited, the add forms, a discount rule being edited, and the quote history.

## Tests

- `npm test`: 139 Node tests on the shared logic and the Apps Script code (mocks only).
- `npm run pagecheck`: `tests/page_check.py` clicks every path, runs the overflow audit at 1280, 1024 and 390, and retakes the screenshots.
- `npm run walk`: `tests/walk_check.py` walks one month as real users, at 1280 with a mouse and at 390 with touch (tap). Quote, sent, accepted, turn into invoice, owner sends back (empty reason refused), clerk resubmits, approve, mark as sent, part payment, pay in full, chase (reminder draft, marked as sent, call), credit notes (withdraw, decline, approve), void then copy, forecast (Update forecast, Pay a week later, tick as paid), VAT quarter, pack (sent back, resubmitted, closed early, locked month refuses an invoice), access by link, and role switch clearing forms.
- `npm run rules`: `tests/rules_check.py` checks every tab for every role at both sizes: only that role's tabs, other screens refused by link, names in Open Sans 700, dates in UK form with the right weekday, no Use this or Decision lines, one pill per row and no one-word warning pills, no silent disabled button.
- `npm run kpi`: `tests/kpi_check.py` checks every KPI tile on 12 role and screen combinations at both sizes: equal tiles, centred Open Sans bold number, label of 1 to 3 words, gold border and icon only when attention is needed, zero tiles quiet, 2 by 2 on a phone, each tile's target (screen, filter and section) and that its count matches the rows in the list, keyboard focus outline and Enter.
- `npm run patterns`: `tests/patterns_check.py` checks the edit and add pattern at both sizes (list first, one Edit panel open at a time, one Save changes and one Cancel, pre-filled, Add closed by default and above the list, locked rows with a reason, first row on the first screen at 1280, filter row always visible with Clear only when active) and that every per-item log is called History log and is closed by default.
- `npm run check` runs all six.

New screenshots: `desktop-03k-credit-note-declined`, `desktop-03l-void-with-copy`, `desktop-19d-quote-reopened`, `desktop-14e-pack-sent-back` and phone `11b`, `17b`, `18b`, `20c`. The Sales log shots (`03a`, phone `17`) show the new sections.
