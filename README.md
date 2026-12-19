# Invoicing and cash flow for a small wholesaler

**Demo build with made-up data.** Linden and Moss Supplies is invented, and so are its customers, suppliers, products, prices, VAT rates and dates. The amounts are in pounds (£). VAT rules here are examples, not advice.

Open `docs/index.html` in any browser. It is one file and needs no sign-in or server. Nothing is sent or saved. The first screen is "Sign in" and lists four roles under the line "Demo sign-in. Real users sign in with their own account."

The footer has a small "Demo tools" link. It opens "Pretend today is", "Load a price list with errors", "Load a clean price list" and "Reset data". The demo opens on the real date, so every sample date moves with it, and no sample document or chase falls on a weekend or a UK bank holiday. Pretend today also moves the default periods on every screen. Add `?today=2026-12-14` to the address to open it on a fixed day.

## The process

The work runs in one line: Quote, Order, Delivery note, Invoice, Payment. Credit notes are asked for from an invoice. The month ends with a pack for the accountant.

| Step | Who | Screen | What happens |
|---|---|---|---|
| Quote | Clerk or owner | Sales > Quotes | "New quote", then "Mark as sent" once the quote has gone to the customer, then "Mark accepted" or "Mark declined". |
| Order | Clerk or owner | Sales > Orders | "New order", or "Turn into order" on an accepted quote. "Cancel order" before any delivery, "Cancel the rest" after a part delivery. Each asks for a reason in a confirm box with "Keep order" to back out. |
| Delivery note | Clerk or owner | Sales > Deliveries | "Create delivery note" on an order, choosing the lines and quantities. Part deliveries are fine. "Mark as delivered" records the date and who received the goods. |
| Invoice | Clerk or owner | Sales > Invoices | "Generate invoice" on a delivered delivery note. It copies the lines, quantities and discounts. There is no invoice form. "Mark as sent" follows sending the document. |
| Approval | Owner | Sales > Invoices and Credit notes | An invoice over the approval limit, and every credit note, waits for the owner. |
| Payment | Clerk or owner | Payments > Payments received | "Record payment" on the invoice. Part payments are fine, and "Pay in full" beside Amount fills in what is still owed. The list shows the invoices unpaid at the earlier of the To date and today ("Unpaid at 18 Dec 2026" for This month, "Unpaid at 30 Nov 2026" for Last month), so its overdue count and pills agree with Credit control, and the payments recorded between From and To. |
| Chasing | Clerk or owner | Payments > Credit control, Reports > Aged debtors | "Create reminder draft" (it makes the Gmail draft at once and shows its text, with "Mark chase as sent" and "Log call") or "Log call" on an overdue invoice. |
| Month end | Owner or accountant | Reports > Month-end pack | Check the eight items, then "Lock month". |

The customer sees only what Sales sends: the invoice, the quote, the delivery note and any reminder. Quotes, delivery notes, invoices and credit notes each show as a document on the page, with Print, Save PDF and Create Gmail draft. Invoices and credit notes also have Save PDF to Drive. Drafts are never sent for you.

This demo does not cover them: returns, statements, purchase orders and stock are out of scope.

## Roles

| | Owner | Accounts clerk | Accountant | Accounts clerk and Accountant |
|---|---|---|---|---|
| What the role does | Approves work, sets the rules and runs the reports. | Writes quotes, takes orders and raises invoices. | Reviews the reports and locks the month. | Writes quotes, takes orders and raises invoices, then reviews the reports and locks the month. |
| Sales, Payments, Admin lists | Yes | Yes | No | Yes |
| Reports and Month-end pack | Yes | No | Yes | Yes |
| Approve invoices and credit notes, Void invoice | Yes | No | No | No (cannot approve their own work) |
| Lock month | Yes | No | Yes | Yes |
| Add an adjustment to a locked month | Yes | No | No | No |
| Unit prices, VAT rates, Settings, Users | Yes | No | No | No |

A person can hold more than one role and gets the combined access of those roles, and nothing else. The tabs run Sales, Payments, Reports, then Admin, which is always last. A screen a role cannot open shows "You don't have access to this. Ask your admin." Where someone can see an item but not act on it, the screen says "The owner can change this."

## Documents and numbers

Numbers are type, year and four digits: QUO-2026-0001, ORD-2026-0001, DN-2026-0001, INV-2026-0001, PAY-2026-0001 and CN-2026-0001. The year is the year of the document's date. Each type and year runs 0001, 0002 and so on with no gaps, and a number is never reused. A cancelled order keeps its number. An earlier date has a lower number. A draft quote, an invoice waiting for approval and a credit note waiting for approval show "Draft" until they are final, and a declined or withdrawn one never takes a number.

