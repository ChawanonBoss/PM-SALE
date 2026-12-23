import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page, serve_repo, goto_tab

# The customers' problem form (report.html) and what staff do with it. FORM_SHOTS=<folder> also saves screenshots.
OUT = os.environ.get('FORM_SHOTS')
KEY = 'AbCdEfGhIjKlMnOpQr12'
NAME = 'โรงพยาบาล ก <b>x</b>'
JOB = 'PJ20260301-001 ระบบ <i>คอม</i>'
EQUIP = 'PC Asus AE4123'
TX_SHIM = """() => { db.runTransaction = async fn => { const w = [];
  const r = await fn({ get: ref => ref.get(), update: (ref, d) => w.push(() => ref.update(d)), set: (ref, d) => w.push(() => ref.set(d)) });
  for (const f of w) await f(); return r; }; }"""

with serve_repo() as base, new_page(viewport={"width": 390, "height": 844}) as (page, errors):
    shot = lambda n: OUT and page.screenshot(path=os.path.join(OUT, n + '.png'), full_page=True)
    # ---- the public page ----
    val = lambda sel: page.evaluate("s => document.querySelector(s).value", sel)
    sent, reply = [], {'status': 200, 'form': 200, 'open': True, 'job': False}
    looked = []
    def firestore(route):
        if route.request.method == 'GET':
            path = route.request.url.split('?')[0]
            if '/serials/' in path:
                looked.append(path.split('/')[-1]); hit = looked[-1] == hashlib.sha256(b'SN42').hexdigest()
                return route.fulfill(status=200 if hit else 404, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'fields': {'equip': {'stringValue': EQUIP}}} if hit else {}))
            assert path.endswith('/pm_caseForms/' + KEY)
            if reply['form'] == 0: return route.abort()
            return route.fulfill(status=reply['form'], content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'fields': {'customerName': {'stringValue': NAME}, 'open': {'booleanValue': reply['open']}, **({'projectId': {'stringValue': 'p1'}, 'projectLabel': {'stringValue': JOB}} if reply['job'] else {})}}))
        sent.append(route.request)
        if reply['status'] == 0: route.abort()
        else: route.fulfill(status=reply['status'], content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body='{}')
    page.route('https://firestore.googleapis.com/**', firestore)
    page.goto(f"{base}/report.html"); assert page.is_visible('#badPage') and not page.is_visible('#formPage'), "no key, no form"
    def visit(): page.goto('about:blank'); page.goto(f"{base}/report.html#k={KEY}"); page.wait_for_selector('#loadPage', state='hidden')
    reply['form'] = 404; visit(); assert 'ไม่ถูกต้อง' in page.inner_text('#badTitle') and not page.is_visible('#retry')
    reply['form'] = 200; reply['open'] = False; visit(); assert 'ปิดรับเรื่อง' in page.inner_text('#badTitle')
    reply['form'] = 0; visit(); assert page.is_visible('#retry')
    reply['form'] = 200; reply['open'] = True; page.click('#retry'); page.wait_for_selector('#formPage:visible')
    assert page.inner_text('#customerName') == NAME and page.locator('input#customerName').count() == 0, "the name is shown as text and can't be edited"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click('#send'); assert all(page.is_visible(f'#{i}Err') for i in ('contactName', 'phone', 'kind', 'serial', 'name', 'detail')) and page.evaluate("document.activeElement.id") == 'contactName' and page.locator('[aria-invalid=true]').count() == 6, 'every empty field says so'
    assert not page.is_visible('#projectRow'); page.fill('#serial', 'SN-42'); page.press('#serial', 'Tab'); page.wait_for_timeout(100); assert not looked and not page.is_visible('#equipRow'), "a QR without a job has nothing to look up"
    page.check('input[value=Software]', force=True)
    vals = {'contactName': 'คุณเอ', 'phone': '1234', 'name': 'เน็ตใช้ไม่ได้', 'detail': 'ไฟไม่ติด\n<img src=x onerror="window.__pwned=1">', 'equip': ''}
    for k, v in vals.items(): k == 'equip' or page.fill('#' + k, v)
    assert page.locator('[aria-invalid=true]').count() == 1, 'a fixed field loses its message'
    page.click('#send'); assert 'เบอร์โทร' in page.inner_text('#phoneErr') and page.evaluate("document.activeElement.id") == 'phone' and not page.is_visible('#nameErr') and not sent
    page.fill('#phone', '02-000-0000'); vals['phone'] = '02-000-0000'; shot('form')
    wait = lambda: page.wait_for_selector('#send:enabled')   # not wait_for_function: the page's CSP forbids eval
    reply['status'] = 403; page.click('#send'); wait(); assert 'ปิดรับเรื่อง' in page.inner_text('#err') and page.input_value('#name') == vals['name'], "typed text is kept"
    reply['status'] = 0; page.click('#send'); wait(); assert 'อินเทอร์เน็ต' in page.inner_text('#err')
    reply['status'] = 200; page.click('#send'); page.wait_for_selector('#donePage:visible'); shot('done')
    bodies = [json.loads(r.post_data) for r in sent]; w = bodies[-1]['writes'][0]
    f = {k: v['stringValue'] for k, v in w['update']['fields'].items()}
    assert set(f) == {*vals, 'customerName', 'k', 'ref', 'status', 'kind', 'serial', 'projectId', 'projectLabel'} and f['kind'] == 'Software' and f['serial'] == 'SN-42' and f['projectId'] == f['projectLabel'] == '' and f['customerName'] == NAME and all(f[k] == v for k, v in vals.items()) and f['k'] == KEY and f['status'] == 'new'
    f.update(equip='SN-42', serial='')   # a report sent before 1.31.4: the customer could type the equipment
    assert w['updateTransforms'] == [{'fieldPath': p, 'setToServerValue': 'REQUEST_TIME'} for p in ('at', 'waitingAt')] and w['currentDocument'] == {'exists': False} and len(bodies[-1]['writes']) == 1
    ids = [b['writes'][0]['update']['name'].split('/')[-1] for b in bodies]
    assert len(set(ids)) == 3 and all(len(i) == 20 and i.isalnum() for i in ids) and '/pm_caseRequests/' in w['update']['name']
    assert page.inner_text('#refText') == f['ref'] and len({b['writes'][0]['update']['fields']['ref']['stringValue'] for b in bodies}) == 1, "a retry keeps its reference"
    page.click('#again'); assert page.input_value('#name') == '' and page.locator('input[name=kind]:checked').count() == 0
    # a QR made for a job: the job is shown, a serial number of that job fills in the equipment
    reply['job'] = True; visit(); assert page.inner_text('#projectLabel') == JOB and page.locator('#projectRow i').count() == 0
    page.fill('#serial', 'XX-1'); page.press('#serial', 'Tab'); page.wait_for_timeout(150); assert 'ไม่พบ' in page.inner_text('#serialHint') and val('#equip') == '' and page.evaluate("$('equip').tagName") == 'OUTPUT', "the equipment is never typed"; shot('form_unknown')
    page.fill('#serial', 'sn 42'); page.wait_for_timeout(1000); assert val('#equip') == EQUIP and len(looked) == 2, "found while typing, without leaving the field"; shot('form_job')
    page.fill('#serial', 'sn 4'); assert val('#equip') == '', "another serial, another device"
    page.fill('#contactName', 'a'); page.fill('#phone', '0800000000'); page.fill('#name', 'b'); page.fill('#detail', 'c'); page.click('#send'); assert page.evaluate("document.activeElement.name") == 'kind' and page.is_visible('#kindErr'); page.check('input[value=Hardware]', force=True); page.fill('#serial', 'SN-42'); page.click('#send'); page.wait_for_selector('#donePage:visible')
    g = {k: v['stringValue'] for k, v in json.loads(sent[-1].post_data)['writes'][0]['update']['fields'].items()}
    assert g['equip'] == EQUIP and g['serial'] == 'SN-42' and g['kind'] == 'Hardware' and g['projectId'] == 'p1' and g['projectLabel'] == JOB, "pressing send at once still waits for the lookup"
    # "ติดต่อกลับ": nothing about the device is asked or sent, everything else still is
    page.click('#again'); assert page.is_checked('input[value=report]') and page.is_visible('#serialRow')
    page.fill('#serial', 'SN-42'); page.press('#serial', 'Tab'); page.wait_for_timeout(150); n = len(sent); page.check('input[value=callback]', force=True)
    assert not page.is_visible('#serialRow') and not page.is_visible('#equipRow'); page.click('#send')
    assert [i for i in ('contactName', 'phone', 'kind', 'serial', 'name', 'detail') if page.locator(f'#{i}Err:not([hidden])').count()] == ['contactName', 'phone', 'kind', 'name', 'detail'] and len(sent) == n; shot('form_callback')
    page.fill('#contactName', 'a'); page.fill('#phone', '0800000000'); page.check('input[value=Hardware]', force=True); page.fill('#name', 'จำรุ่นไม่ได้'); page.fill('#detail', 'c'); page.click('#send'); page.wait_for_selector('#donePage:visible')
    g = {k: v['stringValue'] for k, v in json.loads(sent.pop().post_data)['writes'][0]['update']['fields'].items()}
    assert g['name'] == 'ขอให้ติดต่อกลับ: จำรุ่นไม่ได้' and g['serial'] == g['equip'] == '' and set(g) == set(f), g
    page.click('#again'); assert page.is_checked('input[value=report]') and page.is_visible('#equipRow')
    page.click('#send'); assert 'ติดต่อกลับ' in page.inner_text('#serialErr')
    reply['job'] = False; visit(); page.check('input[value=Software]', force=True)
    for k, v in vals.items(): k == 'equip' or page.fill('#' + k, v)
    page.fill('#serial', 'S'); page.evaluate("document.getElementById('website').value = 'spam'"); page.click('#send'); page.wait_for_selector('#donePage:visible'); assert len(sent) == 4, "honeypot sends nothing"

    # ---- staff side ----
    page.set_viewport_size({"width": 1400, "height": 900})
    def sign_in(uid, name):
        page.evaluate("window.__authListeners[0](null)"); page.wait_for_timeout(150)
        page.evaluate("([uid, name]) => window.__authListeners[0]({uid, email: uid + '@a.com', displayName: name})", [uid, name]); page.wait_for_timeout(600)
        goto_tab(page, 'cases'); page.wait_for_timeout(150)
    forms = lambda: page.evaluate("Object.fromEntries(window.__mockStore['pm_caseForms'] || [])")
    req = lambda i: page.evaluate("i => window.__mockStore['pm_caseRequests'].get(i)", i)
    page.goto(f"{base}/index.html"); page.wait_for_timeout(400)
    page.evaluate("() => localStorage.setItem('pm-sale-login-ts', String(Date.now()))"); page.evaluate(TX_SHIM)
    page.evaluate("""async () => { const u = (id, name, role) => db.collection('pm_users').doc(id).set({ email: id + '@a.com', name, role, status: 'approved' });
      await u('admin1', 'Admin One', 'admin'); await u('u1', 'สมชาย', 'user');
      await db.collection('pm_customers').doc('c1').set({ name: 'เทศบาล ข', createdBy: 'u1' });
      const p = (id, o) => db.collection('pm_projects').doc(id).set({ jobType: 'project', name: 'งาน ' + id, customerId: 'c1', customerName: 'เทศบาล ข', startDate: '2026-03-01', endDate: '2027-06-30', warrantyMonths: 24, createdBy: 'u1', items: [], ...o });
      await p('p1', { docNo: 'PJ20260301-001', items: [{ rid: 'r1', kind: 'good', type: 'PC', brand: 'Asus', name: 'AE4123', part: 'AE4123', serials: ['SN-42', 'SN-43'], qty: 2 }, { rid: 'r2', kind: 'service', name: 'ติดตั้ง', qty: 1 }] });
      await p('p2', { docNo: 'PJ20260301-002' }); }""")
    sign_in('u1', 'สมชาย')
    page.click('#casesQrBtn'); page.wait_for_timeout(100); assert 'ยังไม่มี QR' in page.inner_text('#caseFormBody') and not page.is_visible('#caseFormShare')
    assert page.locator('#caseFormCustomerList option').count() == 1
    page.fill('#caseFormCustomer', NAME); page.click('#caseFormCreateBtn'); page.wait_for_selector('#caseFormShare:visible')
    (k1, d1), = forms().items(); assert len(k1) == 20 and k1.isalnum() and set(d1) == {'customerName', 'open', 'createdAt'} and d1['customerName'] == NAME and d1['open'] is True
    assert page.input_value('#caseFormLink') == f"{base}/report.html#k={k1}" and page.inner_text('#caseFormName') == NAME and page.locator('#caseFormBody b').count() == 0
    assert page.is_disabled('#caseFormProject')
    page.fill('#caseFormCustomer', 'เทศบาล ข'); assert page.locator('#caseFormProject option').count() == 3; page.click('#caseFormCreateBtn'); page.wait_for_timeout(200); assert len(forms()) == 1, "a customer with jobs needs one picked"
    page.select_option('#caseFormProject', 'p1'); page.click('#caseFormCreateBtn'); page.wait_for_timeout(350); assert len(forms()) == 2 and page.inner_text('#caseFormName') == 'เทศบาล ข' and page.inner_text('#caseFormJob') == 'PJ20260301-001 งาน p1'
    kj, dj = next((k, d) for k, d in forms().items() if k != k1); assert dj['projectId'] == 'p1' and set(dj) == {'customerName', 'projectId', 'projectLabel', 'open', 'createdAt'}
    serials = lambda: page.evaluate("k => Object.fromEntries(window.__mockStore['pm_caseForms/' + k + '/serials'] || [])", kj)
    h = lambda t: hashlib.sha256(t.encode()).hexdigest()
    assert serials() == {h('SN42'): {'equip': EQUIP}, h('SN43'): {'equip': EQUIP}}, serials()
    page.evaluate("syncJobSerials('p1', [{ rid: 'r1', type: 'PC', brand: 'Asus', name: 'AE4123', serials: ['SN-42', 'SN-99'] }])"); page.wait_for_timeout(200); assert set(serials()) == {h('SN42'), h('SN99')}, "follows the job"
    if OUT: page.set_viewport_size({"width": 1100, "height": 900}); shot('qr_job'); page.set_viewport_size({"width": 1400, "height": 900})
    page.fill('#caseFormCustomer', 'เทศบาล ข'); page.select_option('#caseFormProject', 'p1'); page.click('#caseFormCreateBtn'); page.wait_for_timeout(250); assert len(forms()) == 2, "one QR per job"
    page.fill('#caseFormCustomer', NAME.upper()); page.click('#caseFormCreateBtn'); page.wait_for_timeout(250); assert len(forms()) == 2 and page.inner_text('#caseFormName') == NAME, "same customer: shows the existing QR"
    assert page.locator('[data-form-toggle]').count() == 0, "only an admin can switch a QR off"
    shot('qr')
    with page.expect_download() as d: page.click('#caseFormDownloadBtn')
    assert d.value.suggested_filename.startswith('QR-') and d.value.suggested_filename.endswith('.png')
    if OUT: d.value.save_as(os.path.join(OUT, 'qr_file.png'))
    page.click('#caseFormCloseBtn')
    sign_in('admin1', 'Admin One'); page.click('#casesQrBtn'); page.click(f'[data-form-toggle="{k1}"]'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(200)
    assert forms()[k1]['open'] is False and [f['open'] for k, f in forms().items() if k != k1] == [True], "only that customer's QR"
    page.click(f'[data-form-show="{k1}"]'); assert page.is_visible('#caseFormClosed')
    page.click(f'[data-form-toggle="{k1}"]'); page.wait_for_timeout(200); assert forms()[k1]['open'] is True and not page.is_visible('#caseFormClosed')
    page.click('#caseFormCloseBtn')

    assert not page.is_visible('#caseRequestPanel')
    page.evaluate("""async f => { const r = (id, o) => db.collection('pm_caseRequests').doc(id).set({ ...f, at: { toDate: () => new Date('2026-12-22T02:14:00Z') }, waitingAt: '1', ...o });
      await r('req1', {}); await r('req2', { name: 'เรื่องที่สอง', ref: 'P3XD-9H' }); await r('x"><img src=x onerror="window.__pwned=1">', {}); await r('odd', { name: 5, detail: { a: 1 }, at: 7 }); await r('old', { status: 'rejected', waitingAt: undefined }); }""", f)
    page.wait_for_timeout(300)
    assert page.locator('#caseRequestBody tr').count() == 3 and page.inner_text('#caseNavBadge') == '3' and not page.evaluate("window.__pwned") and page.locator('#caseRequestBody img').count() == 0
    page.evaluate("[...window.__mockStore['pm_caseRequests'].keys()].filter(id => id === 'odd' || !isSafeId(id)).forEach(id => db.collection('pm_caseRequests').doc(id).delete())"); page.wait_for_timeout(150)
    sign_in('u1', 'สมชาย'); shot('queue')
    # phone: the text of a waiting report uses the whole card, its lines are not squeezed into side-by-side columns
    page.set_viewport_size({"width": 375, "height": 800}); page.wait_for_timeout(150)
    narrow = page.evaluate("[...document.querySelectorAll('#caseRequestBody td.case-req-text > *')].filter(e => e.tagName === 'DIV' && e.textContent && e.offsetWidth < e.parentElement.offsetWidth * 0.9).length")
    assert page.locator('#caseRequestBody td.case-req-text > div').count() and narrow == 0, narrow
    page.set_viewport_size({"width": 1400, "height": 900}); page.wait_for_timeout(150)
    page.click('[data-req-accept="req1"]')
    assert page.input_value('#caseName') == vals['name'] and page.input_value('#caseCustomer') == NAME and page.input_value('#caseContact') == 'คุณเอ' and page.input_value('#casePhone') == '02-000-0000' and page.input_value('#caseKind') == 'Software' and page.input_value('#caseChannel') == 'แบบฟอร์มลูกค้า'
    assert not any(page.is_editable(s) for s in ('#caseCustomer', '#caseContact', '#casePhone', '#caseChannel')) and page.is_editable('#caseProject') and page.is_visible('#caseLockNote'), 'locked, but this QR has no job'
    assert page.input_value('#caseEquip') == 'SN-42' and page.input_value('#caseDetail') == vals['detail'] and page.inner_text('#caseRef') == f['ref']; shot('accept')
    page.click('#caseSaveBtn'); page.wait_for_timeout(300)
    cases = page.evaluate("[...window.__mockStore['pm_cases'].entries()].map(([id, d]) => ({ id, ...d }))")
    r = req('req1'); assert len(cases) == 1 and r['status'] == 'accepted' and r['caseId'] == cases[0]['id'] and r['handledBy'] == 'u1' and 'waitingAt' not in r and r['detail'] == vals['detail']
    assert cases[0]['docNo'] == f['ref'] and cases[0]['channel'] == 'แบบฟอร์มลูกค้า' and page.locator('#caseRequestBody tr').count() == 1
    assert cases[0]['requestId'] == 'req1' and cases[0]['qrProjectId'] == '' and cases[0]['contact'] == 'คุณเอ' and cases[0]['customerName'] == NAME
    # from a QR with a job: the job is locked too and the serial finds the equipment; editing later changes none of it
    page.evaluate("([f, k]) => db.collection('pm_caseRequests').doc('reqJ').set({ ...f, k, customerName: 'เทศบาล ข', projectId: 'p1', projectLabel: 'PJ20260301-001 งาน p1', serial: 'sn43', equip: '', ref: 'JJJJ-22', kind: 'Hardware', waitingAt: 'j' })", [f, kj]); page.wait_for_timeout(200)
    page.click('[data-req-accept="reqJ"]'); assert page.input_value('#caseProject') == 'p1' and not page.is_editable('#caseProject') and page.input_value('#caseEquip') == EQUIP and page.is_visible('#caseWarranty')
    if OUT: page.set_viewport_size({"width": 1100, "height": 900}); shot('accept_job'); page.set_viewport_size({"width": 375, "height": 800}); shot('accept_job_phone'); page.set_viewport_size({"width": 1400, "height": 900})
    page.click('#caseSaveBtn'); page.wait_for_timeout(300); one = lambda: page.evaluate("[...window.__mockStore['pm_cases'].values()].find(c => c.requestId === 'reqJ')")
    a = one(); assert a['docNo'] == 'JJJJ-22' and a['equipKey'] == 'r1::SN-43' and a['serial'] == 'SN-43' and a['customerId'] == 'c1' and a['qrProjectId'] == a['projectId'] == 'p1' and a['phone'] == '02-000-0000', a
    sign_in('admin1', 'Admin One'); page.evaluate("openCaseView(data.cases.find(c => c.requestId === 'reqJ').id)"); page.wait_for_timeout(150); page.click('#cvEditBtn')
    assert not any(page.is_editable(s) for s in ('#caseCustomer', '#caseContact', '#casePhone', '#caseChannel', '#caseProject')), 'an admin neither'
    page.fill('#caseName', 'ใหม่'); page.click('#caseSaveBtn'); page.wait_for_timeout(250); b = one(); assert b['name'] == 'ใหม่' and {k for k in b if a.get(k) != b[k]} == {'name', 'updatedAt'}, b
    page.click('#cvDismissBtn'); page.evaluate("async () => { const c = data.cases.find(c => c.requestId === 'reqJ'); await db.collection('pm_cases').doc(c.id).delete(); }"); sign_in('u1', 'สมชาย')
    page.evaluate("r => db.collection('pm_caseRequests').doc('req2').update({ ref: r })", f['ref']); page.wait_for_timeout(150)
    # accepted by somebody who can't see the QR's job: its name is still kept
    page.evaluate("([f, k]) => db.collection('pm_caseRequests').doc('reqK').set({ ...f, k, customerName: 'x', projectId: 'pHidden', projectLabel: 'SO1 งานคนอื่น', ref: 'KKKK-22', waitingAt: 'k' })", [f, kj]); page.wait_for_timeout(200)
    page.click('[data-req-accept="reqK"]'); page.click('#caseSaveBtn'); page.wait_for_timeout(300); hid = page.evaluate("[...window.__mockStore['pm_cases'].entries()].find(([, c]) => c.requestId === 'reqK')")
    assert hid[1]['projectLabel'] == 'SO1 งานคนอื่น' and hid[1]['projectId'] == 'pHidden', hid; page.evaluate("id => openCaseView(id)", hid[0]); assert 'ไม่ทราบ' in page.inner_text('#cvInfo'); page.click('#cvDismissBtn'); page.evaluate("id => db.collection('pm_cases').doc(id).delete()", hid[0]); page.wait_for_timeout(100)
    page.click('[data-req-accept="req2"]'); assert not page.is_visible('#caseModal') and f['ref'] in page.inner_text('#toast'), "the same code twice is a resend"
    page.evaluate("db.collection('pm_caseRequests').doc('req2').update({ ref: 'P3XD-9H' })"); page.wait_for_timeout(150)
    # somebody else settled it while the form was open: no second case
    page.click('[data-req-accept="req2"]'); page.evaluate("db.collection('pm_caseRequests').doc('req2').update({ status: 'rejected' })"); page.click('#caseSaveBtn'); page.wait_for_timeout(300)
    assert page.evaluate("window.__mockStore['pm_cases'].size") == 1 and not page.is_visible('#caseModal')
    page.evaluate("db.collection('pm_caseRequests').doc('req2').update({ status: 'new' })"); page.wait_for_timeout(150)
    page.click('[data-req-reject="req2"]'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(250)
    assert req('req2')['status'] == 'rejected' and not page.is_visible('#caseRequestPanel')
    # junk: an admin clears everything waiting from one QR, the other customer's report stays
    page.evaluate("""async ([f, k]) => { const r = (id, k) => db.collection('pm_caseRequests').doc(id).set({ ...f, k, waitingAt: id }); for (let i = 0; i < 120; i++) await r('junk' + i, k); await r('zreal', 'other'); }""", [f, k1]); page.wait_for_timeout(300)
    assert page.locator('#caseRequestBody tr').count() == 100 and page.is_visible('#caseRequestFull')
    sign_in('admin1', 'Admin One'); page.click('#casesQrBtn'); page.click(f'[data-form-clear="{k1}"]'); page.click('#confirmModalOkBtn'); page.wait_for_timeout(500); page.click('#caseFormCloseBtn')
    assert page.locator('#caseRequestBody tr').count() == 1 and not page.is_visible('#caseRequestFull') and req('zreal')['status'] == 'new' and req('junk119')['status'] == 'rejected'
    # a plain new case is not tied to the last request
    page.click('#casesCreateBtn'); assert page.input_value('#caseName') == '' and page.evaluate("acceptingRequest") is None; page.click('#caseCancelBtn')
    print('errors:', errors); assert not errors
print('OK')
