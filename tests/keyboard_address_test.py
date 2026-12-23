from harness import new_page, serve_repo, goto_tab

# Keyboard and screen readers, the address of the open page, month calendar on a phone.
shown = lambda p, i: p.evaluate("i => document.getElementById(i).style.display === 'flex'", i)
focus = lambda p: p.evaluate("document.activeElement.id")
SIGN_IN = "window.__authListeners[0]({ uid:'a', email:'a@a.com', displayName:'Admin' })"
SEED = """async () => {
  localStorage.setItem('pm-sale-login-ts', String(Date.now()));
  await db.collection('pm_users').doc('a').set({ email:'a@a.com', name:'Admin', role:'admin', status:'approved' });
  await db.collection('pm_warehouse').doc('w1').set({ part:'P1', brand:'B', type:'T', name:'N', quantity:5, serials:[], createdBy:'a' });
  await db.collection('pm_projects').doc('p1').set({ jobType:'project', docNo:'PJ20260301-001', name:'งานหนึ่ง', startDate:'2026-03-01', endDate:'2026-06-30', createdBy:'a', items:[] });
  const k = (id, open, due, name) => db.collection('pm_cases').doc(id).set({ docNo:'CS-' + id, name, customerName:'ลูกค้า', status:'doing', openDate:open, dueDate:due, assigneeUid:'a', assigneeName:'Admin', createdBy:'a', createdAt: open + 'T02:00:00.000Z', detail:'x' });
  await k('k1', '2026-03-02', '2026-03-11', 'เคสหนึ่ง'); await k('k2', '2026-03-16', '2026-03-25', 'เคสสอง');
  for (let i = 0; i < 5; i++) await db.collection('pm_appointments').doc('ap' + i).set({ title:'นัด ' + i, date:'2026-03-16', time:'1' + i + ':00', mode:'visit', customerName:'ลูกค้า', createdBy:'a' });
}"""
def start(p, url):
    p.goto(url); p.wait_for_timeout(400); p.evaluate("window.todayStr = () => '2026-03-16'"); p.evaluate(SEED); p.evaluate(SIGN_IN); p.wait_for_timeout(700)

