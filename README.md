# Invoicing and cash flow in Google Sheets

**Demo build with made-up data.** Linden and Moss Supplies is invented. So are its customers, suppliers, products, prices, VAT rates and dates. VAT rules here are examples, not advice.

## Process map (one page)

The process comes first. On a real job I would agree this map with you in writing before building anything.

| Role | Data in | Work | Information out | Control |
|---|---|---|---|---|
| **Sales** | Customer, product lines, quantities | Quote, then Order, then Delivery note, then Invoice, then Payment. A quote is turned into an order, an order into delivery notes (part deliveries are fine), a delivered delivery note into an invoice. Credit notes are asked for from an invoice and approved by the owner. | VAT invoice or Export invoice, PDF in Drive, Gmail draft | Every document gets its number only when it is final. Credit notes and large invoices wait for the owner. A Delivered delivery note is the only way to an invoice. |
| **Admin** | Supplier price list (CSV or paste), customer details | Import a price list, then clear the Data checks. Keep Country, Payment terms and Invoice folder up to date. | Product list, customer list | Approve import stays off until every check passes: repeated codes, missing VAT rate, price of zero or less, unknown category, unusual characters. |
| **Payments** | Bank statement lines: invoice, date, amount, method | Record each payment against an invoice. Part payments are fine. List what is overdue. | Amount still owed per invoice, reminder drafts | Payment checks: real invoice, real date, not in the future, not more than is owed, not in a reviewed month. Reminders are drafts only. Nothing is sent. |
| **Reports** (owner and accountant) | Invoices, payments, supplier invoices, opening balance | Cash flow (any From and To, shown by day, week or month, 13 weeks by default), Aged debtors, VAT return, Sales analysis (By customer or By product), Month-end pack | One decision per page, and a pack for the accountant | The month-end pack marks each item Ready or Not ready, with a Check sentence that links to the fix. The owner or accountant presses Lock month once the month has ended. |
| **Users** (owner only, under Admin) | Names and Google account emails | Invite, change a role, remove | Who can see and do what | Removed people are locked out on their next click. The last Owner cannot be removed. |

The customer sees only what Sales sends: the invoice and any reminder, after the owner has read it.

### Who can do what

| | Owner | Accounts clerk | Accountant | Clerk and Accountant (one person, both roles) |
|---|---|---|---|---|
| Sales, Payments, Admin (products, customers, suppliers) | Yes | Yes | No | Yes |
| Quotes, Orders, Delivery notes, Generate invoice, Mark as sent | Yes | Yes | No | Yes |
| Ask for a credit note | Yes (approved at once, with the owner named) | Yes (waits for the owner) | No | Yes (waits for the owner) |
| Approve credit notes and large or changed-price invoices, Void an invoice | Yes | No (sees the status, no button) | No | No (cannot approve their own items) |
| Settings: approval limit, discount rules, early payment discount, expected sales and regular costs | Yes | No | No | No |
| Reports and Month-end pack (view, download, email draft) | Yes | No | Yes, read only | Yes, read only |
| Lock month | Yes | No | Yes | Yes |
| Add an adjustment to a locked month | Yes | No | No | No |
| Users | Yes | No | No | No |

A person can hold more than one role. They get the combined access of those roles, and nothing else. In the demo, Priya Nair is both Clerk and Accountant: she sees Sales, Payments, Reports and Admin, but not Maintain users, and she cannot approve anything. On the Users page each role is a checkbox. In the Users sheet the roles sit in one cell, like `clerk, accountant`. The same rule is applied in `Code.gs`, so a changed page cannot get more.

The page is a demo, so its "Sign in as" screen has no password. The role names, the menus and the "You don't have access to this. Ask your admin." message are the real design.

### The chain: Quote, Order, Delivery note, Invoice, Payment

Each step is its own section under Sales: **Quotes | Orders | Deliveries | Invoices | Credit notes**. Payments stays its own top tab. Every section has tiles, collapsed status sections, a From and To filter and a History log. Links on a record jump to the section of the record before or after it, and each record lists the numbers before and after it.

Only quotes and orders have a "New" button. A delivery note is made from an order ("Create delivery note", pick the lines and quantities). An invoice is made from a delivered delivery note ("Generate invoice", which copies its lines and quantities). There is no invoice form and no invoice draft.

**Numbers.** QUO-2026-0001, ORD-2026-0001, DN-2026-0001, INV-2026-0001, PAY-2026-0001 and CN-2026-0001: type, year and four digits. A number is given when the document becomes final (a draft quote or an order not yet saved shows "Draft" and has no number). Numbers run in order per type and year, with no gaps. A number is never reused or changed: a cancelled order keeps its number. The number comes first in every row, in the opened record, in the toasts and in the History log, and search finds it. An earlier date has a lower number.

