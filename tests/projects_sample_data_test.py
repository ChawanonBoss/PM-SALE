import os, re, sys, datetime, http.server, threading, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import new_page, REPO_ROOT, goto_tab
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory=REPO_ROOT)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"

today = datetime.date.today().isoformat()
with new_page(viewport={"width": 1600, "height": 1000}) as (page, errors):
    page.goto(f"{base}/index.html"); page.wait_for_timeout(500)
    page.evaluate("() => localStorage.setItem('pm-sale-login-ts', String(Date.now()))")
    page.evaluate("() => window.__authListeners[0]({uid:'admin1', email:'admin@a.com', displayName:'Admin One'})"); page.wait_for_timeout(900)
    page.evaluate("""() => { db.runTransaction = async fn => { const writes = []; const tx = { get: ref => ref.get(), update: (ref, d) => writes.push(() => ref.update(d)), set: (ref, d) => writes.push(() => ref.set(d)) }; const r = await fn(tx); for (const w of writes) await w(); return r; }; }""")
    # no customers/companies/warehouse/serviceWarehouse seeded on purpose - the button must create all of that itself
    goto_tab(page, 'projects'); page.wait_for_timeout(300)

    assert page.is_visible('#projectsAddSampleBtn'), "admin sees the sample-data button"
    page.click('#projectsAddSampleBtn'); page.wait_for_timeout(200)
    page.click('#confirmModalOkBtn'); page.wait_for_timeout(1500)

    all_sample = page.evaluate("data.projects.filter(p => p.sample)")
    projects = [p for p in all_sample if p['jobType'] == 'project']
    sales = [p for p in all_sample if p['jobType'] == 'sale']
    assert len(projects) == 5, projects
    assert len(sales) == 5, sales

    for p in projects:
        assert p['name'].startswith('[ตัวอย่าง]')
        assert all(p.get(k) for k in ('docNo', 'contractNo', 'poNo', 'customerId', 'customerName', 'companyId', 'startDate', 'endDate', 'installLocation', 'notes'))
        assert p['warrantyMonths'] == 12
        goods = [it for it in p['items'] if it['kind'] == 'good']
        services = [it for it in p['items'] if it['kind'] == 'service']
        assert len(goods) == 3 and len(services) == 1, p['items']   # richer than the old single-item set, per the "too few when testing" report
        for it in goods:
            assert all(it.get(k) for k in ('part', 'brand', 'name', 'type'))
            assert len(it['serials']) == it['qty']
        assert all(services[0].get(k) for k in ('part', 'brand', 'name', 'type'))
        if 'Wi-Fi' in p['name']: assert p['plan'] == []; continue   # the one without a plan yet
        assert len(p['plan']) == 5 and all(s.get('owner') for s in p['plan'])
        assert p['plan'][0]['start'] == p['startDate'] and p['plan'][-1]['end'] == p['endDate']
        with_subs = [s for s in p['plan'] if s.get('subs')]
        assert len(with_subs) == 2, "some topics carry their own sub-items, not just plain leaves"
        for s in with_subs:
            assert all(sub.get('owner') for sub in s['subs']) and s['done'] == all(sub['done'] for sub in s['subs'])
            assert s['start'] == s['subs'][0]['start'] and s['end'] == s['subs'][-1]['end']
        assert p['installmentNo'] == len(p['deliveries']) < p['installmentTotal'], p
        assert all(d['date'] <= today for d in p['deliveries'])
    # a mix, so the dashboard looks like a system in use
    st = lambda rows: sorted(page.evaluate("ids => ids.map(id => projectStatus(data.projects.find(p => p.id === id)))", [r['id'] for r in rows]))
    assert st(projects) == ['active', 'active', 'ended', 'pending', 'pending'] and st(sales) == ['active', 'active', 'ended', 'ended', 'pending'], (st(projects), st(sales))
    overdue = [l for p in projects for s in p['plan'] for l in (s.get('subs') or [s]) if not l['done'] and l['end'] < today]
    assert len(overdue) == 1, overdue

    for s in sales:
        assert s['name'].startswith('[ตัวอย่าง]')
        assert all(s.get(k) for k in ('docNo', 'poNo', 'customerId', 'customerName', 'companyId', 'startDate', 'endDate'))
        assert not s.get('plan') and not s.get('installmentTotal'), "a sale has no Action Plan / installments"
        goods = [it for it in s['items'] if it['kind'] == 'good']
        services = [it for it in s['items'] if it['kind'] == 'service']
        assert len(goods) == 3 and len(services) == 1, s['items']
        n = 1 if any(it['status'] == 'done' for it in s['items']) else 0
        assert s['photoCounts'] == {'equipment': n, 'install': n}

    sns = [sn for p in all_sample for it in p['items'] for sn in it.get('serials', [])]; assert len(sns) == len(set(sns)), "a serial belongs to one job"
    # cases, appointments and trips come with the set
    cases = page.evaluate("data.cases.map(c => ({ ...c, sla: caseSla(c).state }))")
    assert sorted(c['sla'] for c in cases) == ['closed', 'late', 'ok', 'ok', 'ok', 'soon'], cases
    assert sorted(c['status'] for c in cases) == ['closed', 'doing', 'doing', 'doing', 'new', 'new'] and {c['kind'] for c in cases} == {'Hardware', 'Software'}
    allowed = page.evaluate("fetch('firestore.rules').then(r => r.text())").split("function pmValidCase(d) {")[1].split("])")[0]
    raw = page.evaluate("[...window.__mockStore['pm_cases'].values()]")
    for c in raw:
        assert c['name'].startswith('[ตัวอย่าง] ') and c['assigneeUid'] == 'admin1' and c['customerId'] and c['projectId'] and c['serial'] and re.fullmatch('[A-Z2-9]{4}-[A-Z2-9]{2}', c['docNo'])
        assert all(f"'{k}'" in allowed for k in c), "the published rules refuse any other field"
        job = next(p for p in all_sample if p['id'] == c['projectId']); assert job['customerId'] == c['customerId'] and job['startDate'] <= c['openDate'], (job['name'], c['name'])
    assert len({c['docNo'] for c in raw}) == 6
    assert page.evaluate("data.appointments.length") == 4 and page.evaluate("data.travel.length") == 4
    for t in ('calendar', 'travel', 'cases', 'dashboard'): goto_tab(page, t); page.wait_for_timeout(200)
    # a real case, trip and appointment, plus a trial case and a trial QR on sample records: the sweep below must tell them apart
    page.evaluate("""async () => { const s = data.projects.find(p => p.sample), set = (c, id, d) => db.collection(c).doc(id).set(d);
      const c = { status:'new', openDate: todayStr(), detail:'-', assigneeUid:'admin1', createdBy:'admin1' };
      await set('pm_cases', 'realCase', { ...c, docNo:'AAAA-22', name:'[ตัวอย่าง] ชื่อคล้าย', customerId:'real_c', customerName:'ลูกค้าจริง', projectId:'' });
      await set('pm_cases', 'freeCase', { ...c, docNo:'AAAA-33', name:'พิมพ์เอง', customerId:'', customerName:'ลูกค้าอื่น' });
      await set('pm_cases', 'trialCase', { ...c, docNo:'AAAA-44', name:'ลองเปิดเอง', customerId: s.customerId, customerName: s.customerName, projectId:'', deletedAt:'2026-01-01' });
      // a sample customer / job somebody renamed and went on using, and a sample customer's case on a real job
      await set('pm_customers', 'renC', { name:'ลูกค้าใช้จริง', sample:true, createdBy:'admin1' }); await set('pm_projects', 'renP', { name:'งานใช้จริง', jobType:'project', customerId:'renC', items:[], sample:true, createdBy:'admin1' });
      await set('pm_photos', 'renPh', { projectId:'renP', sample:true }); await set('pm_companies', 'renCo', { name:'บริษัทใช้จริง', sample:true });
      await set('pm_cases', 'renCase', { ...c, docNo:'AAAA-55', name:'เคสจริง', customerId:'renC', customerName:'ลูกค้าใช้จริง', projectId:'renP' });
      await set('pm_cases', 'mixCase', { ...c, docNo:'AAAA-66', name:'เคสงานจริง', customerId: s.customerId, customerName: s.customerName, projectId:'renP' });
      await set('pm_appointments', 'realA', { title:'นัดจริง', date: todayStr(), time:'09:00', mode:'visit', createdBy:'admin1' });
      await set('pm_travelExpenses', 'realT', { name:'เดินทางจริง', date: todayStr(), createdBy:'admin1' });
      for (const [k, pid] of [['trialForm', s.id], ['realForm', 'renP']]){ await set('pm_caseForms', k, { customerName:'x', projectId: pid, projectLabel:'x', open:true }); await db.collection('pm_caseForms').doc(k).collection('serials').doc('h').set({ equip:'x' }); await set('pm_caseRequests', 'r' + k, { k, status:'new' }); } }""")
    goto_tab(page, 'projects'); page.wait_for_timeout(200)

    # 3 sample customers (spread across the 10 sample jobs), the usual throwaway sample company, and both sample warehouses
    sample_customers = page.evaluate("data.customers.filter(c => c.sample && c.id !== 'renC')")
    assert len(sample_customers) == 3, sample_customers
    assert any(c.get('sample') for c in page.evaluate("data.companies")), "no company existed yet, so a throwaway sample one was made"
    assert len(page.evaluate("data.warehouse.filter(w => w.sample)")) == 5
    assert len(page.evaluate("data.serviceWarehouse.filter(s => s.sample)")) == 5

    # "งวดงาน" reads as waiting for the next undelivered installment
    row = page.locator(f'#projectsBody tr:has-text("{projects[0]["name"]}")')
    assert f"รอส่งงวดที่ {projects[0]['installmentNo'] + 1}" in row.inner_text()

    # the "รูปภาพ" page shows real photos, not just a ticked checkbox with nothing behind it
    row.click(); page.click('#prjViewPhotosBtn'); page.wait_for_timeout(400)
    assert page.locator('#photosEquipGrid .photo-item').count() == 1 and page.locator('#photosInstallGrid .photo-item').count() == 1
    first_good = next(it for it in projects[0]['items'] if it['kind'] == 'good')
    assert first_good['brand'] in page.inner_text('#photosEquipGrid')
    page.click('#photosBackBtn'); page.wait_for_timeout(300)
    page.click('#projectCancelBtn'); page.wait_for_timeout(200)   # "กลับ" reopened the read-only view modal (opened from there) - close it before continuing

    # clicking again does not duplicate the set (warehouse/serviceWarehouse guard themselves too, even called a second time)
    page.click('#projectsAddSampleBtn'); page.wait_for_timeout(200)
    assert 'มีข้อมูลตัวอย่างชุดนี้อยู่แล้ว' in page.inner_text('#toast')
    assert len(page.evaluate("data.projects.filter(p => p.sample && p.id !== 'renP')")) == 10
    assert len(page.evaluate("data.warehouse.filter(w => w.sample)")) == 5
    assert len(page.evaluate("data.serviceWarehouse.filter(s => s.sample)")) == 5

    # "ลบข้อมูลตัวอย่างทั้งหมด" sweeps sales, projects, both warehouses, the customers/company it made, AND the real photo rows
    photo_ids = [p['id'] for p in all_sample]
    goto_tab(page, 'trash'); page.wait_for_timeout(300)
    page.click('#deleteSampleDataBtn'); page.wait_for_timeout(200)
    page.click('#confirmModalOkBtn'); page.wait_for_timeout(1000)
    assert page.evaluate("data.projects.filter(p => p.sample && p.id !== 'renP').length") == 0
    assert page.evaluate("data.companies.filter(c => c.sample && c.id !== 'renCo').length") == 0
    assert page.evaluate("data.customers.filter(c => c.sample && c.id !== 'renC').length") == 0
    assert page.evaluate("data.warehouse.filter(w => w.sample).length") == 0
    assert page.evaluate("data.serviceWarehouse.filter(s => s.sample).length") == 0
    left = lambda c: sorted(page.evaluate("async c => (await db.collection(c).get()).docs.map(d => d.id)", c))
    assert left('pm_cases') == ['freeCase', 'mixCase', 'realCase', 'renCase'] and left('pm_customers') == ['renC'] and left('pm_projects') == ['renP'] and left('pm_photos') == ['renPh'] and left('pm_companies') == ['renCo'] and left('pm_appointments') == ['realA'] and left('pm_travelExpenses') == ['realT']
    assert left('pm_caseForms') == ['realForm'] and left('pm_caseRequests') == ['rrealForm']
    subs = page.evaluate("Object.entries(window.__mockStore).filter(([k, m]) => /(updates|serials)$/.test(k) && m.size).map(([k]) => k)")
    assert len(subs) == 1 and 'realForm' in subs[0], subs
    remaining_photos = page.evaluate(f"""async () => {{
      let n = 0;
      for (const id of {photo_ids}) {{
        const snap = await db.collection('pm_photos').where('projectId', '==', id).get();
        n += snap.docs.length;
      }}
      return n;
    }}""")
    assert remaining_photos == 0, "no orphaned pm_photos rows left behind for the deleted sample jobs"

    print("errors:", errors); assert not errors
print("OK")
