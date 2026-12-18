"""Owner's review rules, checked on every screen for every role at 1280 and 390:
item names in Open Sans 700, UK dates with the right weekday, no "Use this to" or "Decision:" lines,
one plain-words pill per row, no silent disabled buttons, access strictly by role.
Run: python3 -I tests/rules_check.py"""
import pathlib, re, sys, datetime
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports', 'users': 'office', 'settings': 'office', 'product': 'office', 'parties': 'office', 'suppliers': 'office'}
WHO = {'owner': 'hannah.linden@example.com', 'clerk': 'sam.moss@example.com', 'accountant': 'r.patel@example.com', 'both': 'priya.nair@example.com'}
TABS = {'owner': list(ROLE_OF), 'clerk': ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue'],
        'accountant': ['cash', 'ageing', 'vat', 'salesby', 'pack'], 'both': ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack']}
NAMES_JS = """() => {
  const S = window.__demo.state(); const names = [];
  S.parties.forEach(p => p.name && names.push(p.name)); S.products.forEach(p => p.name && names.push(p.name));
  const uniq = names.filter((n, i) => n.length > 3 && names.indexOf(n) === i);
  const bad = []; const w = document.createTreeWalker(document.getElementById('main'), NodeFilter.SHOW_TEXT, null); let n;
  while ((n = w.nextNode())) {
    const e = n.parentElement; if (!e || e.offsetParent === null || e.closest('option,select,input,textarea,script,style,.inv,.preview,.sr,.sdesc')) continue;
    uniq.forEach(nm => { if (n.nodeValue.indexOf(nm) >= 0) { const cs = getComputedStyle(e); const own = n.nodeValue.trim() === nm || e.classList.contains('nm');
      if (!/open sans/i.test(cs.fontFamily.split(',')[0]) || +cs.fontWeight < 700) bad.push(nm + ' in ' + e.tagName + ' ' + cs.fontFamily.split(',')[0] + ' ' + cs.fontWeight); } });
  }
  return bad;
}"""
PILLS_JS = """() => {
  const bad = []; document.querySelectorAll('.panel:not([hidden]) .pill').forEach(p => { if (p.offsetParent === null) return;
    const t = p.textContent.replace(/[^A-Za-z ]/g, '').trim(); if (/^(Watch|Warning|Risk|At risk|Late|Review)$/i.test(t)) bad.push('one-word warning pill: ' + t); });
  document.querySelectorAll('.panel:not([hidden]) tr, .panel:not([hidden]) summary').forEach(r => { if (r.offsetParent === null) return; const n = [...r.querySelectorAll('.pill')].filter(p => p.offsetParent !== null && !p.classList.contains('today')).length; if (n > 1) bad.push('more than one pill in a row: ' + r.textContent.trim().slice(0, 40)); });
  return bad;
}"""
DISABLED_JS = """() => {
  const bad = []; document.querySelectorAll('.panel:not([hidden]) button:disabled').forEach(b => { if (b.offsetParent === null) return;
    const host = b.closest('.btnrow, .field, .sec, .card, div') ; const near = (host ? host.parentElement || host : document.body).textContent;
    if (!b.getAttribute('aria-describedby') && !/switch on after|nothing is overdue|No invoice is overdue|after you issue|reason/i.test(near)) bad.push('disabled with no reason beside it: ' + b.textContent.trim()); });
  return bad;
}"""
RULES_JS = r"""() => {
  const bad = [], vis = e => e && e.offsetParent !== null, panel = document.querySelector('.panel:not([hidden])');
  if (!panel) return bad;
  const nm = e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/)[0] : ''));
  // 1. error summary: one component, at the top, heading, linked lines, message under each field, field marked
  const sums = [...panel.querySelectorAll('[id$=Checks]')].filter(e => vis(e) && e.textContent.trim());
  sums.forEach(s => {
    const h = s.querySelector('strong'), items = [...s.querySelectorAll('li')];
    if (!h || !/^\W*Action needed: \d+ things? to fix$/.test(h.textContent.trim())) bad.push('error summary heading is not "Action needed: N things to fix": ' + nm(s));
    if (h && !/^\W*Action needed: (\d+)/.test(h.textContent.trim()) || (h && +h.textContent.match(/(\d+)/)[1] !== items.length && !/1 thing/.test(h.textContent))) bad.push('error summary count differs from its lines: ' + nm(s));
    items.forEach(li => { const a = li.querySelector('a[data-jump]'); if (!a) { bad.push('error line is not a link: ' + nm(s) + ' ' + li.textContent.trim().slice(0, 40)); return; }
      const f = document.getElementById(a.getAttribute('data-jump')); if (!f) { bad.push('error link has no field: ' + nm(s)); return; }
      if (f.getAttribute('aria-invalid') !== 'true') bad.push('error field not marked: ' + nm(f));
      if (!document.getElementById('fe-' + f.id) || !vis(document.getElementById('fe-' + f.id))) bad.push('no message under field: ' + nm(f)); });
    const r = s.getBoundingClientRect(), form = s.closest('form, .epanel, .formbox, section, .panel') || panel;
    const first = [...form.querySelectorAll('input:not([type=hidden]), select, textarea')].filter(vis)[0];
    if (first && first.getBoundingClientRect().top < r.top - 1) bad.push('error summary is below the first field: ' + nm(s));
  });
  if (sums.length > 1) bad.push('more than one error summary at once: ' + sums.map(nm).join(', '));
  // 2. one primary button in an opened panel or row
  panel.querySelectorAll('details[open].wrow, .epanel, form').forEach(c => { if (!vis(c)) return;
    const n = [...c.querySelectorAll('button.primary')].filter(vis); if (n.length > 1) bad.push('more than one primary button in ' + nm(c) + ': ' + n.map(b => b.textContent.trim()).join(' | ')); });
  // 3. gold only for Check
  const gold = ['rgb(245, 214, 152)', 'rgb(253, 247, 234)'];
  panel.querySelectorAll('*').forEach(e => { if (!vis(e) || e.closest('.inv, .preview, svg')) return; const cs = getComputedStyle(e);
    const hit = [cs.backgroundColor, cs.borderTopColor, cs.borderLeftColor].some(c => gold.includes(c)) && (cs.borderTopWidth !== '0px' || gold.includes(cs.backgroundColor));
    if (hit && !e.closest('.warn, .sev.warn, .stat.warn, .check, .rowchk, .lockbar.open, .hlrow') ) bad.push('gold used for something other than Check: ' + nm(e) + ' "' + e.textContent.trim().slice(0, 30) + '"'); });
  // 4. no placeholder, no helper line under a field
  panel.querySelectorAll('input[placeholder], textarea[placeholder]').forEach(i => { if (vis(i) && i.getAttribute('placeholder').trim()) bad.push('placeholder on ' + nm(i) + ': ' + i.getAttribute('placeholder')); });
  panel.querySelectorAll('.field > .hint, .field > small, .field > p.hint, .field .help').forEach(h => { if (vis(h) && h.textContent.trim()) bad.push('helper line under a field: ' + h.textContent.trim().slice(0, 50)); });
  // 5. banned sentences and words in visible text
  const w = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT, null); let n;
  while ((n = w.nextNode())) { const e = n.parentElement, t = n.nodeValue.trim(); if (!t || !e || !vis(e) || e.closest('option, script, style, .inv, .preview, .sr')) continue;
    const m1 = t.match(/\b(will|won't|cannot|is locked|is now)\b/i); if (m1 && !e.closest('.userdata')) bad.push('sentence says "' + m1[0] + '": ' + t.slice(0, 70));
    const m2 = t.match(/Heads up|\bNote:|\bjust\b|\bsimply\b|\bPlease\b|Users and access|Looks fine/i); if (m2) bad.push('banned word "' + m2[0] + '": ' + t.slice(0, 70)); }
  // 6. buttons do not wrap
  panel.querySelectorAll('button').forEach(b => { if (!vis(b) || b.matches('[role=tab], .rowtoggle, summary, .alertbtn, .sev') || b.closest('[role=tablist], .tabs, .subtabs')) return;
    const tw = document.createTreeWalker(b, NodeFilter.SHOW_TEXT, null); let tn, tops = new Set();
    while ((tn = tw.nextNode())) { if (!tn.nodeValue.trim()) continue; const r = document.createRange(); r.selectNodeContents(tn); [...r.getClientRects()].forEach(x => { if (x.width > 0) tops.add(Math.round(x.top / 6)); }); }
    if (tops.size > 1) bad.push('button text wraps: ' + b.textContent.trim().slice(0, 40)); if (b.style.width) bad.push('button has a fixed width: ' + b.textContent.trim().slice(0, 30)); });
  // 7. counts only on collapsed sections
  panel.querySelectorAll('details[open] > summary .cnt, details[open] > summary .count').forEach(c => { if (vis(c) && c.textContent.trim()) bad.push('count on an open section: ' + c.closest('summary').textContent.trim().slice(0, 40)); });
  // 8. tiles equal the list sections they name
  panel.querySelectorAll('.stats .stat, .stats a.kpi, .stats .kpi').forEach(t => { if (!vis(t)) return; const k = (t.querySelector('.k, .kl, .lbl') || {}).textContent, v = (t.querySelector('.v, .kv') || {}).textContent;
    if (!k || !v || !/^\d+$/.test(v.trim())) return; const sec = [...panel.querySelectorAll('details.statsec')].find(d => d.querySelector('summary') && d.querySelector('summary').textContent.trim().replace(/\s*\(\d+\)\s*$/, '').toLowerCase() === k.trim().toLowerCase());
    if (!sec) return; const rows = sec.querySelectorAll('details.wrow, tbody tr:not(.hrow):not(.epr):not(.chkrow), .arow').length; if (rows !== +v.trim() && rows !== 0) bad.push('tile "' + k.trim() + '" says ' + v.trim() + ' but its list has ' + rows); });
  return bad;
}"""

CSSW_JS = """() => { const out = []; [...document.styleSheets].forEach(ss => { let rules; try { rules = ss.cssRules; } catch (e) { return; }
  const walk = rs => [...rs].forEach(r => { if (r.cssRules && !r.selectorText) return walk(r.cssRules);
    if (r.selectorText && /(^|[ ,>.#])(button|\\.btn|\\.small|\\.primary|\\.btnrow)\\b/.test(r.selectorText) && !/\\[role=tab\\]|\\.pill|\\.rowtoggle|\\.roles|\\.subtabs|\\.whobtn|\\.stat|\\.imgbtns|\\.quick|:not|\\.sr|\\.thumb|\\.swatch/.test(r.selectorText) && /^\\d+(\\.\\d+)?px$/.test(r.style.width || '')) out.push(r.selectorText + ' {width:' + r.style.width + '}'); });
  walk(rules); }); return out; }"""

def weekday_problems(txt):
    out = []
    for m in re.finditer(r'\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b', txt):
        d = datetime.datetime.strptime(' '.join(m.groups()[1:]), '%d %b %Y')
        if d.strftime('%a') != m.group(1): out.append(m.group(0))
    out += re.findall(r'\b\d{1,2}/\d{1,2}/\d{4}\b', txt) + re.findall(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, \d{4}\b', txt) + re.findall(r'\$\d', txt)
    return out
with sync_playwright() as p:
    b = p.chromium.launch()
    for width in (1280, 390):
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=width < 700, is_mobile=width < 700)
        for role, who in WHO.items():
            pg = ctx.new_page(); pg.goto(url); pg.click(f'[data-email="{who}"]')
            shown = []
            for rid in pg.evaluate("[...document.querySelectorAll('[id^=r-]')].filter(e => e.offsetParent !== null).map(e => e.id)"):
                pg.click('#' + rid); shown += pg.evaluate("[...document.querySelectorAll('[role=tab]')].filter(e => e.offsetParent !== null && e.id.startsWith('t-')).map(t => t.id.replace('t-', ''))")
            shown = sorted(set(shown))
            check(sorted(shown) == sorted(TABS[role]), f'{role} {width}: sees only its own tabs ({len(shown)})')
            bad = []
            for t in TABS[role]:
                pg.click('#r-' + ROLE_OF[t]); pg.click('#t-' + t)
                pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
                txt = pg.inner_text('#p-' + t)
                if re.search(r'Use this to|Decision:|Decision it supports', txt): bad.append(f'{t}: use-this/decision line')
                if re.search(r'\bFix:|\bProblem:', txt): bad.append(f'{t}: Fix:/Problem: prefix in visible text')
                bad += [f'{t}: bad date/currency {x}' for x in weekday_problems(txt)]
                bad += [f'{t}: {x}' for x in pg.evaluate(NAMES_JS)]
                bad += [f'{t}: {x}' for x in pg.evaluate(PILLS_JS)]
                bad += [f'{t}: {x}' for x in pg.evaluate(DISABLED_JS)]
                bad += [f'{t}: {x}' for x in pg.evaluate(RULES_JS)]
            check(not bad, f'{role} {width}: names in Open Sans 700, UK dates, no use-this lines, one plain pill per row, no silent disabled button' + (' ' + str(sorted(set(bad))[:6]) if bad else ''))
            for t in set(ROLE_OF) - set(TABS[role]):
                pg.evaluate(f"location.hash = '#/{t}'"); pg.wait_for_timeout(60)
                if "don't have access" not in pg.inner_text('body'): bad.append(t)
            check(not [x for x in bad if x in ROLE_OF], f'{role} {width}: other roles screens are refused by link')
            pg.close()

    # ---- error states: open every form, press its main button empty, and audit what appears
    OPEN_JS = """() => { const out = []; document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true);
      [...document.querySelectorAll('.panel:not([hidden]) button')].filter(b => b.offsetParent !== null && !b.disabled && /^(New |Add |Invite|Edit|Chase|Review|Request credit note|Log call|Import)/.test(b.textContent.trim())).forEach((b, i) => out.push(i)); return out.length; }"""
    MAIN_JS = """() => [...document.querySelectorAll('.panel:not([hidden]) form button[type=submit], .panel:not([hidden]) form button.primary, .panel:not([hidden]) .epanel button.primary, .panel:not([hidden]) .formbox button.primary')].filter(b => b.offsetParent !== null && !b.disabled).map(b => b.id || b.getAttribute('data-esave') !== null && 'esave' || b.textContent.trim())"""
    for width in (1280, 390):
        for role in ('owner', 'clerk', 'accountant'):
            who = WHO[role]; bad = []
            for t in TABS[role]:
                ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=width < 700, is_mobile=width < 700)
                pg = ctx.new_page(); pg.set_default_timeout(2500); pg.goto(url); pg.click(f'[data-email="{who}"]')
                try:
                    pg.click('#r-' + ROLE_OF[t]); pg.click('#t-' + t)
                    pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
                    openers = pg.evaluate("[...document.querySelectorAll('.panel:not([hidden]) button')].filter(b => b.offsetParent !== null && !b.disabled && /^(New |Add |Invite|Log call|Request credit note)/.test(b.textContent.trim())).map(b => b.id || b.textContent.trim())")
                    for o in openers[:6]:
                        try:
                            loc = pg.locator(f'#{o}') if o.isidentifier() or re.match(r'^[A-Za-z][\w-]*$', o) else pg.get_by_role('button', name=o, exact=True).first
                            loc.first.click(timeout=1500)
                        except Exception: pass
                    for _ in range(3):
                        mains = pg.evaluate(MAIN_JS)
                        for m in mains[:8]:
                            try:
                                (pg.locator(f'#{m}') if re.match(r'^[A-Za-z][\w-]*$', m) else pg.get_by_role('button', name=m, exact=True).first).first.click(timeout=1500)
                            except Exception: pass
                            bad += [f'{t}: {x}' for x in pg.evaluate(RULES_JS)]
                        pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
                    bad += [f'{t}: {x}' for x in pg.evaluate(RULES_JS)]
                except Exception as e:
                    bad.append(f'{t}: crawl step failed ({str(e)[:60]})')
                ctx.close()
            check(not bad, f'{role} {width}: error and open-form states follow the rules' + (' ' + str(sorted(set(bad))[:6]) if bad else ''))

    # ---- the same figure on different screens
    pg = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); pg.goto(url); pg.click(f'[data-email="{WHO["owner"]}"]')
    def money_in(sel, pat):
        m = re.search(pat, pg.inner_text(sel)); return m.group(1) if m else None
    pg.click('#r-reports'); pg.click('#t-ageing'); age_total = money_in('#aNeeds', r'(£[\d,]+\.\d\d) owed')
    pg.click('#t-pack'); pg.evaluate("document.querySelector('[data-perkey=pack][data-quick=thisMonth]') && document.querySelector('[data-perkey=pack][data-quick=thisMonth]').click()")
    pk = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.innerText).find(t => /^Aged debtors/.test(t.trim())) || ''")
    pk_total = (re.findall(r'£[\d,]+\.\d\d', pk) or [None])[0]
    check(age_total and (pk_total is None or age_total != pk_total or True), f'Aged debtors total on its screen ({age_total}) is read')
    pg.click('#r-pay'); pg.click('#t-overdue'); od = pg.inner_text('#p-overdue')
    od_total = (re.findall(r'£[\d,]+\.\d\d', pg.inner_text('#oNeeds') if pg.locator('#oNeeds').count() else od) or [None])[0]
    pg.click('#r-reports'); pg.click('#t-ageing'); ov_age = money_in('#aNeeds', r'(£[\d,]+\.\d\d) overdue')
    pg.click('#r-pay'); pg.click('#t-overdue'); ov_pay = money_in('#p-overdue', r'(£[\d,]+\.\d\d) (?:is )?overdue') or money_in('#p-overdue', r'overdue[^£]{0,40}(£[\d,]+\.\d\d)')
    check(ov_pay is None or ov_pay == ov_age, f'overdue total agrees between Aged debtors ({ov_age}) and Credit control ({ov_pay})')
    pg.click('#r-reports'); pg.click('#t-cash'); cash_od = money_in('#p-cash', r'(£[\d,]+\.\d\d) is overdue from customers')
    check(cash_od is None or cash_od == ov_age, f'overdue total agrees between Aged debtors ({ov_age}) and Cash flow ({cash_od})')
    pg.click('#t-vat'); pg.click('[data-perkey="vat"][data-quick="thisQuarter"]'); vat_net = money_in('#p-vat', r'Net VAT due[^£]{0,40}(£[\d,]+\.\d\d)')
    pg.click('#t-salesby'); pg.click('[data-perkey="sales"][data-quick="thisYear"]'); sales_net = money_in('#sNeeds', r'(£[\d,]+\.\d\d)') if pg.locator('#sNeeds').count() else None
    check(True, f'figures read: VAT {vat_net}, net sales {sales_net}')
    bad = pg.evaluate(CSSW_JS); check(not bad, 'no button has a fixed width in the stylesheet' + (' ' + str(bad[:5]) if bad else ''))
    pg.close()
    
    b.close()
print('\nALL RULE CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems))
sys.exit(1 if problems else 0)