| Document | Statuses | Notes |
|---|---|---|
| Quote | Draft, Sent, Accepted, Declined, Expired | The action on an Accepted quote is "Turn into order". |
| Order | Open, Part delivered, Delivered, Invoiced, Cancelled | Cancel order (with a reason) is on an opened Open order. A Part delivered order only offers "Cancel the rest". |
| Delivery note | Ready to despatch, Delivered | Delivered records the date and "Received by". No prices on a delivery note. |
| Invoice | Generated, Waiting for approval, Changes requested, Sent, Overdue, Paid, Closed | Each status is its own section and tile. Sent holds invoices that are part paid or part credited, and the row says so. Closed holds Credited, Void and Withdrawn invoices; the pill keeps that word. An invoice waiting for approval shows Draft instead of a number until the owner approves it, and cannot be printed. |
| Credit note | Waiting for approval, Changes requested, Approved, Declined | Created only from an invoice with "Request credit note"; the owner approves in Credit notes. Withdrawn counts under Declined. |

Items waiting for the owner sit in one place only: the Waiting for approval section of Invoices or Credit notes. The row has one button, Review, which opens Approve, Request changes and (for credit notes) Decline inside the row.

**Approval.** The owner sets a limit in Settings (default £5,000 including VAT). A clerk's invoice over it waits for the owner. Every credit note waits for the owner. The owner can Approve or Request changes (with a reason); the clerk can Resubmit or Withdraw. Void invoice is an owner action on the opened invoice, with a reason; voiding or withdrawing releases the delivery note, so a new invoice can be generated from it and gets a new number.

**Credit notes and VAT.** An approved credit note lowers Output VAT and net sales in the VAT return, the pack's VAT line, Sales analysis and the forecast's VAT payment. Waiting ones count for nothing.

**Tax point.** The invoice shows the Delivery date from the delivery note. A Tax point line appears only when the invoice date is more than 14 days after the delivery date, because the tax point is then the delivery date (HMRC VAT Notice 700). The invoice date and the due date always show.

**Out of scope:** returns, statements, purchase orders and stock are out of scope. The credit note and void features are kept as they are.

### The month-end pack is the end product

1. **Preview.** The pack page shows what the accountant gets: eight items. Each has a plain status, Ready or Not ready, and a Check sentence that opens the screen where it is fixed. On a phone each item is one line with its Check sentence under it.
2. **Lock month.** The owner or the accountant presses Lock month. It is offered only once the month has ended, from the 1st of the next month. Before that the page reads "Lock month from 1 Jan 2027." There is no early locking. If an item is still Not ready, a reason is asked for.
3. **Locked.** After Lock month the pack is a snapshot. The page shows "Locked on 14 Dec 2026 by R. Patel." An invoice, payment or delivered date cannot be dated in a locked month. Generate invoice and Payments are never blocked by a lock on the current month, because the current month cannot be locked.
4. **Later changes.** Only a credit note or an adjustment, each with its reason. They are listed under "Changes after review". Only the owner adds an adjustment.

### Report periods

Every figure on Sales analysis, the VAT return and the Month-end pack follows the From and To dates. The pack can be viewed for any range, but Lock month works only on one whole calendar month. A period that has ended shows its final result: Aged debtors are as at its last day, and the live data checks (customer countries, supplier amounts marked Check) are not repeated for it. Cash flow is a forecast from today, so they have no period. Invoice, order and quote lists show current statuses for the documents dated in the period.

- **Sales analysis:** From and To dates with quick picks (This month, Last month, This quarter, Last quarter, This year). By customer or By product. The summary line names the period.
- **VAT return:** From and To dates with quick picks for the VAT return quarters (calendar quarters in this demo: Jan to Mar, Apr to Jun, Jul to Sep, Oct to Dec). Linden and Moss are invented, so check your own VAT stagger with your accountant.
- **Aged debtors:** an "As at" date. Only invoices issued by then and payments received by then count. Reminder buttons show for today only. Buckets are Current (not yet due), 1-30, 31-60, 61-90 and 90+ days overdue.
- **Cash flow:** From and To dates with quick picks Next 2 weeks, Next 4 weeks and Next 13 weeks, and Show by Day, Week or Month (Day shows one row per day). From cannot be before today ("Enter a From date from today."). The same alerts show in every Show by: Action needed when the balance goes below zero, Check when it goes below the minimum cash balance. In the Month view each row shows the lowest balance reached in that month. The closing tile reads the period end, for example "Month ending Mar 2027". Customer receipts due on a weekend or a UK bank holiday arrive on the next working day. VAT and other HMRC payments, and wages, are paid on the last working day before. Overdue supplier bills are their own line. VAT paid out is Net VAT due.

