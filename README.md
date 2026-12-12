# Invoicing and cash flow in Google Sheets

**Live demo:** https://internovaconsulting.github.io/linden-moss-invoicing-demo/


**Demo build with made-up data.** Linden and Moss Supplies is invented. So are its clients, suppliers, products, prices, VAT rates and dates. VAT rules here are examples, not advice.

## Process map (one page)

The process comes first. On a real job I would agree this map with you in writing before building anything.

| Role | Data in | Work | Information out | Control |
|---|---|---|---|---|
| **Sales** | Client, invoice date, product lines | Issue an invoice. The number is given only on Issue. Lines go in the Sales log. | VAT invoice or Export invoice, PDF in Drive, Gmail draft | Checks with a "Fix:" message before issue. No gaps or repeats in invoice numbers. Locked while issuing. |
| **Back office** | Supplier price list (CSV or paste), client details | Import a price list, then clear the Data checks. Keep Country, Payment terms and Invoice folder up to date. | Product list, client list | Approve import stays off until every check passes: repeated codes, missing VAT rate, price of zero or less, unknown category, unusual characters. |
| **Payments** | Bank statement lines: invoice, date, amount, method | Record each payment against an invoice. Part payments are fine. List what is overdue. | Amount still owed per invoice, reminder drafts | Payment checks: real invoice, real date, not in the future, not more than is owed. Reminders are drafts only. Nothing is sent. |
| **Reports** (owner and accountant) | Sales log, payments, supplier invoices, opening balance | Cash flow forecast, overdue invoices by age, VAT on sales for the month, sales by client and product, month-end pack | One decision per page, and a pack for the accountant | The month-end pack marks each item Ready or Check, with the fix. |

The client sees only what Sales sends: the invoice and any reminder, after the owner has read it.

Each report page opens with a plain-words box and the one decision it supports:
- Cash flow: can I pay what is due in the next 13 days?
- Aged receivables (0-30, 31-60, 61+ days overdue): who do I chase first?
- VAT summary: do these totals look right before they go to the accountant?
- Sales by client: where do I spend my time next month?
- Month-end pack: can the pack go, or must something be fixed first?

## What it does

An invented small trading company sells packaging and craft materials to shops. The page `docs/index.html` has four roles along the top. Each has a few calm tabs:

1. **Sales:** Issue an invoice, Sales log.
2. **Back office:** Products and prices (with Import a price list and Data checks), Clients and suppliers.
3. **Payments:** Record a payment, Overdue and reminders.
4. **Reports:** Cash flow, Aged receivables, VAT summary, Sales by client, Month-end pack.

Issuing: pick a client, add lines. Each line shows Quantity, Unit price, VAT rate and Amount excl. VAT. The invoice ends with Total excl. VAT, VAT and Total incl. VAT. UK clients get a VAT invoice. EU and other overseas clients get an Export invoice (the country list and its VAT treatment sit in one table in src/Core.gs). The number (INV-2026-0046 style) is given only when you press Issue. A styled preview can be printed to PDF.

Cash flow: the next 13 days, day by day, with a flagged lowest point, an overdue list and tick-as-paid. Ticking an invoice records a payment for what is still owed.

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
| Cash flow | Opening balance, Cash in, Cash out, Closing balance, Receivable, Payable, Overdue | Standard cash flow forecast and ledger terms. |
| Supplier invoices | Invoice no, Amount due, Due date | |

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
- `07-cashflow` and `07a-cashflow-day-by-day`: cash flow with one section open at a time.
- `09-record-payment` and `09b-part-payment`: the form filled in, then the part payment recorded.
- `10-overdue-reminders`: overdue invoices and a reminder draft.
- `11-ageing`, `12-vat-summary`, `13-sales-by`, `14-month-end-pack`: the report pages.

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
7. Payments: fill the Record a payment tab and choose "Record this payment". For late invoices choose "Make reminder drafts for overdue invoices". They are drafts. You press Send.
8. New price list: paste it into the Price list import tab, choose "Check the price list import", fix what it lists, then "Approve the price list import". Nothing is written until every check passes.
9. Month end: "Build the reports" fills the Overdue, VAT summary, Sales by and Month-end pack tabs.

## Cost

Nothing new if you stay inside Google (Sheets, Drive, Gmail, Apps Script). Google's own free or Workspace limits apply. I did not check the figures, so none are quoted.

## Reading supplier invoices (not built)

The supplier list here is seeded sample rows. No real PDF reading happens. How it could work: save supplier PDFs or photos in a Drive folder, have a script copy each into Google Docs, and read the text from the Doc. Google's developer page says Drive uses text recognition (OCR) when converting an **image** to a Doc. Its help page says PDFs and photos can be converted by hand, with a 2 MB limit and text at least 10 pixels high. I could **not** confirm that the same API route works on PDFs, so test with a few of your own PDFs first. A script would then look for the amount and due date. Anything it cannot find clearly gets the "Check" mark, and you confirm it by hand.

## How it was tested

- `npm test` runs 87 Node tests (including a palette-only check, a no-demo-wording check and a logo check): money rounding, VAT (half-penny cases, zero and reduced rates, bad rates), invoice numbering (1,000 in a row, lost counter, new year, gaps and repeats), dates (leap days, UK clock changes, bad dates, UK order), the checks and their "Fix:" messages, the 13-day balance (hand-worked cases, overdue, paid, below zero, bad items, random sums), payments (part payments, overpayment refused), ageing bands and their edges, VAT summary and sales-by sums, and every price list import check.
- Apps Script code runs against **mocks** of Sheets, Lock, Drive and Gmail. It has **never been run in a real Google account**. The Gmail draft step is mock-tested only. Sheet formulas are checked as text only.
- `npm run pagecheck` clicks every path in the page with Chromium (about 70 checks) and watches the console. It also measures the gaps in the browser: space above every section heading (40px desktop, 32px phone), below it (12px), label to field (8px) and between stacked fields (24px) must all be equal. No errors at desktop or phone width. Tables use fixed, standard column widths and stack as cards on phones.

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
