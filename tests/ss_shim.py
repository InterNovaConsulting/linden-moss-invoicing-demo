# Test helper: the Client and Product code fields are searchable selects, not native controls.
# These wrappers let the older steps keep calling select_option / fill on them.
import re
from playwright.sync_api import Page

_fill, _select = Page.fill, Page.select_option

def _fill_raw(page, sel, text): _fill(page, sel, text)


def _ss_pick(self, sel, text=None, nth=0):
    self.click(sel)
    if text is not None:
        _fill(self, sel, text)
    li = self.locator(sel + '-list li[role=option]')
    self.wait_for_timeout(30)
    if li.count():
        li.nth(nth).click()
    else:
        self.keyboard.press('Tab')


def _fill_patched(self, selector, value, **kw):
    if re.fullmatch(r'#(sku\d+|qs\d+|os\d+|qc|oc|iClient|bSup)', selector or ''):
        if value == '':
            self.click(selector); _fill(self, selector, ''); self.keyboard.press('Tab'); return
        return _ss_pick(self, selector, value)
    if re.fullmatch(r'#pr\d+', selector or ''):
        return
    if re.fullmatch(r'#(\w+From|\w+To|ageAt|cDate|bDate|bDue|pDate|ef-start|today|dnDate)', selector or ''):
        r = _fill(self, selector, value, **kw); self.dispatch_event(selector, 'change'); return r
    return _fill(self, selector, value, **kw)


def _select_patched(self, selector, *a, **kw):
    if selector == '#ef-country' and a:
        return _ss_pick(self, selector, a[0]) if a[0] else (self.click(selector), _fill(self, selector, ''), self.keyboard.press('Tab'))
    if selector == '#mPack' and a and re.fullmatch(r'\d{4}-\d{2}', str(a[0])):
        return _fill_patched(self, '#packFrom', a[0] + '-01')
    if selector in ('#iClient', '#qc', '#oc', '#bSup'):
        if 'label' in kw:
            return _ss_pick(self, selector, kw['label'])
        if 'index' in kw:
            self.click(selector); self.locator(selector + '-list li[role=option]').nth(max(0, kw['index'] - 1)).click(); return
        if 'value' in kw:
            return _ss_pick(self, selector, kw['value'])
    return _select(self, selector, *a, **kw)


Page.fill = _fill_patched
Page.select_option = _select_patched