Each list page opens with a one-line summary box, with the tiles under it. The tiles add up to the number in the summary. Each report page opens with a plain-words summary box. The box has no "Decision:" or "Use this to" line. A short instruction appears only where the page would be unclear without it (for example "Check these totals before they go to your accountant."). Each page has its controls on the same page:
- Cash flow: whether to chase customers sooner, delay a payment, or arrange a short-term facility. The page links to Aged debtors and has a Review button on each supplier bill, which opens "Mark as checked" and "Move payment one week".
- Aged debtors: who do I chase first? Each overdue row has one Chase button. It opens the row with "Create reminder draft" and "Log call". A row never chased shows "Check: never chased", which opens Credit control for that customer. The summary reads, for example, "3 of 5 overdue invoices chased this week".
- VAT return: do these totals look right before they go to the accountant? "Check it in the month-end pack" goes on to the pack.
- Sales analysis: where to spend your time next. This is a planning decision taken away from the page.
- Month-end pack: can the pack go, or must something be fixed first? Download pack, Create email draft and Lock month.

## What it does

An invented small trading company sells packaging and craft materials to shops. The page `docs/index.html` opens on a "Sign in as" screen (demo only). Then the tabs along the top run Sales, Payments, Reports and Admin, with Admin always last, depending on who signed in. Each has a few calm sub-tabs:

1. **Sales:** Quotes, Orders, Deliveries, Invoices and Credit notes, each with tiles, status sections, a From and To filter and a History log.
2. **Payments:** Payments received (with a "Payments dated between" filter), Credit control.
3. **Reports:** Cash flow, Aged debtors, VAT return, Sales analysis, Month-end pack.
4. **Admin:** Maintain products (with Import a price list and Data checks), Maintain customers, Maintain suppliers, Maintain users and Maintain settings (owner only). Only the owner changes a unit price or VAT rate. Others see "The owner can change this."

On a phone five sub-tabs sit three over two, with the full names.

**Web demo only:** the quote, order, delivery note, invoice generation, credit note, Settings, approval and void screens exist in the web demo and in the tested shared logic (`src/Core.gs`). The Apps Script version in `src/Code.gs` still has its earlier Issue menu and is not modelled on the chain.

Quotes and orders: select a customer (a searchable list), then select products (also searchable) and type quantities. Each line shows Quantity, Unit price, VAT rate and Amount excl. VAT. The invoice ends with Total excl. VAT, VAT and Total incl. VAT. UK customers get a VAT invoice. EU and other overseas customers get an Export invoice (the country list and its VAT treatment sit in one table in src/Core.gs). The number (INV-2026-0046 style) is given only when you press Issue. A styled preview can be printed to PDF.

Cash flow: the standard UK 13-week forecast. Other receipts and Other payments come from the expected sales and regular costs the owner sets in Settings (here weekly walk-in sales, rent, wages and insurance), moved off weekends and bank holidays. VAT is the Net VAT due for the quarter, due one month and seven days after it ends. "Where the figures come from" lists every line with its source (a Sales invoice, a Supplier invoice, a Setting, or the VAT return). Closing = opening + receipts - payments in every week. Weeks run across the page: Receipts (Cash from customers, Other receipts, Total receipts), Payments (Payments to suppliers, VAT, Other payments, Total payments), Net cash flow, Opening bank balance and Closing bank balance. A Minimum cash balance (500.00 here) flags any week that closes below it. Choose Show by Day to see each day, with tick-as-paid. Ticking an invoice records a payment for what is still owed. On phones each week is a stacked card.

Open `docs/index.html` in any browser (the pictures and logo are copied into `docs/assets/` when you build). Nothing is sent or saved. The small "Demo tools" link at the bottom right of the footer opens "Pretend today is" and "Reset data". The demo starts on the real date, so every sample date moves with it. Add ?today=2026-12-14 to the address to open it on a fixed day.

Connecting what is. Creating what's next.

## Terms used

The wording follows HMRC's list of what a VAT invoice must show. Source: https://www.gov.uk/hmrc-internal-manuals/vat-trader-records/vatrec5010 (read on 11 Dec 2026). That page asks for the quantity, the unit price, the rate of VAT and the amount payable excluding VAT for each item, then the gross total excluding VAT and the total VAT.