with serve_repo() as base, new_page(viewport={"width": 1400, "height": 900}) as (page, errors):
    start(page, f"{base}/index.html")
    hash_ = lambda: page.evaluate("location.hash")
    back = lambda: (page.evaluate("history.back()"), page.wait_for_timeout(150))
    tab = lambda: page.evaluate("currentTab")

    # ---- windows ----
    goto_tab(page, 'cases'); page.focus('#casesCreateBtn'); page.keyboard.press('Enter'); page.wait_for_timeout(100)
    d = page.evaluate("(() => { const b = document.querySelector('#caseModal > [role=dialog]'); return [document.activeElement === b, b.getAttribute('aria-modal'), document.getElementById(b.getAttribute('aria-labelledby')).textContent.trim().length > 0]; })()")
    assert d == [True, 'true', True], d
    for key in ('Tab', 'Shift+Tab'):
        for _ in range(40):
            page.keyboard.press(key); assert page.evaluate("!!document.activeElement.closest('#caseModal')"), key
    page.keyboard.press('Escape'); page.wait_for_timeout(60); assert not shown(page, 'caseModal') and focus(page) == 'casesCreateBtn', "focus goes back"
    assert page.evaluate("[...document.querySelectorAll('.modal-overlay')].filter(m => !m.querySelector(':scope > [role=dialog][aria-labelledby]')).map(m => m.id)") == []
    bad = page.evaluate("[...document.querySelectorAll('input:not([type=hidden]):not([type=file]), select, textarea')].filter(e => !e.getAttribute('aria-label') && !e.title && !(e.labels && e.labels.length)).map(e => e.id || e.outerHTML.slice(0, 80))")
    assert bad == [], bad
    assert page.evaluate("[...document.querySelectorAll('label[for]')].filter(l => !l.control).map(l => l.htmlFor)") == []

    # ---- rows, menus ----
    page.locator('#casesBody tr[tabindex]').first.focus(); page.keyboard.press('Enter'); page.wait_for_timeout(150); assert shown(page, 'caseViewModal'), "Enter opens a row"
    page.keyboard.press('Escape'); page.wait_for_timeout(60); assert page.evaluate("document.activeElement.tagName") == 'TR'
    page.keyboard.press('Space'); page.wait_for_timeout(150); assert shown(page, 'caseViewModal'), "so does Space"; page.keyboard.press('Escape')
    g = page.locator('.nav-item[data-group]').first; assert g.get_attribute('aria-expanded') == 'false'
    g.focus(); page.keyboard.press('Enter'); page.wait_for_timeout(100)
    assert g.get_attribute('aria-expanded') == 'true' and page.evaluate("!!document.activeElement.closest('#navGroupPopover')")
    page.keyboard.press('Escape'); assert g.get_attribute('aria-expanded') == 'false' and g.evaluate("e => e === document.activeElement")
    page.keyboard.press('Enter'); page.wait_for_timeout(100); page.keyboard.press('Enter'); page.wait_for_timeout(100); assert focus(page) == 'pageTitle', "on to the new page"
    assert page.evaluate("document.querySelectorAll('.nav-item[aria-current=page]').length") <= 1
    page.focus('#skipLink'); page.keyboard.press('Enter'); assert focus(page) == 'pageTitle'

    # ---- address ----
    goto_tab(page, 'warehouse'); goto_tab(page, 'cases'); assert hash_() == '#cases'
    back(); assert tab() == 'warehouse' and hash_() == '#warehouse'; page.evaluate("history.forward()"); page.wait_for_timeout(150); assert tab() == 'cases'
    page.click('#casesCreateBtn'); page.fill('#caseName', 'ค้าง'); back(); assert tab() == 'cases' and shown(page, 'caseModal') and shown(page, 'confirmModal'), "Back asks first"
    page.click('#confirmModalOkBtn'); page.click('#casesCreateBtn'); back(); assert tab() == 'cases' and not shown(page, 'caseModal'), "Back closes the window"
    back(); assert tab() == 'warehouse'
    page.evaluate("showTab('actionplan'); openActionPlan('p1')"); page.wait_for_timeout(200); assert page.evaluate("selectedPlanProjectId") == 'p1'
    back(); assert tab() == 'actionplan' and page.evaluate("selectedPlanProjectId") is None, "plan -> list of plans"
    back(); assert tab() == 'warehouse'
    page.evaluate("showTab('actionplan'); openActionPlan('p1')"); page.wait_for_timeout(150)

    def reload(p, before='', live=True):
        p.evaluate("on => on ? sessionStorage.setItem('mock-signed-in', '1') : sessionStorage.removeItem('mock-signed-in')", live); p.reload(); p.wait_for_timeout(400); p.evaluate("window.todayStr = () => '2026-03-16'"); p.evaluate(SEED)
        if before: p.evaluate(before)
        p.evaluate(SIGN_IN); p.wait_for_timeout(700)
    reload(page); assert tab() == 'actionplan' and page.evaluate("selectedPlanProjectId") == 'p1', "a refresh stays on the page"
    page.evaluate("showTab('cases')"); reload(page); assert tab() == 'cases'
    page.evaluate(SIGN_IN); page.wait_for_timeout(300)
    page.evaluate("window.__authListeners[0](null)"); page.wait_for_timeout(200); assert hash_() == ''
    page.evaluate("localStorage.setItem('pm-sale-login-ts', String(Date.now()))"); page.evaluate(SIGN_IN); page.wait_for_timeout(500); assert tab() == 'dashboard', "signing in again starts at แดชบอร์ด"
    page.evaluate("showTab('cases')"); reload(page, "justLoggedInViaForm = true"); assert tab() == 'dashboard', "a login by the form ignores the address"
    page.evaluate("showTab('cases')"); reload(page, live=False); assert tab() == 'dashboard', "a signed-out page with an old address: the login starts at แดชบอร์ด"
    for junk in ('nothing', 'constructor', 'photos'):
        page.evaluate("j => history.replaceState(null, '', '#' + j)", junk); reload(page); assert tab() == ('projects' if junk == 'photos' else 'dashboard'), junk

    page.evaluate("showTab('actionplan'); openActionPlan('p1'); showTab('cases')"); page.click('#casesCreateBtn'); back(); n = page.evaluate("history.length"); page.evaluate("showTab('cases')"); assert page.evaluate("history.length") == n, "Back with a window open leaves no double entry"
    page.evaluate("db.collection('pm_projects').doc('s1').set({ jobType:'sale', docNo:'SO1', name:'ขาย', startDate:'2026-03-01', createdBy:'a', items:[] })"); page.wait_for_timeout(200)
    page.evaluate("openPhotosPage('s1')"); page.wait_for_timeout(150); reload(page); assert tab() == 'sales', "photos of a sale reload to its own list"
    page.goto('about:blank'); page.goto(f"{base}/index.html#cases"); page.wait_for_timeout(400); page.evaluate(SEED); page.evaluate(SIGN_IN); page.wait_for_timeout(700); assert tab() == 'dashboard', "a link or bookmark is not a reload"
    page.evaluate("window.todayStr = () => '2026-03-16'")

    # ---- focus after a save redraws the list ----
    page.evaluate("showTab('cases')"); page.wait_for_timeout(150); page.locator('#casesBody tr[tabindex]').first.focus(); click = page.evaluate("document.activeElement.getAttribute('onclick')")
    page.keyboard.press('Enter'); page.wait_for_timeout(150); page.keyboard.press('Escape'); page.evaluate("renderCases()"); page.wait_for_timeout(100)
    assert page.evaluate("document.activeElement.getAttribute('onclick')") == click, "the row's new copy has the focus"
    page.evaluate("document.activeElement.blur(); renderCases()"); page.wait_for_timeout(100)

    # ---- calendar ----
    page.evaluate("calView = 'month'; calRefDate = new Date(2026, 2, 16); showTab('calendar')"); page.wait_for_timeout(200)
    assert page.locator('.cal-day-pick').count() == 0 and page.locator('button.cal-month-more').count() == 1, "desktop keeps its chips"
    page.click('.cal-month-more'); page.wait_for_timeout(150); assert page.evaluate("calView") == 'day' and page.locator('#calMain .cal-day-agenda > *').count() >= 5
    page.evaluate("calView = 'month'; renderCalendar()"); page.set_viewport_size({"width": 375, "height": 800}); page.wait_for_timeout(200)
    assert page.locator('.cal-day-pick').count() == 42, "March 2026 needs six weeks (Monday first)"; page.evaluate("calGoToDate('2026-04-01')"); assert page.locator('.cal-day-pick').count() == 35, "April five"
    page.evaluate("calGoToDate('2026-03-16')")
    day = page.locator('[data-day="2026-03-16"]'); assert day.get_attribute('aria-pressed') == 'true' and 'รายการ' in day.get_attribute('aria-label') and day.locator('.cal-dots i').count() == 4
    b = day.bounding_box(); assert b['width'] >= 44 and b['height'] >= 44, b
    assert page.locator('.cal-picked .cal-day-agenda > *').count() >= 5 and page.locator('.cal-dots .late').count() >= 1
    page.click('[data-day="2026-03-20"]'); page.wait_for_timeout(100)
    assert page.locator('.cal-picked .cal-empty').count() == 1 and page.evaluate("document.activeElement.dataset.day") == '2026-03-20' and page.evaluate("calYMD(calRefDate)") == '2026-03-20'
    page.evaluate("renderCalendar()"); assert page.evaluate("document.activeElement.dataset.day") == '2026-03-20', "new data keeps the focused day"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("getComputedStyle(document.getElementById('sidebar')).visibility") == 'hidden'; page.click('#mobileMenuBtn'); page.wait_for_timeout(350)
    assert page.evaluate("getComputedStyle(document.getElementById('sidebar')).visibility") == 'visible'; assert page.evaluate("document.getElementById('skipLink').getBoundingClientRect().bottom") <= 0, "the skip button stays out of sight in the open drawer"; page.keyboard.press('Escape'); page.wait_for_timeout(350); assert focus(page) == 'mobileMenuBtn'
    assert errors == [], errors
print("OK")