| Document | Statuses (pill, tile and section use the same word) |
|---|---|
| Quote | Draft, Sent, Accepted, Declined, Expired |
| Order | Open, Part delivered, Delivered, Invoiced, Cancelled |
| Delivery note | Ready to despatch, Delivered |
| Invoice | Draft (waiting for approval, or changes requested), Generated, Sent, Overdue, Paid, Closed (credited, void or withdrawn) |
| Credit note | Waiting for approval, Changes requested, Approved, Declined, Withdrawn |

An invoice that is part paid or part credited sits under Sent, and its pill carries a "Part paid" or "Part credited" sub-line. The Sent, Draft and Closed tiles carry the same sub-lines with their counts. A draft shows "Waiting for approval" or "Changes requested" under its Draft pill, and a closed invoice shows Credited, Void or Withdrawn under its Closed pill. An invoice is Overdue once its due date has passed. The due date is the invoice date plus the payment terms, as it falls (18 Dec 2026 on 14 days is due 1 Jan 2027); only the cash flow forecast moves the expected receipt to the next working day. A Generated invoice is not counted as owed until it is marked as sent.

**Invoice and delivery date.** The invoice shows the date of issue, the Delivery date from the delivery note and the due date. A Tax point line appears only when the invoice is dated more than 14 days after delivery, because the tax point is then the delivery date (HMRC VAT Notice 700).

**Discounts.** A volume discount follows the quantity ordered, so a part delivery keeps the discount of the whole order ("Volume discount (order of 600)"). Cancelling the rest of an order keeps the ordered quantity and shows the cancelled quantity beside it; the toast reads "Remaining items cancelled: ORD-...". Seed invoices carry the same discounts as their orders.

**Approval.** The owner sets the limit in Maintain settings (£5,000 including VAT to start with). An invoice over the limit that the clerk generates is a draft until the owner approves it, and it takes its INV number only then. The row has one button, Review, which opens Approve and Request changes inside the row. Toasts name a draft by the document it came from ("Draft invoice generated for DN-2026-0014.", "Changes requested: draft invoice for DN-2026-0014."). The clerk can "Withdraw invoice" (toast "Invoice withdrawn.") or, after changes are requested, use Edit and resubmit, which opens the unit prices, the discount, the delivery date and the notes in the row. An invoice has no Decline: the owner approves it or asks for changes. "Edit and resubmit" on a credit note opens the credit note in its own row on Sales > Credit notes. The Month-end pack says what to do next: "Check: Approve or withdraw ..." while an item waits for the owner, and "Check: Edit and resubmit ..." once changes are requested, which the owner sees as "The clerk can make the changes." The invoice chain lists only the delivery notes on that invoice, and the Edit and resubmit panel shows the delivery date. Credit notes work the same way, and the owner can also Decline one ("Check: Approve, decline or request changes"). Void invoice is an owner action on a Generated invoice, with a reason; the voided invoice document shows a VOID mark and "Voided on <date>". Voiding or withdrawing releases the delivery note, so a new invoice can be generated from it.

**Credit notes.** Asked for with "Request credit note" on an invoice that is still owed. The document is a UK VAT credit note: number, date, the invoice it credits, the reason, lines with quantity, unit price, VAT rate and VAT, and the totals excluding VAT, VAT and including VAT. An approved credit note lowers what is owed, output VAT and net sales.

## Reports

Every report has From and To dates with quick picks, so each figure follows the period shown. The summary box at the top says what the page shows in plain words.