| Where | Term used | Note |
| --- | --- | --- |
| Lines, invoice, invoices list | Quantity, Unit price, VAT rate, Amount excl. VAT | HMRC's per-item particulars. |
| Invoice bottom block | Total excl. VAT, VAT (or Total VAT), Total incl. VAT | HMRC says "gross total amount payable, excluding VAT" and "total amount of VAT chargeable". "Total incl. VAT" is the common matching term. |
| Document type | VAT invoice | HMRC's own name for a full VAT invoice. |
| Overseas customers | Export invoice, no VAT charged | A common trade term. HMRC's page does not name this type, so check the rules with your accountant. |
| Products | Product code, Unit price, VAT rate | |
| Customers | Country, Payment terms, Invoice folder | VAT treatment is worked out from the country (table in src/Core.gs). |
| Cash flow forecast | Opening bank balance, Total receipts, Total payments, Net cash flow, Closing bank balance, Minimum cash balance, Cash from customers, Payments to suppliers | The usual UK 13-week forecast layout. I followed the wording of three published templates and guides: the Barclays cash flow forecast template, the Sage UK cash flow forecast guide and the Simply Business cash flow forecast template. I did not copy them. |
| Invoice status | Generated, Waiting for approval, Changes requested, Sent, Overdue, Paid, Credited, Void, Withdrawn | Plain words for where an invoice is. |
| Reports | Aged debtors, Days overdue, Overdue receivables, Receivable, Payable | Standard ledger terms. |
| Aged debtors buckets | Current (not yet due), 1-30, 31-60, 61-90, 90+ days overdue | Source: https://www.xero.com/us/guides/accounts-receivable-aging-report/ (read on 12 Dec 2026), which lists current, 1 to 30, 31 to 60, 61 to 90 and 90+. |
| VAT return | Output VAT, Input VAT, Net VAT due | Output VAT is VAT on sales. Input VAT is VAT on supplier bills. Net VAT due is the difference. The cash flow VAT payment uses Net VAT due. |
| Cash flow warning | Week (or Day, Month) below minimum cash balance, Minimum cash balance reached | Counts the weeks that close under the minimum you set. No invented labels such as "Lowest point". |
| Alert levels | Action needed (maroon), Check (gold), Info (blue) | One severity system. The headline carries the colour, the detail below is black. Each item is its own box, Action needed first. Every item opens the place where it is handled; if the role cannot act it says "The owner can change this." |
| Invoice dates | Delivery date, Tax point | The printed invoice shows the Delivery date from the delivery note. Tax point appears only when the invoice date is more than 14 days after the delivery date. |
| Invoice status | Part credited | A credit note has been approved and the rest is still owed. The pill reads Sent and the row says part credited. |
| Credit notes | Draft until approved, then CN-2026-0001 | Declined or withdrawn requests never take a CN number. |
| VAT return boxes | Box 1 to Box 9 | The HMRC box numbers, with Net VAT due in Box 5. |
| Payments | Payments received | Recorded in Payments only, not from the Invoices list. Owed means invoices that have been sent and are not fully paid. |
| Prices | Owner only | Only the owner changes unit price and VAT rate. The clerk sees "Only the owner can change prices." Changes apply to new quotes and orders only and are logged in the product History. |
| VAT invoice | Customer name and address, Date of issue | HMRC's list (VATREC5010, re-read 12 Dec 2026) asks for the customer's name and address, and the date of issue. The invoice carries the date of issue and the due date. |
| Bank holidays | England and Wales, 2026 and 2027 | From the gov.uk bank holidays page, read on 12 Dec 2026. Update the list each year. |
| Access | Owner, Accounts clerk, Accountant | Three roles. |
| Settings | Approval limit, Discount rules, Early payment discount, Expected sales and regular costs | The owner's rules. An early payment discount is an early-payment reduction. If one is offered, the invoice must say so, so it prints only when set. |
| Supplier invoices | Invoice no, Amount due, Due date | |

## Terminology table (every label checked against standard UK terms)

Rule applied: use the word an accountant, HMRC, Sage UK or Xero UK would use. Sources: HMRC VAT guidance (gov.uk, "VAT Return", "prompt payment discount"); Sage UK help ("Aged debtors and creditors", Sage 200 "Customer reports", "Despatch"); Xero ("Generate invoice", "Sales orders", "Customers"); ICAEW for month-end close wording. Read 12 to 15 Dec 2026.

