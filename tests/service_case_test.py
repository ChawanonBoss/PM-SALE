import re
import sys, os, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page, serve_repo, goto_tab

# เคสบริการ: opening / following up / closing a case, the 7-working-day SLA, who may change a case, holidays, Trash.
OUT = os.environ.get('CASE_SHOTS')   # set to a folder to also save screenshots
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
TX_SHIM = """() => { db.runTransaction = async fn => { const w = [];
  const r = await fn({ get: ref => ref.get(), update: (ref, d) => w.push(() => ref.update(d)), set: (ref, d) => w.push(() => ref.set(d)) });
  for (const f of w) await f(); return r; }; }"""
FIX_TODAY = "window.todayStr = () => '2026-12-22'"   # a Tuesday: makes every SLA number below exact

with serve_repo() as base, new_page(viewport={"width": 1400, "height": 900}) as (page, errors):
    def sign_in(uid, name):
        page.evaluate("window.__authListeners[0](null)"); page.wait_for_timeout(150)
        page.evaluate("([uid, name]) => window.__authListeners[0]({uid, email: uid + '@a.com', displayName: name})", [uid, name]); page.wait_for_timeout(600)
        goto_tab(page, 'cases'); page.wait_for_timeout(150)
    shot = lambda n: OUT and page.screenshot(path=os.path.join(OUT, n + '.png'))
    cases = lambda: page.evaluate("[...(window.__mockStore['pm_cases'] || new Map()).entries()].map(([id, d]) => ({id, ...d}))")
    sub = lambda cid, name: page.evaluate("([c, n]) => [...(window.__mockStore[`pm_cases/${c}/${n}`] || new Map()).values()]", [cid, name])
    row = lambda text: page.locator(f'#casesBody tr:has-text("{text}")')
    visible = lambda sel: page.is_visible(sel)

    page.goto(f"{base}/index.html"); page.wait_for_timeout(400)
    page.evaluate("() => localStorage.setItem('pm-sale-login-ts', String(Date.now()))")
    page.evaluate(TX_SHIM); page.evaluate(FIX_TODAY)
    page.evaluate("""async () => {
      const u = (id, name, role) => db.collection('pm_users').doc(id).set({ email: id + '@a.com', name, role, status: 'approved' });
      await u('admin1', 'Admin One', 'admin'); await u('u1', 'สมชาย', 'user'); await u('u2', 'วิภา', 'user'); await u('u3', 'คนนอก', 'user');
      await db.collection('pm_users').doc('u4').set({ email: 'u4@a.com', name: 'รออนุมัติ', role: 'user', status: 'pending' });
      await db.collection('pm_customers').doc('c1').set({ name: 'โรงเรียน ง', contactName: 'คุณเอ', contactPhone: '02-000-0000', createdBy: 'u1' });
      await db.collection('pm_projects').doc('p1').set({ jobType: 'project', docNo: 'PJ20260301-001', name: 'ระบบกล้อง', customerId: 'c1', customerName: 'โรงเรียน ง', startDate: '2026-03-01', endDate: '2026-06-30', warrantyMonths: 12, createdBy: 'u1',
        items: [{ rid: 'r1', kind: 'good', brand: 'ACME', name: 'NVR 16', serials: ['SN-42'], qty: 1 }] });
      const k = (id, o) => db.collection('pm_cases').doc(id).set({ name: id, customerName: 'ลูกค้า ก', detail: 'x', status: 'doing', createdBy: 'u2', createdByName: 'วิภา', assigneeUid: 'u2', assigneeName: 'วิภา', createdAt: '2026-12-09T03:00:00.000Z', ...o });
      await k('late', { docNo: 'CS20261209-001', openDate: '2026-12-09' });
      await k('soon', { docNo: 'CS20261215-001', openDate: '2026-12-15' });
    }""")

    # ---- working-day arithmetic, without and with holidays ----
    due = lambda d: page.evaluate("d => addWorkdays(d, CASE_SLA_DAYS)", d)
    assert due('2026-12-22') == '2026-12-31' and due('2026-12-19') == '2026-12-29', "weekends skipped, also when opened on a Saturday"
    sign_in('admin1', 'Admin One')
    assert visible('#casesHolidayWarn') and '2569' in page.inner_text('#casesHolidayWarn')
    page.click('#casesHolidayBtn')
    for d, n in (('2026-12-31', 'วันสิ้นปี'), ('2026-12-10', 'วันรัฐธรรมนูญ'), ('2027-01-01', 'วันขึ้นปีใหม่')):
        page.fill('#holidayDate', d); page.fill('#holidayName', n); page.click('#holidayAddBtn'); page.wait_for_timeout(80)
    assert page.locator('#holidayBody tr').count() == 3 and 'รัฐธรรมนูญ' in page.inner_text('#holidayBody tr >> nth=0'), "sorted by date"
    page.fill('#holidayDate', '2026-12-31'); page.click('#holidayAddBtn'); page.wait_for_timeout(80)
    assert page.locator('#holidayBody tr').count() == 3, "no duplicate day"
    shot('case_holidays'); page.click('#holidayCloseBtn')
    assert due('2026-12-22') == '2027-01-04' and not visible('#casesHolidayWarn')

    # ---- list: urgent first, SLA text, badge, stat cards ----
    assert 'เกินกำหนด 1 วัน' in row('CS20261209-001').inner_text() and 'เหลือ 2 วัน' in row('CS20261215-001').inner_text()
    assert 'CS20261209-001' in page.inner_text('#casesBody tr >> nth=0')
    assert page.inner_text('#caseNavBadge') == '2' and 'late' in page.get_attribute('#caseNavBadge', 'class')
    page.click('[data-case-stat="late"]'); assert page.locator('#casesBody tr').count() == 1
    page.click('[data-case-stat="late"]'); assert page.locator('#casesBody tr').count() == 2
    # ---- calendar: opening day, due day, overdue pinned on today in red, badge, filter ----
    ev = lambda: page.evaluate("buildCalendarEvents().filter(e => e.cat === 'cases').map(e => [e.date, e.title, !!e.late])")
    assert sorted(ev()) == sorted([['2026-12-22', 'เกินกำหนด: late', True], ['2026-12-24', 'ครบกำหนด: soon', False], ['2026-12-09', 'เปิดเคส: late', False], ['2026-12-15', 'เปิดเคส: soon', False]]), ev()
    assert page.inner_text('#calNavBadge') == '2' and 'late' in page.get_attribute('#calNavBadge', 'class')
    goto_tab(page, 'calendar'); page.evaluate("calGoToDate('2026-12-22')"); page.wait_for_timeout(100)
    chips = page.locator('#calMain .cat-cases'); assert chips.count() == 4 and page.locator('#calMain .late').count() == 1
    assert 'เกินกำหนด: late' in page.inner_text('#calUpNext') and 'ลูกค้า ก · วิภา' in page.inner_text('#calUpNext')
    page.click('#calMain .late'); page.wait_for_timeout(150)
    assert visible('#caseViewModal') and page.evaluate("viewingCaseId") == 'late'
    page.evaluate("closeModal('caseViewModal')")
    page.click('#calCatList input[data-cat="cases"]'); assert chips.count() == 0
    page.click('#calCatList input[data-cat="cases"]'); assert chips.count() == 4
    # a closed case keeps only its opening day; three overdue ones become one line that opens the filtered list
    page.evaluate("""async () => { const k = (id, o) => db.collection('pm_cases').doc(id).set({ name: id, customerName: 'x', detail: 'x', status: 'doing', docNo: 'CS20261201-00' + id.slice(-1), openDate: '2026-12-01', createdBy: 'u2', assigneeUid: 'u2', ...o });
      await k('more2', {}); await k('more3', {}); await k('done4', { status: 'closed', closedDate: '2026-12-03', dueDate: '2026-12-11', closedAt: '2026-12-03T03:00:00.000Z' }); }"""); page.wait_for_timeout(200)
    assert [e[1] for e in ev() if e[2]] == ['เคสเกินกำหนด 3 เคส'] and [e for e in ev() if 'done4' in e[1]] == [['2026-12-01', 'เปิดเคส: done4', False]], ev()
    page.click('#calMain .late'); page.wait_for_timeout(200)
    assert visible('#tab-cases') and page.locator('#casesBody tr').count() == 3
    page.evaluate("async () => { for (const id of ['more2', 'more3', 'done4']) await db.collection('pm_cases').doc(id).delete(); }"); page.select_option('#casesStatusFilter', 'all'); page.wait_for_timeout(200)

    # names only, approved people only, for the assignee list of non-admins
    team = page.evaluate("window.__mockStore['pm_settings'].get('team').members")
    assert {m['name'] for m in team} == {'Admin One', 'สมชาย', 'วิภา', 'คนนอก'} and all(set(m) == {'id', 'name'} for m in team), team

    # ---- a hostile or malformed document can neither inject markup nor hang / break the page ----
    page.evaluate("""async () => {
      const k = (id, o) => db.collection('pm_cases').doc(id).set({ name: 'bad', customerName: 'x', detail: 'x', status: 'doing', docNo: 'CS20261222-999999', openDate: '2026-12-22', createdBy: 'u2', assigneeUid: 'u2', createdAt: 'x', ...o });
      await k('x"><img src=x onerror="window.__pwned=1">', {}); await k('badOpen', { openDate: '2026-99-99' });
      await k('badClosed', { status: 'closed', closedDate: 'z', closedAt: 5, dueDate: 7 }); await k('badClosed2', { status: 'closed', closedDate: '2026-12-22', closedAt: '2026-12-22' }); await k('badStatus', { status: 'constructor' });
    }"""); page.wait_for_timeout(300)
    assert page.evaluate("data.cases.map(c => c.id).sort().join()") == 'badClosed,badClosed2,badStatus,late,soon' and not page.evaluate("window.__pwned"), "bad id / opening date are dropped, the rest is neutralised"
    assert page.locator('#casesBody tr').count() == 5
    page.evaluate("async () => { for (const id of [...window.__mockStore['pm_cases'].keys()]) if (!['late', 'soon'].includes(id) && id !== 'badStatus') await db.collection('pm_cases').doc(id).delete(); }")

    # ---- a normal user opens a case ----
    sign_in('u1', 'สมชาย')
    assert not visible('#casesHolidayBtn')
    page.click('#casesCreateBtn')
    assert page.inner_text('#caseDueHint') == '4 ม.ค. 2570'
    assert page.input_value('#caseAssignee') == 'u1' and page.locator('#caseAssignee option').count() == 4
    page.fill('#caseName', 'เข้าระบบ <b>NVR</b> ไม่ได้'); page.fill('#caseCustomer', 'โรงเรียน ง')
    assert page.input_value('#caseContact') == 'คุณเอ' and page.input_value('#casePhone') == '02-000-0000', "known customer fills the contact"
    page.select_option('#caseProject', 'p1'); page.select_option('#caseKind', 'Hardware')
    page.fill('#caseSerial', 'nope'); page.press('#caseSerial', 'Tab'); assert 'ไม่พบ' in page.inner_text('#caseSerialHint') and page.input_value('#caseEquip') == ''
    assert page.input_value('#caseSerial') == 'nope' and not page.is_editable('#caseEquip'), "the equipment is never typed"
    page.evaluate("db.collection('pm_warehouse').doc('wq').set({ part:'P-9', brand:'Dell', type:'PC', name:'OptiPlex', quantity:1, serials:['WH-77'] })"); page.wait_for_timeout(150)
    page.fill('#caseSerial', 'wh77'); assert page.input_value('#caseEquip') == ''   # not while typing
    page.press('#caseSerial', 'Tab'); assert page.input_value('#caseEquip') == 'PC Dell OptiPlex P-9' and 'โกดังสินค้า' in page.inner_text('#caseSerialHint') and page.input_value('#caseProject') == 'p1'
    page.evaluate("db.collection('pm_warehouse').doc('wq').delete()")
    page.fill('#caseSerial', 'sn 42'); assert page.input_value('#caseEquip') == 'ACME NVR 16' and page.is_visible('#caseSerialHint'), "a serial fills in the equipment" 
    assert 'ในประกัน' in page.inner_text('#caseWarranty') and '30 มิ.ย. 2570' in page.inner_text('#caseWarranty')
    code = page.inner_text('#caseRef')
    page.fill('#caseDetail', 'รหัสผ่านไม่ถูกต้อง'); page.select_option('#caseAssignee', 'u2'); shot('case_form')
    page.click('#caseSaveBtn'); page.wait_for_timeout(300)
    c = next(x for x in cases() if x['createdBy'] == 'u1')
    assert c['status'] == 'new' and c['openDate'] == '2026-12-22' and c['customerId'] == 'c1' and c['equipLabel'] == 'ACME NVR 16 — SN SN-42' and c['equipKey'] == 'r1::SN-42' and c['serial'] == 'SN-42' and c['kind'] == 'Hardware' and c['phone'] == '02-000-0000' and 'requestId' not in c and c['assigneeName'] == 'วิภา', c
    page.evaluate("db.collection('pm_cases').doc('badStatus').delete()"); page.wait_for_timeout(100)   # its number, -999999, must not have been continued from
    assert re.fullmatch('[A-Z2-9]{4}-[A-Z2-9]{2}', c['docNo']) and c['docNo'] == code and page.evaluate("n => window.__mockStore['pm_counters'].get(n).n", code) == 1 and 'เหลือ 7 วัน' in row(c['docNo']).inner_text()
    assert page.locator('#casesBody b b').count() == 0, "typed HTML is escaped"
    shot('case_list')
    # a second one gets the next number; the customer can be typed freely
    page.click('#casesCreateBtn'); assert page.inner_text('#caseRef') != code; page.evaluate("c => { $('caseRef').value = c; }", code)   # already used: another one is drawn
    page.fill('#caseName', 'เรื่องที่สอง'); page.fill('#caseCustomer', 'ลูกค้าใหม่'); page.select_option('#caseKind', 'Software'); page.fill('#caseDetail', 'y'); page.click('#caseSaveBtn'); page.wait_for_timeout(300)
    c2 = next(x for x in cases() if x['name'] == 'เรื่องที่สอง')
    assert c2['docNo'] != code and re.fullmatch('[A-Z2-9]{4}-[A-Z2-9]{2}', c2['docNo']) and c2['customerId'] == '' and c2['assigneeUid'] == 'u1'

    # a serial finds its job and customer, but only once it is complete; another customer drops them again
    page.evaluate("""async () => { const p = (id, cus, sn) => db.collection('pm_projects').doc(id).set({ jobType: 'sale', docNo: 'SO-' + id, name: id, customerId: cus, customerName: cus, startDate: '2026-12-01', createdBy: 'u1', items: [{ rid: 'r', kind: 'good', brand: 'Asus', name: id, serials: [sn], qty: 1 }] });
      await p('sA', 'CusA', 'SN-1'); await p('sB', 'CusB', 'SN-10'); }"""); page.wait_for_timeout(200)
    page.click('#casesCreateBtn'); page.type('#caseSerial', 'SN-10'); page.press('#caseSerial', 'Tab')
    assert page.input_value('#caseCustomer') == 'CusB' and page.input_value('#caseProject') == 'sB' and page.input_value('#caseEquip') == 'Asus sB'
    page.fill('#caseCustomer', 'โรงเรียน ง'); assert page.input_value('#caseProject') == '' and page.input_value('#caseSerial') == '' and page.input_value('#caseEquip') == ''
    page.click('#caseCancelBtn')
    # older cases: a name without a serial survives adding an unknown one; a serial without a name gets it once the system knows it
    page.evaluate("""async () => { const c = (id, x) => db.collection('pm_cases').doc(id).set({ docNo:'CS20261222-9' + id.slice(-2), name:id, customerId:'', customerName:'เก่า', detail:'-', status:'new', openDate: todayStr(), assigneeUid:'u1', assigneeName:'สมชาย', createdBy:'u1', ...x });
      await c('old01', { equipLabel:'Printer HP' }); await c('old02', { equipLabel:'SN SN-10', serial:'SN-10' }); }"""); page.wait_for_timeout(150)
    page.evaluate("openCaseForm('old01')"); assert page.input_value('#caseEquip') == 'Printer HP'
    page.fill('#caseSerial', 'S9'); page.press('#caseSerial', 'Tab'); assert page.input_value('#caseEquip') == 'Printer HP' and 'ใช้ชื่ออุปกรณ์เดิม' in page.inner_text('#caseSerialHint')
    page.select_option('#caseKind', 'Hardware'); page.click('#caseSaveBtn'); page.wait_for_timeout(250); assert next(x for x in cases() if x['name'] == 'old01')['equipLabel'] == 'Printer HP — SN S9'
    page.evaluate("openCaseForm('old02')"); assert page.input_value('#caseEquip') == 'Asus sB' and page.input_value('#caseProject') == ''; page.click('#caseCancelBtn')
    page.evaluate("async () => { for (const i of ['old01', 'old02']) await db.collection('pm_cases').doc(i).delete(); }"); page.wait_for_timeout(100)
    page.click('#casesCreateBtn')
    # the serial first, then the customer: the job is found all the same
    page.fill('#caseCustomer', 'x'); page.fill('#caseSerial', 'SN-1'); page.press('#caseSerial', 'Tab'); assert page.input_value('#caseEquip') == 'Asus sA' and 'SO-sA' in page.inner_text('#caseSerialHint') and page.input_value('#caseProject') == ''
    page.click('#caseCancelBtn'); page.evaluate("async () => { for (const i of ['sA', 'sB']) await db.collection('pm_projects').doc(i).delete(); }"); page.wait_for_timeout(100)

    # ---- filters: mine ----
    page.select_option('#casesMineFilter', 'mine'); assert page.locator('#casesBody tr').count() == 2
    page.click('#casesClearBtn'); assert page.locator('#casesBody tr').count() == 4
    # somebody else's case: readable, not editable
    row('CS20261209-001').click(); page.wait_for_timeout(150)
    assert visible('#cvReadOnly') and not any(visible(s) for s in ('#cvEditor', '#cvEditBtn', '#cvDeleteBtn', '#cvStartBtn'))
    page.click('#cvDismissBtn')

    # ---- the assignee follows up: progress + photos move it to "doing" ----
    sign_in('u2', 'วิภา')
    row(c['docNo']).click(); page.wait_for_timeout(150)
    assert visible('#cvEditor') and visible('#cvStartBtn') and not visible('#cvDeleteBtn'), "the assignee edits but only the creator deletes"
    page.click('#cvSaveBtn'); assert sub(c['id'], 'updates') == [], "an empty note is refused"
    page.set_input_files('#cvPhotoInput', [{'name': f'{i}.png', 'mimeType': 'image/png', 'buffer': PNG} for i in range(5)]); page.wait_for_timeout(500)
    assert page.locator('#cvPhotoGrid .photo-item').count() == 4 and page.is_disabled('#cvPhotoBtn'), "4 photos at most"
    page.fill('#cvText', 'รีเซ็ตรหัสผ่านแล้ว')
    page.evaluate("db.collection('pm_customers').doc('cx').set({name:'z', createdBy:'u2'})"); page.wait_for_timeout(150)
    assert page.input_value('#cvText') == 'รีเซ็ตรหัสผ่านแล้ว', "a live update must not wipe what is being typed"
    page.evaluate("$('cvSaveBtn').click(); $('cvSaveBtn').click()"); page.wait_for_timeout(500)
    ups = sub(c['id'], 'updates'); assert len(ups) == 1 and ups[0]['photoCount'] == 4 and len(sub(c['id'], 'photos')) == 4, "a double click saves once"
    assert next(x for x in cases() if x['id'] == c['id'])['status'] == 'doing' and page.input_value('#cvText') == ''
    assert page.locator('#cvLog .photo-item').count() == 4 and 'เปิดเคส' in page.inner_text('#cvLog')
    # editing keeps a job this person can't see
    page.click('#cvEditBtn'); assert page.input_value('#caseProject') == 'p1' and page.input_value('#caseSerial') == 'SN-42' and page.input_value('#caseEquip') == 'ACME NVR 16' and page.is_editable('#caseContact')
    page.click('#caseSaveBtn'); page.wait_for_timeout(200)
    e = next(x for x in cases() if x['id'] == c['id']); assert e['projectId'] == 'p1' and e['equipKey'] == 'r1::SN-42' and e['equipLabel'] == c['equipLabel'] and e['warrantyExpiry'] == c['warrantyExpiry'] and e['customerId'] == 'c1', e
    shot('case_view')

    # ---- closing needs cause + solution, then locks the case ----
    page.click('#cvCloseCaseBtn'); assert not visible('#confirmModal')
    page.fill('#cvCause', 'ลืมรหัส'); page.fill('#cvSolution', 'ตั้งรหัสใหม่'); page.click('#cvCloseCaseBtn'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(300)
    d = next(x for x in cases() if x['id'] == c['id'])
    assert d['status'] == 'closed' and d['closedBy'] == 'u2' and d['closedDate'] == '2026-12-22' and d['dueDate'] == '2027-01-04', d
    assert visible('#cvReadOnly') and not any(visible(s) for s in ('#cvEditor', '#cvEditBtn', '#cvReopenBtn')); shot('case_closed'); page.click('#cvDismissBtn')
    assert c['docNo'] in page.inner_text('#casesBody tr:last-child'), "closed cases go last"

    # ---- admin reopens; export; Trash round trip including the subcollections ----
    sign_in('admin1', 'Admin One')
    row(c['docNo']).click(); page.click('#cvReopenBtn'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(300)
    d = next(x for x in cases() if x['id'] == c['id']); assert d['status'] == 'doing' and 'closedAt' not in d and 'cause' not in d, d
    assert 'ลืมรหัส' in page.inner_text('#cvLog'), "the first diagnosis stays in the log"
    assert len(page.evaluate("EXPORTS.cases()")) == 4
    page.click('#cvDeleteBtn'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(300)
    assert not visible('#caseViewModal') and row(c['docNo']).count() == 0
    goto_tab(page, 'trash'); page.wait_for_timeout(300); assert c['docNo'] in page.inner_text('#trashBody')
    page.locator(f'#trashBody tr:has-text("{c["docNo"]}") button:has-text("ลบถาวร")').click(); page.click('#confirmModalOkBtn'); page.wait_for_timeout(300)
    assert not any(x['id'] == c['id'] for x in cases()) and sub(c['id'], 'updates') == [] and sub(c['id'], 'photos') == []

    # ---- English, then phone width ----
    goto_tab(page, 'cases'); page.evaluate("applyLanguage('en')"); page.wait_for_timeout(200)
    assert 'overdue' in page.inner_text('#casesBody') and page.inner_text('#pageTitle') == 'Service cases'
    page.evaluate("applyLanguage('th')")
    page.set_viewport_size({"width": 375, "height": 800}); page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth") <= 375; shot('case_phone')
    row('CS20261209-001').click(); page.wait_for_timeout(200)
    page.evaluate("document.querySelector('#caseViewModal .modal').scrollTop = 400"); page.evaluate("closeModal('caseViewModal')"); row('CS20261215-001').click(); page.wait_for_timeout(200)
    assert page.evaluate("document.querySelector('#caseViewModal .modal').scrollTop") == 0, "each case opens at the top"
    assert page.evaluate("(m => m.scrollWidth <= m.clientWidth + 1)(document.querySelector('#caseViewModal .modal'))"); shot('case_phone_view')
    print("errors:", errors); assert not errors
print("OK")