- **Cash flow.** One forecast from today. From and To dates with the quick picks Next 2 weeks, Next 4 weeks and Next 13 weeks (the default), and Show by Day, Week or Month. From cannot be before today: a From date in the past shows only its field error, with no summary and no forecast. Weeks run Monday to Sunday, and the first week can be short. Customer receipts due on a weekend or a UK bank holiday arrive on the next working day. VAT, other HMRC payments and wages are paid on the last working day before. The page shows Opening bank balance, Total receipts, Total payments, Net cash flow, Closing bank balance and a Minimum cash balance. Action needed shows when the balance goes below zero, and Check when it goes below the minimum. A period below the minimum is marked in the table in gold, and below zero in maroon, in the Day, Week and Month views alike. Under the table, "Expected receipts and payments" lists each item with its date and shows "x of y done". Only supplier bills and the VAT payment have a tick box: ticking one marks it as paid and a toast confirms it. Customer invoices offer Record payment instead, and expected sales and regular costs have no tick. The Expected list starts at the From date, lists nothing due before it, and agrees with the Day and Week tables on every date; "x of y done" counts only what it lists. A week that dips below zero is marked on its "Lowest balance in the week" line, with the day of the dip. Supplier invoices lists each bill with its status. Overdue supplier bills are shown as paid on the first working day from today. Money that has moved (a payment recorded, a bill or the VAT payment ticked as paid) is in the bank already, so it moves the opening bank balance and the closing balance stays the same. The closing balance sub-line names the last day of the period ("Thu 18 Mar 2027"); "Week ending" and "Month ending" are used only for a real week or month end. The five KPI cards share one height ("Weeks below minimum"). Sample supplier bills are never due on a weekend or a bank holiday. "Review" on a bill opens "Move payment one week", which moves the due date on to a working day, and "Mark as checked" when the bill has a scan Check; a checked bill keeps its Due pill with a "Checked by ... on ..." line. In the Day view the column is headed "Overdue supplier bills". The accountant sees the same page with no Action column.
- **Aged debtors.** An "As at" date; the summary always names it ("£12,149.44 owed as at 18 Dec 2026: ..."). The list section is "Invoices still owed (N)" with no second heading. Buckets are Current (not yet due), 1-30, 31-60, 61-90 and 90+ days overdue. The list shows overdue invoices first, then current ones under their own "Current (not yet due)" heading. Each overdue row has a Chase button that opens "Create reminder draft" and "Log call" as one full-width panel inside the row, and its chase status on a second line inside the same row or card. Credit control looks and works the same way for the clerk. A role that cannot chase (the accountant) sees no Actions column. A refused As at date stays as typed, with its message under the field.
- **VAT return.** From and To dates with the quick picks This month, Last month, This quarter, Last quarter and This year. Output VAT, Input VAT and Net VAT due (or "Net VAT to reclaim" when input VAT is higher), with the HMRC box numbers. Box 5 follows the sign: "Net VAT to reclaim (from HMRC)" with a positive figure when more VAT was paid than charged, and the Month-end pack uses the same words and figure.
- **Sales analysis.** By customer or By product, for the period.
- **Month-end pack.** Eight items, each Ready or Not ready, with a Check line that says what to do ("Check: Chase 1 invoice over 60 days overdue (£2,326.50)", "Check: Approve or withdraw the waiting credit note") and opens the place where it is done. A waiting item opens that item itself, with the screen's period set to include it. A locked month shows its final results: the tiles and each item's final status, with no live Check alerts. "Lock month" is offered from the first day of the next month. "Check: Lock November 2026" carries a detail line ("All items ready." or "1 item to check."). If an item is still Not ready, the reason is asked for ("Enter the reason for locking with 1 item to check."). A customer with no country keeps Customer details Not ready, with the same "Check: Add a country" as Maintain customers, until the month is locked. Only final INV numbers are checked for gaps: a draft waiting for approval has no number and does not affect any pack. A locked month reads, for example, "November 2026 locked on 1 Dec 2026 by R. Patel." Nothing can be dated in a locked month. Locked months are listed under the pack, and the owner can "Reopen" one with a reason; the accountant cannot. Later changes are a credit note or an adjustment, each with a reason, listed under "Changes after review".

Customer receipts are recorded only through Record payment (PAY-2026-0001, gapless). The Cash flow rows for customer invoices offer Record payment and never a tick. Only supplier bills and the VAT payment are ticked. Every success message is a toast only, Save PDF to Drive and Create Gmail draft included; toasts name what happened and end with a full stop, and the reasons stay in the row history. On a phone a section count stays beside its label, and a row's chevron centres on the row, not on its Check line.

One chase status is used everywhere: the same invoice shows "Chased 14 Dec by Sam Moss", "not chased since 3 Dec" or "never chased" on Aged debtors, Credit control and Payments received. A reminder draft does not count as chased. Only "Mark chase as sent" or "Log call" does.

The same figure shows the same value on every screen. Totals for what is owed, what is overdue, net sales and net VAT are marked in the page so the shared check can compare them.

## Admin