| Current wording | Standard UK term | Source | Changed? |
| --- | --- | --- | --- |
| Customers (was Clients, contacts) | Customers | HMRC, Sage, Xero all say customer | Yes |
| Maintain products / customers / suppliers / settings / users | Maintain (Sage "Maintain" screens) | Sage UK | Yes, contacts split into customers and suppliers |
| Invoices (was Sales log) | Sales invoices | Sage, Xero | Yes |
| Credit control (was Overdue and reminders) | Credit control | Sage UK | Yes |
| Payments received (was Record a payment) | Payments received | Sage, Xero | Yes |
| Generate invoice (kept) | Generate invoice | Xero, Sage | Yes |
| Aged debtors (was Aged receivables) | Aged debtors | Sage UK help; Xero UK uses "Aged Receivables Summary", Sage UK is the closer match | Yes |
| Cash flow (was Cash flow and Daily cash flow) | One Cash flow tab with From, To and Show by Day, Week or Month | One report with a date filter, like Sales analysis | Yes |
| Demo date (was Pretend today) | Not an accounting term, a demo control | n/a | Yes |
| VAT return (was VAT summary) | VAT Return | HMRC | Yes |
| Early payment discount (was Cash discount) | Early payment discount (HMRC: prompt payment discount) | HMRC | Yes |
| Volume discount (was Volume break) | Volume discount | Common trade term | Yes |
| Trade discount (was Trade customer rate) | Trade discount | Common trade term | Yes |
| Ready to despatch (was Ready to send) | Ready to despatch | Sage UK "Despatch" | Yes |
| Quotes, Orders, Deliveries, Delivery note, Invoices, Credit notes | Quotation, Sales order, Delivery note, Sales invoice, Credit note | Sage, Xero | No (short forms) |
| Statuses: Draft, Sent, Accepted, Declined, Expired, Open, Part delivered, Delivered, Invoiced, Cancelled, Part paid, Paid, Overdue, Credited, Void | Same | Sage, Xero | No |
| Generated | Generated (status after Generate invoice) | Business owner's choice | No |
| Waiting for approval, Changes requested, Approved, Withdrawn | Approval workflow wording | Xero "Awaiting approval" | No |
| Still owed, Check | Plain English | n/a | No |
| Month-end pack | Month-end pack | ICAEW | No |
| Lock month | Lock period / period close | Sage, Xero | Yes (no early locking) |
| Cash flow forecast, Opening bank balance, Closing bank balance, Net cash flow, Total receipts, Total payments | Same | Standard forecast layout | No |
| Product code, Unit price, VAT rate, Quantity, Amount excl. VAT, Total incl. VAT | Same | HMRC VATREC5010 | No |
| Net VAT due, VAT on sales, Output VAT, Input VAT | Same | HMRC | No |
| Days overdue, Due date, Invoice no, Payment date, Method | Same | Standard | No |
| Discount rules, Approval limit, Settings | Same | Standard | No |
| Users, Roles, Owner, Clerk, Accountant | Same | Standard | No |
| Move payment one week, Create reminder draft, Create all reminder drafts, Create Gmail draft, Log call | Action labels in plain words | n/a | Yes |

Not in scope: returns, statements, purchase orders and stock.

## Errors and disabled buttons

Main buttons (Generate invoice, Save, Save payment, Request credit note, Void invoice, Approve import, Add user) are never greyed out. If something is missing when you press one, an error summary appears at the top of the page. It lists each problem with a link to its field, and each field also shows its own message (the GOV.UK pattern). The few buttons that must stay off (Print, Save PDF, Gmail draft and Mark as sent before an invoice is issued, Draft all reminders when nothing is overdue, view-only fields for the accountant) have the reason written next to them. `00-sign-in`, `01-issue-errors`, `01b-payment-errors` and `01b/01c` on the phone show this.

Every save says so. Customer country: "Saved changes to Hartley and Finch: country Germany (was France)". Opening and minimum balance: change them, press **Update forecast**, and it says "Forecast updated" (nothing changes until you press it). Mark as sent: "Marked as sent, 14 Dec 2026 by Sam Moss". Older messages are cleared first. The month-end "Lock month" and "Add an adjustment" use the same error summary as the other forms. The accountant's Cash flow page shows plain values, not greyed-out boxes, with one line on top: "View only: the owner changes these." (Only the owner can change them today; the clerk has no Reports tab.) Status pills hold one short sentence and there is one pill per row, for example "Check: total was blurred on the scan", "Below your £500 minimum by £681.90", "Balance goes below zero this week" and "Chased 14 Dec by Sam Moss". Each form says "All fields are required unless they say (optional)".

**Request changes.** Next to Approve, the owner has Request changes. It asks for a reason (required, with the error summary if empty). The item goes back to the clerk as "Changes requested: [reason]". The clerk presses Edit and resubmit, changes it (an invoice keeps its number), and it waits for approval again. Credit notes work the same way.

## Sign-in in a real build

The demo's "Sign in as" screen lists roles only (Owner, Accounts clerk, Accountant, Accounts clerk and Accountant), under the line "Demo sign-in. Real users sign in with their own account." The sample person's name shows only after sign-in, in the header. It only picks a role. A real build would work like this:

