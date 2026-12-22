from harness import new_page, serve_repo, goto_tab

# Escape asks before it throws typed text away; phone layout: the list comes first, 44px targets, 16px inputs.
shown = lambda p, i: p.evaluate("i => document.getElementById(i).style.display === 'flex'", i)
with serve_repo() as base, new_page(viewport={"width": 1400, "height": 900}) as (page, errors):
    page.goto(f"{base}/index.html"); page.wait_for_timeout(400)
    page.evaluate("() => localStorage.setItem('pm-sale-login-ts', String(Date.now()))")
    page.evaluate("""async () => {
      await db.collection('pm_users').doc('a').set({ email:'a@a.com', name:'Admin', role:'admin', status:'approved' });
      await db.collection('pm_warehouse').doc('w1').set({ part:'P1', brand:'B', type:'T', name:'N', quantity:5, serials:[], createdBy:'a' });
      await db.collection('pm_projects').doc('p1').set({ jobType:'project', docNo:'PJ20260301-001', name:'งานเดิม', startDate:'2026-03-01', endDate:'2026-06-30', createdBy:'a', items:[{ rid:'r1', kind:'good', part:'P1', brand:'B', name:'N', type:'T', serials:[], qty:1 }] });
      await db.collection('pm_cases').doc('k1').set({ docNo:'CS20260301-001', name:'เคส', customerName:'ลูกค้า', status:'doing', openDate:'2026-03-01', assigneeUid:'a', assigneeName:'Admin', createdBy:'a', createdAt:'2026-03-01T02:00:00.000Z', detail:'x' });
      window.__authListeners[0]({ uid:'a', email:'a@a.com', displayName:'Admin' }); }"""); page.wait_for_timeout(800)

    esc = lambda: (page.keyboard.press('Escape'), page.wait_for_timeout(60))
    goto_tab(page, 'cases')
    page.click('#casesCreateBtn'); esc(); assert not shown(page, 'caseModal') and not shown(page, 'confirmModal'), "nothing typed: closes at once"
    page.click('#casesCreateBtn'); page.fill('#caseName', 'พิมพ์ค้าง'); esc()
    assert shown(page, 'caseModal') and shown(page, 'confirmModal') and page.inner_text('#confirmModalOkBtn') == 'ปิดโดยไม่บันทึก'
    assert page.evaluate("document.activeElement.id") == 'confirmModalCancelBtn'
    page.keyboard.press('Enter'); page.wait_for_timeout(60)
    assert shown(page, 'caseModal') and not shown(page, 'confirmModal') and page.input_value('#caseName') == 'พิมพ์ค้าง' and page.evaluate("document.activeElement.id") == 'caseName', "keep editing"
    esc(); esc(); assert shown(page, 'caseModal') and not shown(page, 'confirmModal'), "a second Escape means keep editing too"
    page.fill('#caseName', ''); esc(); assert not shown(page, 'caseModal'), "typed and removed again is not a change"
    page.click('#casesCreateBtn'); page.fill('#caseName', 'x'); esc(); page.click('#confirmModalOkBtn'); assert not shown(page, 'caseModal')
    page.click('#casesCreateBtn'); esc(); assert not shown(page, 'caseModal'), "the next form starts clean"
    page.evaluate("confirmAction('m', () => {})"); assert page.inner_text('#confirmModalOkBtn') == 'ยืนยัน' and page.inner_text('#confirmModalCancelBtn') == 'ยกเลิก'; esc()

    # the follow-up window: an unsaved note asks, a saved one doesn't
    page.evaluate("openCaseView('k1')"); page.wait_for_timeout(150); page.fill('#cvText', 'ไปดูหน้างาน'); esc(); assert shown(page, 'confirmModal'); page.click('#confirmModalCancelBtn')
    page.click('#cvSaveBtn'); page.wait_for_timeout(250); assert page.input_value('#cvText') == ''; esc(); assert not shown(page, 'caseViewModal') and not shown(page, 'confirmModal')

    # a job: removing a row counts, looking doesn't
    page.evaluate("openProjectView('p1')"); page.wait_for_timeout(200); esc(); assert not shown(page, 'projectModal') and not shown(page, 'confirmModal'), "view only"
    page.evaluate("openProjectForm('p1')"); page.wait_for_timeout(200); esc(); assert not shown(page, 'projectModal') and not shown(page, 'confirmModal')
    page.evaluate("openProjectForm('p1')"); page.wait_for_timeout(200)
    page.click('#prjItemsBody .delete-btn'); esc(); assert shown(page, 'confirmModal'), "a removed row is a change"
    page.click('#confirmModalOkBtn'); assert not shown(page, 'projectModal')

    # values set by code after a user's action, and things that are saved at once
    page.evaluate("showTab('warehouse')"); page.wait_for_timeout(150); page.click('#warehouseCreateBtn'); page.click('#whTypeAddBtn'); page.fill('#whTypeNew', 'NewType'); page.keyboard.press('Enter'); page.wait_for_timeout(300)
    page.evaluate("document.activeElement.blur()"); esc(); assert shown(page, 'confirmModal'), "a value added with + is a change"; page.click('#confirmModalOkBtn')
    page.evaluate("openModal('companyModal')"); page.evaluate("document.getElementById('cmpLogoClear').click()"); esc(); assert shown(page, 'confirmModal'), "a removed logo is a change"; page.click('#confirmModalOkBtn')
    for m, i in (('projectModal', 'prjFileInput'), ('travelPhotoModal', 'travelPhotoInput')):
        page.evaluate("([m, i]) => { openModal(m); document.getElementById(i).dispatchEvent(new Event('change', { bubbles: true })); }", [m, i]); esc(); assert not shown(page, 'confirmModal') and not shown(page, m), "uploaded at once: nothing to lose"
    goto_tab(page, 'cases'); page.click('#casesCreateBtn'); page.fill('#caseName', 'x'); esc(); page.evaluate("closeModal('caseModal')"); assert not shown(page, 'confirmModal'), "a save that finishes takes the question away"
    page.evaluate("confirmAction('m', () => {})"); page.evaluate("closeModal('caseModal')"); assert shown(page, 'confirmModal'), "another question stays"; esc()

    # ---- phone ----
    assert not page.is_visible('#tab-cases .note-toggle') and page.is_visible('#casesHelp') and not page.is_visible('#tab-cases .fold-toggle') and page.is_visible('#casesExportBtn'), "desktop is unchanged"
    page.set_viewport_size({"width": 375, "height": 800})
    top = lambda tab: page.evaluate("t => document.querySelector('#tab-' + t + ' tbody:not(#caseRequestBody) tr').getBoundingClientRect().top", tab)
    for tab, most in (('projects', 330), ('warehouse', 330), ('cases', 560)):
        page.evaluate("t => showTab(t)", tab); page.wait_for_timeout(150); y = top(tab); print(tab, 'first row at', y); assert y < most
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    note, fold = '#tab-cases .note-toggle', '#tab-cases .fold-toggle'
    assert not page.is_visible('#casesHelp') and not page.is_visible('#casesStatusFilter') and page.is_visible('#casesCreateBtn') and page.is_visible('#casesSearch')
    page.click(note); assert page.is_visible('#casesHelp') and page.get_attribute(note, 'aria-expanded') == 'true'; page.click(note); assert not page.is_visible('#casesHelp')
    page.click(fold); assert page.is_visible('#casesStatusFilter') and page.is_visible('#casesExportBtn')
    page.select_option('#casesStatusFilter', 'closed'); page.click(fold); assert '(1)' in page.inner_text(fold), "a folded filter in use still shows"
    page.click(fold); page.click('#casesClearBtn'); assert '(' not in page.inner_text(fold)
    b = page.locator('#mobileMenuBtn').bounding_box(); assert b['width'] >= 44 and b['height'] >= 44
    page.click('#casesCreateBtn'); page.wait_for_timeout(100)
    bad = page.evaluate("[...document.querySelectorAll('#caseModal input, #caseModal select, #caseModal textarea, #caseModal button')].filter(e => e.offsetWidth && (e.offsetHeight < 44 || (!e.matches('button') && parseFloat(getComputedStyle(e).fontSize) < 16))).map(e => e.id)")
    assert bad == [], bad
    assert errors == [], errors
print("OK")
