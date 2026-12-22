import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page, serve_repo, goto_tab

# The customers' problem form (report.html) and what staff do with it. FORM_SHOTS=<folder> also saves screenshots.
OUT = os.environ.get('FORM_SHOTS')
KEY = 'AbCdEfGhIjKlMnOpQr12'
NAME = 'โรงพยาบาล ก <b>x</b>'
TX_SHIM = """() => { db.runTransaction = async fn => { const w = [];
  const r = await fn({ get: ref => ref.get(), update: (ref, d) => w.push(() => ref.update(d)), set: (ref, d) => w.push(() => ref.set(d)) });
  for (const f of w) await f(); return r; }; }"""

with serve_repo() as base, new_page(viewport={"width": 390, "height": 844}) as (page, errors):
    shot = lambda n: OUT and page.screenshot(path=os.path.join(OUT, n + '.png'), full_page=True)
    # ---- the public page ----
    sent, reply = [], {'status': 200, 'form': 200, 'open': True}
    def firestore(route):
        if route.request.method == 'GET':
            assert route.request.url.split('?')[0].endswith('/pm_caseForms/' + KEY)
            if reply['form'] == 0: return route.abort()
            return route.fulfill(status=reply['form'], content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'fields': {'customerName': {'stringValue': NAME}, 'open': {'booleanValue': reply['open']}}}))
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
    page.click('#send'); assert all(page.is_visible(f'#{i}Err') for i in ('contactName', 'phone', 'name', 'detail')) and page.evaluate("document.activeElement.id") == 'contactName' and page.locator('[aria-invalid=true]').count() == 4, 'every empty field says so'
    vals = {'contactName': 'คุณเอ', 'phone': '1234', 'name': 'เน็ตใช้ไม่ได้', 'detail': 'ไฟไม่ติด\n<img src=x onerror="window.__pwned=1">', 'equip': 'SN-42'}
    for k, v in vals.items(): page.fill('#' + k, v)
    assert page.locator('[aria-invalid=true]').count() == 1, 'a fixed field loses its message'
    page.click('#send'); assert 'เบอร์โทร' in page.inner_text('#phoneErr') and page.evaluate("document.activeElement.id") == 'phone' and not page.is_visible('#nameErr') and not sent
    page.fill('#phone', '02-000-0000'); vals['phone'] = '02-000-0000'; shot('form')
    wait = lambda: page.wait_for_selector('#send:enabled')   # not wait_for_function: the page's CSP forbids eval
    reply['status'] = 403; page.click('#send'); wait(); assert 'ปิดรับเรื่อง' in page.inner_text('#err') and page.input_value('#name') == vals['name'], "typed text is kept"
    reply['status'] = 0; page.click('#send'); wait(); assert 'อินเทอร์เน็ต' in page.inner_text('#err')
    reply['status'] = 200; page.click('#send'); page.wait_for_selector('#donePage:visible'); shot('done')
    bodies = [json.loads(r.post_data) for r in sent]; w = bodies[-1]['writes'][0]
    f = {k: v['stringValue'] for k, v in w['update']['fields'].items()}
    assert set(f) == {*vals, 'customerName', 'k', 'ref', 'status'} and f['customerName'] == NAME and all(f[k] == v for k, v in vals.items()) and f['k'] == KEY and f['status'] == 'new'
    assert w['updateTransforms'] == [{'fieldPath': p, 'setToServerValue': 'REQUEST_TIME'} for p in ('at', 'waitingAt')] and w['currentDocument'] == {'exists': False} and len(bodies[-1]['writes']) == 1
    ids = [b['writes'][0]['update']['name'].split('/')[-1] for b in bodies]
    assert len(set(ids)) == 3 and all(len(i) == 20 and i.isalnum() for i in ids) and '/pm_caseRequests/' in w['update']['name']
    assert page.inner_text('#refText') == f['ref'] and len({b['writes'][0]['update']['fields']['ref']['stringValue'] for b in bodies}) == 1, "a retry keeps its reference"
    page.click('#again'); assert page.input_value('#name') == ''
    for k, v in vals.items(): page.fill('#' + k, v)
    page.evaluate("document.getElementById('website').value = 'spam'"); page.click('#send'); page.wait_for_selector('#donePage:visible'); assert len(sent) == 3, "honeypot sends nothing"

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
      await db.collection('pm_customers').doc('c1').set({ name: 'เทศบาล ข', createdBy: 'u1' }); }""")
    sign_in('u1', 'สมชาย')
    page.click('#casesQrBtn'); page.wait_for_timeout(100); assert 'ยังไม่มี QR' in page.inner_text('#caseFormBody') and not page.is_visible('#caseFormShare')
    assert page.locator('#caseFormCustomerList option').count() == 1
    page.fill('#caseFormCustomer', NAME); page.click('#caseFormCreateBtn'); page.wait_for_selector('#caseFormShare:visible')
    (k1, d1), = forms().items(); assert len(k1) == 20 and k1.isalnum() and set(d1) == {'customerName', 'open', 'createdAt'} and d1['customerName'] == NAME and d1['open'] is True
    assert page.input_value('#caseFormLink') == f"{base}/report.html#k={k1}" and page.inner_text('#caseFormName') == NAME and page.locator('#caseFormBody b').count() == 0
    page.fill('#caseFormCustomer', 'เทศบาล ข'); page.click('#caseFormCreateBtn'); page.wait_for_timeout(250); assert len(forms()) == 2 and page.inner_text('#caseFormName') == 'เทศบาล ข'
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
    page.click('[data-req-accept="req1"]')
    assert page.input_value('#caseName') == vals['name'] and page.input_value('#caseCustomer') == NAME and page.input_value('#caseContact') == 'คุณเอ 02-000-0000' and page.input_value('#caseChannel') == 'แบบฟอร์มลูกค้า'
    assert 'SN-42' in page.input_value('#caseDetail') and f['ref'] in page.input_value('#caseDetail'); shot('accept')
    page.click('#caseSaveBtn'); page.wait_for_timeout(300)
    cases = page.evaluate("[...window.__mockStore['pm_cases'].entries()].map(([id, d]) => ({ id, ...d }))")
    r = req('req1'); assert len(cases) == 1 and r['status'] == 'accepted' and r['caseId'] == cases[0]['id'] and r['handledBy'] == 'u1' and 'waitingAt' not in r and r['detail'] == vals['detail']
    assert cases[0]['docNo'].endswith('-001') and cases[0]['channel'] == 'แบบฟอร์มลูกค้า' and page.locator('#caseRequestBody tr').count() == 1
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