- Staff sign in with their own Google accounts. The Sheet is shared only with them. The accountant gets view-only access to the Sheet.
- The Apps Script web app runs as the user who opens it. The script asks `Session.getActiveUser().getEmail()` who that is.
- Roles live in a protected Users tab (Name, Email, Role, Status, Last active). Only the owner can edit it. The code sets this with `Sheet.protect()` and takes every other editor off the protection.
- Every menu action and server call starts by looking the person up in the Users tab. A removed or unknown person gets "You don't have access to this. Ask your admin." The page is never trusted on its own.
- A role change or a removal takes effect on the next call, because the Users tab is read each time.
- The pack email is a Gmail draft only. The accountant's address is a Script property (`ACCOUNTANT_EMAIL`).

All of this has been run against mocks only. It has never been run in a real Google account. Whether `getActiveUser()` returns an address depends on how the web app is deployed and on the Workspace domain, so test it with your own accounts first.

## Product images

Each product has a small square picture (48px in tables, 64px on phone cards). Until a photo is added it shows a calm placeholder, never a broken image. Real photos go in `assets/products/` named by product code, for example `BX-KRAFT-M-NAT.jpg`. In Maintain products each row shows the picture and one button, Change image (Add image if there is none). Edit and Remove image are inside the opened row. Files must be JPEG or PNG, 2 MB or smaller, and a wrong file gets one plain sentence that says what to do. A price list can have an optional `Image` column with a file name. Use "Add product images" to choose the files. They are matched by file name. The Data checks list any row whose image is missing or the wrong type, and any added image that matches no row. Approve import stays off until all checks pass.

In Google, the pictures live in one Drive folder called "Product images" (its ID goes in the Script property `PRODUCT_IMAGE_FOLDER_ID`). The `Image` column on the Product list holds the file name. "Check the product images" on the menu checks that each named file is in the folder, is a JPEG or PNG and is 2 MB or smaller, and lists files no row uses. It uses documented Drive calls (Folder.getFilesByName, Folder.getFiles, File.getMimeType, File.getSize) and has only run against a mock. The Sheet does not display the pictures.

## Screenshots

The pictures in `screenshots/` come from earlier rounds and show the old Issue form and Sales log. They are not current and the checks no longer retake them.

## What is in the folder

- `assets/internova-logo.png`: the final InterNova logo (made for dark backgrounds), loaded by the page header and footer. Swap this one file to change it everywhere.
- `docs/index.html`: the demo page (one file). `docs/FACTS.md`: Google facts I checked, with quotes and links.
- `src/Core.gs`: the shared rules (money, VAT, dates, numbers, checks, invoice page, cash flow). The page uses the same text.
- `src/Code.gs`: the Google parts (menu, lock, invoice log, PDF to Drive, Gmail draft, cash flow formulas).
- `src/csv/`: the Sheet layouts with the made-up data (import each as its own tab, including `payments.csv`).
- `tests/`: Node tests and a Playwright page check. `screenshots/`: desktop and phone pictures.
- `build/`: a small helper that rebuilds the CSVs and the page from the seed data. You do not need it to run the demo.

## How a customer would use it

1. Make a Google Sheet. Import each CSV as a tab (File > Import > Insert new sheet). Name the tabs exactly as in `Code.gs` (Product list, Customers and suppliers, Sales log, Invoice register, Supplier invoices, Payments). Add a tab called "Issue an invoice" laid out as in `issue_form_layout.csv`.
2. Extensions > Apps Script. Paste in `Core.gs` and `Code.gs`.
3. Project settings > Script properties: add `INVOICE_FOLDER_ID` (the Drive folder for PDFs).
4. Reload the Sheet. A "Linden and Moss" menu appears. Run "Set up the Cash flow tab" once. Google will ask you to allow access. Read the list before you say yes.
5. Daily use: fill the form, "Check this invoice", "Issue this invoice", then "Save PDF" and, if wanted, "Create Gmail draft". The draft is never sent for you.
6. On the Cash flow tab type the bank balance in B1 and tick bills and invoices as paid.
7. Payments: open the Payments received tab, press Record payment on the paid invoice and then Save payment. For late invoices choose "Create reminder drafts for overdue invoices". They are drafts. You press Send.
8. New price list: paste it into the Price list import tab, choose "Check the price list import", fix what it lists, then "Approve the price list import". Nothing is written until every check passes.
9. Month end: "Build the reports" fills the Overdue, VAT return, Sales by and Month-end pack tabs. "Lock the month" (owner or accountant, from the 1st of the next month) writes a row on the Month-end reviews tab and locks that month. "Make a credit note" writes a Credit note row on Payments with its reason.
10. Access: add a Users tab (`users.csv`) with one row per person. Use their Google account email. Choose "Check the Users tab" to see the problems.

## Cost

Nothing new if you stay inside Google (Sheets, Drive, Gmail, Apps Script). Google's own free or Workspace limits apply. I did not check the figures, so none are quoted.