- **Maintain products.** Product code, Name, Unit price, VAT rate and a picture. Edit opens the row to change the picture or the master data, with Remove inside the opened row (a confirm dialog with Cancel); a product used on documents shows an Info line ("In use on 3 orders, 5 invoices.") instead of Remove. Only the owner changes a unit price or VAT rate, and each change is logged. "Import a price list" takes pasted text or a CSV file. Any problems show in one error summary at the top of the import form, and the Data checks list each check as Passed or "N to fix". The pasted list always shows in full. The preview lists the rows to be added or changed. "Approve import" stays on, and pressing it with problems open takes you to the summary.
- **Maintain customers and Maintain suppliers.** A table with the columns Name, Contact, Email, Payment terms, Country and Actions; on a phone each row is a card. Edit opens a filled panel under the row with every field, name and address included, and Remove inside it (a confirm dialog with Cancel); a customer or supplier used on documents shows an Info line instead of Remove. A customer with no country shows "Check: Add a country" (No country set, needed to charge the right VAT.), and the tiles and the summary read "Country set" and "Country missing". VAT treatment follows the country: UK customers get a VAT invoice and overseas customers get an Export invoice with no VAT.
- **Maintain users** (owner only). "What each role can do" opens at the top and lists every screen each role can open. "Add a user", at the right of the Users heading like every other Add button, asks for a name, a Google account email and one or more roles, and says "Invite sent to ...". Edit changes the roles. Remove asks for confirmation in a dialog with Cancel. "Restore access" on a removed user says "Access restored: ...". The last Owner cannot be removed.
- **Maintain settings** (owner only). Approval limit, discount rules, early payment discount, expected sales and regular costs for the forecast.

## What the screens look like

- Page title, then the period, then a one-line summary that names the period, then tiles, then status sections. Collapsed sections show their count, for example "Overdue (3)"; an open section shows no count. Tabs, sub-tabs and switches show no count.
- Tiles and sections use the same words as the status pills. Pills share one width (176px).
- Alerts use three levels: Action needed (maroon), Check (gold) and Info (blue). The heading carries the colour and the detail below is black. Each alert opens the place where it is handled. A Check headline says what to do and the line under it says why: "Check: Approve or request changes", "Check: Make the requested changes", "Check: Generate the invoice", "Check: Pay or reschedule this bill", "Check: Confirm the total against the bill", "Check: Cover the £799.20 shortfall", "Check: Chase this invoice" (Never chased). A role that cannot act sees who can ("The owner or clerk can chase this.") and no link.
- Errors appear in one summary at the top of the form they belong to (for Record payment, inside the invoice's row). A period, As at or demo date that is refused shows one message under that field only. An action that cannot be done (for example approving a draft dated in a locked month) shows one Action needed line with a link to the fix. Each line is one sentence that links to its field and starts with Enter or Select, for example "Enter a date in an open month (November 2026 is locked)." or, on an import, "Enter the unit price on line 4, like 4.50." Main buttons are never greyed out.
- Every confirm box (Cancel order, Cancel the rest, Void invoice, Withdraw invoice, Withdraw credit note, Decline, Remove, Reopen) has one button that names the action and one that backs out ("Cancel" or "Keep order").
- On a phone, tables stack as cards and product codes never break inside. The Day, Week and Month switch sits over three equal buttons.
- Wording follows UK accounting use: Customers, Sales invoices, Credit control, Payments received, Aged debtors, VAT return, Volume discount, Early payment discount, Ready to despatch.

## Real build

The demo's sign-in has no password. A real build would sign people in with their own Google accounts and keep roles in a protected Users tab. Every server call would start by looking the person up, so a removed person is locked out on their next click. The accountant's pack email is a Gmail draft only. None of this has been run in a real Google account. The Apps Script files in `src/Code.gs` are an earlier Sheet version tested against mocks of Sheets, Lock, Drive and Gmail. They are not connected to these screens.

Product pictures live in `assets/products/`, named by product code (JPEG or PNG, 2 MB or smaller). A product without a picture shows a placeholder.

## What is in the folder

- `docs/index.html`: the demo page, built from `build/page.template.html`, `build/seed.js` and `src/Core.gs`. Run `npm run build` to rebuild it.
- `src/Core.gs`: the shared rules (money, VAT, dates, numbers, checks, documents, cash flow). The page contains the same text.
- `src/Code.gs` and `src/csv/`: the Sheet version and its sample tabs.
- `tests/`: Node tests and browser checks.
- `assets/`: the logo and product pictures.

## Tests

- `npm test`: Node tests on the shared rules, the numbers and the seed data.
- `npm run check`: every test below, in order.
- `npm run pagecheck`, `walk`, `kpi`, `patterns`, `chain`, `tiles`, `pills`, `period`, `handoff`: browser checks that click through the screens as each role at 1280 and 390 pixels wide.
- `python3 -I tests/draft_check.py`: no working id such as DINV shows on any screen.
- `python3 -I tests/acceptance_check.py`: clicks through the behaviour confirmed in review rounds, from seed numbers at four dates to documents, chase status, wording and phone tables.
- `npm run crawl`: clicks every button, link and tab for each role and fails on any that does nothing.
- The shared InterNova rules check reads `tests/app_map.json` and the `data-ic` markup in the page. It lives in one place for every build and is not copied here.