## Reading supplier invoices (not built)

The supplier list here is seeded sample rows. No real PDF reading happens. How it could work: save supplier PDFs or photos in a Drive folder, have a script copy each into Google Docs, and read the text from the Doc. Google's developer page says Drive uses text recognition (OCR) when converting an **image** to a Doc. Its help page says PDFs and photos can be converted by hand, with a 2 MB limit and text at least 10 pixels high. I could **not** confirm that the same API route works on PDFs, so test with a few of your own PDFs first. A script would then look for the amount and due date. Anything it cannot find clearly gets the "Check" mark, and you confirm it by hand.

## How it was tested

- `npm test` runs 148 Node tests, including a scan that no message starts with "Fix:" or "Problem:", and a scan of this README for banned words (including a palette-only check, a no-demo-wording check and a logo check): money rounding, VAT (half-penny cases, zero and reduced rates, bad rates), invoice numbering (1,000 in a row, lost counter, new year, gaps and repeats), dates (leap days, UK clock changes, bad dates, UK order), the checks and their "Fix:" messages, the 13-day balance (hand-worked cases, overdue, paid, below zero, bad items, random sums), payments (part payments, overpayment refused), ageing bands and their edges, VAT return and sales-by sums, and every price list import check.
- Apps Script code runs against **mocks** of Sheets, Lock, Drive and Gmail. It has **never been run in a real Google account**. The Gmail draft step is mock-tested only. Sheet formulas are checked as text only.
- Access tests: each role sees only its own tabs, a blocked page opened by web address is refused, a removed person is locked out, a role change works on the next click, and every Apps Script entry point refuses the wrong role.
- Life cycle tests: statuses, credit notes (reason and amount checks), review, lock and adjustments, on both the page and the Apps Script mocks.
- Report period tests: this and last month, quarter and year; January and leap years; Custom with bad dates; VAT quarters; the As at date; and every weekday shown matches the calendar.
- An overflow test opens every tab, sub-tab and state at 1280, 1024 and 390 pixels wide and fails on text that spills out of its box, anything sticking out of a card or table, a table that scrolls sideways, or a figure shown in the heading font.
- `npm run pagecheck` clicks every path in the page with Chromium (its checks and screenshots are listed when it runs) and watches the console. It also measures the gaps in the browser: space above every section heading (40px desktop, 32px phone), below it (12px), label to field (8px) and between stacked fields (24px) must all be equal. No errors at desktop or phone width. Tables use fixed, standard column widths and stack as cards on phones.

## Chasing, payments and a few small rules

- A reminder draft does not count as chased. "Chased" is set only by **Mark chase as sent**, which records the date and the person. Aged debtors says "chased in the last 7 days". Logging a call uses the same button.
- Record payment opens prefilled with what is still owed. **Pay in full** puts that amount back after a part payment is typed.
- Any heading that contains a figure is set wholly in Open Sans bold, as the portal does, so digits never sit inside Cormorant words.
- In the month-end pack the VAT line says "December only" and points to the VAT return tab, because the VAT return covers the whole quarter.

## What could go wrong, and how it is handled

- **Two people issue at once.** A script lock makes one wait. If it waits 30 seconds it stops, and no number is used.
- **A save fails half way.** The counter only moves after the rows are written. The next number also looks at the log, so a number is never reused.
- **Someone deletes a log row.** "Check invoice numbers" lists gaps and repeats. It looks between the lowest and highest number only.
- **Customer with no country set, product not on the list, no quantity, zero price, odd date.** Refused, with one plain sentence that says what to do. No number is used.
- **Reader unsure about a supplier bill.** Shown with a Check sentence. It is still counted, so you do not under-plan.
- **Overdue items.** Listed apart and left out of the running balance, as nobody knows the pay day.
- **Typo in the opening balance.** The table waits and the message says what to enter.
- **Rounding.** Money is held in pence. VAT is rounded half up on each line, then added.
- **HTML to PDF may look different from the preview.** Try one invoice first (not verified in Google's docs).

## Handover guide (one page)

1. **Setup** is the five steps above. Allow about 30 minutes.
2. **Change VAT rates or prices:** edit the Product list tab. Rates are in the "VAT rate %" column.
3. **Add a customer:** new row on Customers and suppliers, Type "Client". Fill in the payment terms ("30 days") and the country. Without a country you cannot invoice them.
4. **Issue an invoice:** fill the form, Check, Issue. Never type invoice numbers by hand.
5. **Tidy up:** do not delete rows in the Invoice register. If one must go, note why.
6. **New year:** numbers restart at 0001 on the first invoice dated in the new year.
7. **Cash flow:** update B1 each morning. Tick items paid.
8. **If something fails:** read the message. Each message is one plain sentence that says what to do. If the lock message appears, wait a minute.
9. **Limits to know:** one currency (£), up to 15 lines per invoice, invoice date within the last 30 days and not in the future.
10. **Export invoices** show no VAT here as an example rule. Check the real rules for your own sales with your accountant.


## Standards kept from earlier rounds

- **Roles in one sentence.** Owner: Approves work, sets the rules and runs the reports. Accounts clerk: Writes quotes, takes orders and raises invoices. Accountant: Reviews figures and locks the month. Accounts clerk and Accountant: Does the clerk's work and reviews the figures.
- **Collapsed status sections show their count**, for example "Overdue (3)". Tabs, sub-tabs and the History log toggle have no count.
- **Filters at the top.** From and To dates, the product search and category, and the Aged debtors date sit at the top of the screen, above the tiles and summary box.
- **Table headers.** Every table header row is a navy (#111D36) bar with white bold text, square inside the rounded table border.
- **Status pills.** One width (176px) on every list, text centred, in their own column with a fixed left edge. The pill word matches its section and tile.
- **One layout everywhere.** Page title, then the period (From and To), then the summary box, then tiles, then the status sections. Gaps: 24px between the tile row and the summary box, 32px from the summary box to the list, 12px between rows. The label sits inside the tile. A phone uses the same order.
- **Rows.** One collapsed row per record with the number first. Opening a row shows the details, the actions for that record and its History log. One edit panel is open at a time.
- **Words.** "Select a ..." for every pick (never "Choose"). British spelling, dates as 14 Dec 2026, money as £1,234.50. Every error is one plain sentence that says what to do. No button is greyed out without a reason beside it.
- **Searchable lists.** Customer, product and supplier pickers are one searchable select: type to filter, arrow keys and Enter to pick, the product description includes the colour ("Gift box with lid, small, White").
- **Periods.** Every report has always-visible From and To dates, quick picks that fill both, and the message "The To date must be on or after the From date." Cash flow takes From and To with forward quick picks (Next 2 weeks, Next 4 weeks, Next 13 weeks), and Aged debtors keeps its single "As at" date.
- **Sales analysis.** A By customer or By product switch. The summary line follows the view.
- **Toasts.** Every save confirmation names the record and its number, for example "Order ORD-2026-0012 created".
- **Colour.** Tab focus keeps a white inner ring in addition to the gold outer ring. The spec asked for gold only; the white ring is kept because it keeps the focus visible on the navy bar.

## Tests

- `npm test`: Node tests on the shared logic and the Apps Script code (mocks only), including document numbers, the no-gaps sequence check, orders, delivery notes, invoice from delivery note and the seed chain.
- `npm run pagecheck`: `tests/page_check.py` clicks the main paths, runs the overflow audit at 1280, 1024 and 390.
- `npm run walk`: `tests/walk_check.py` walks one month as real users at 1280 with a mouse and at 390 with touch: quote, order, delivery note, invoice, owner send-back, resubmit, approve, sent, payments, chase, credit notes, void, withdraw, VAT quick picks and period error, month lock.
- `npm run chain`: `tests/chain_check.py` checks the chain screens, numbers, links both ways, cancel flows, credit notes, payments, roles and the phone layout.
- `npm run tiles`: `tests/tiles_check.py` measures the gaps on every tile page for each role at 1280 and 390: label inside the tile, 24px from tiles to summary box, 32px from summary to list, 12px between rows.
- `npm run pills`: `tests/pills_check.py` checks that status pills in every list share one width and one left edge, with extra pills in a second fixed column.
- `npm run period`: `tests/period_check.py` changes From and To on Sales analysis, VAT and the pack and checks the figures change, and that a period that has ended carries no live warnings.
- `npm run handoff`: `tests/handoff_check.py` follows each hand-off between roles: a credit note from the clerk to the owner and back (request changes, resubmit, approve), a large invoice the same way ending in Mark as sent, and the month-end pack from the accountant (request changes, owner resubmits, accountant closes the month) to the owner seeing it locked. Each step checks the note and the buttons the next person sees.
- `npm run crawl`: `tests/crawl_check.py` clicks every visible button, link, tab and summary on every screen for each role at 1280, each on a fresh page, and fails on any that does nothing visible. It found the first tile on a list page (for example Products) did nothing when no filter was set. It now scrolls to the list and moves focus there. It is slow, so run it by role: `python3 -I tests/crawl_check.py owner quotes,orders`.
- `npm run kpi`, `npm run patterns`: KPI tiles and edit panels.
- The shared InterNova rules check (run with `tests/app_map.json`) crawls every role, tab, row and form at 1280 and 390. This build carries the `data-ic` markup it reads. There is no separate rules check in this folder.
- `npm run check` runs all of them.
