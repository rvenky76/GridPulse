import unittest,tempfile
from pathlib import Path
from fastapi.testclient import TestClient
import mobile_api as m
class MobileTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();m.DB=str(Path(self.tmp.name)/'test.db');self.c=TestClient(m.app)
 def tearDown(self):self.tmp.cleanup()
 def report(self):return self.c.post('/api/reports',json={'description':'Large pothole','location':'Demo road'}).json()
 def test_shell(self):self.assertEqual(self.c.get('/').status_code,200)
 def test_pwa_manifest_icons_are_served(self):
  manifest=self.c.get('/manifest.json')
  self.assertEqual(manifest.status_code,200)
  data=manifest.json()
  self.assertEqual(data['display'],'standalone')
  self.assertEqual(data['start_url'],'/')
  icons=data['icons']
  sizes={icon.get('sizes') for icon in icons}
  self.assertTrue({'any','192x192','512x512'}.issubset(sizes))
  raster_icons={icon['sizes']:icon for icon in icons if icon['src'].endswith('.png')}
  self.assertEqual(raster_icons['192x192']['src'],'/icon-192.png')
  self.assertEqual(raster_icons['512x512']['src'],'/icon-512.png')
  for icon in icons:
   response=self.c.get(icon['src'])
   self.assertEqual(response.status_code,200)
   self.assertTrue(response.headers['content-type'].startswith(icon['type']))
   if icon['src']=='/icon.svg': self.assertIn('width="512" height="512"',response.text)
 def test_service_worker_precaches_app_icons(self):
  worker=self.c.get('/sw.js').text
  self.assertIn('/icon.svg',worker)
  self.assertIn('/icon-192.png',worker)
  self.assertIn('/icon-512.png',worker)
 def test_android_install_prompt_is_wired(self):
  shell=self.c.get('/').text
  script=self.c.get('/app.js').text
  config=self.c.get('/capacitor-config.js').text
  self.assertIn('id="install-app"',shell)
  self.assertIn("beforeinstallprompt",script)
  self.assertIn('http://127.0.0.1:8000',config)
  self.assertIn('API_BASE + \'/api/\'',script)
 def test_capacitor_api_origin_is_allowed_for_preflight(self):
  response=self.c.options('/api/reports',headers={
   'Origin':'https://localhost',
   'Access-Control-Request-Method':'POST',
   'Access-Control-Request-Headers':'content-type',
  })
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.headers.get('access-control-allow-origin'),'https://localhost')
  self.assertIn('POST',response.headers.get('access-control-allow-methods',''))
 def test_untrusted_web_origin_is_not_allowed(self):
  response=self.c.options('/api/reports',headers={
   'Origin':'https://untrusted.example',
   'Access-Control-Request-Method':'POST',
   'Access-Control-Request-Headers':'content-type',
  })
  self.assertNotIn('access-control-allow-origin',response.headers)
 def test_classification(self):self.assertEqual(self.report()['kind'],'Pothole')
 def test_duplicate(self):self.report();self.assertEqual(len(self.report()['candidate_ids']),1)
 def test_verification(self):
  id=self.report()['id'];self.assertEqual(self.c.post(f'/api/reports/{id}/update',json={'status':'Verified'}).status_code,400)
 def test_feedback(self):
  id=self.report()['id'];self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True});r=self.c.post(f'/api/reports/{id}/feedback',json={'resolved':False,'rating':2});self.assertEqual(r.json()['status'],'Follow-up')
 def test_assessment(self):
  id=self.report()['id'];r=self.c.post(f'/api/reports/{id}/update',json={'status':'Assessed'});self.assertIsNotNone(r.json()['estimate'])

 def test_dashboard_sees_and_updates_citizen_report(self):
  id=self.report()['id']
  with m.connect() as c:
   self.assertIn(id,[x['id'] for x in m.all_reports(c)])
   m.apply_update(c,id,'Assessed',None,False,'Operations dashboard update')
  r=self.c.get(f'/api/reports/{id}').json()
  self.assertEqual(r['status'],'Assessed');self.assertIn('Operations dashboard update',r['updates'][-1])
 def test_table_has_queryable_columns(self):
  import sqlite3
  id=self.report()['id']
  with m.connect() as c:
   row=c.execute('SELECT service,status FROM incidents WHERE id=?',(id,)).fetchone()
  self.assertEqual((row['service'],row['status']),('Road maintenance','Received'))
 def test_backward_transition_rejected(self):
  id=self.report()['id'];self.c.post(f'/api/reports/{id}/update',json={'status':'In progress'})
  self.assertEqual(self.c.post(f'/api/reports/{id}/update',json={'status':'Assessed'}).status_code,400)
 def test_followup_can_be_reopened(self):
  id=self.report()['id'];self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True})
  self.c.post(f'/api/reports/{id}/feedback',json={'resolved':False,'rating':2})
  self.assertEqual(self.c.post(f'/api/reports/{id}/update',json={'status':'In progress'}).json()['status'],'In progress')
 def test_missing_report_404_and_connection_closed(self):
  self.assertEqual(self.c.get('/api/reports/nope').status_code,404)
  with m.connect() as c: pass
  with self.assertRaises(Exception): c.execute('SELECT 1')
 def test_ai_fields_and_review_assignment(self):
  r=self.report();self.assertIn('confidence',r['ai']);self.assertFalse(r['ai']['review'])
  u=self.c.post('/api/reports',json={'description':'hello how are you','location':'Demo road'}).json()
  self.assertEqual(u['service'],'Review required');self.assertIsNone(u['kind'])
  done=self.c.post(f"/api/reports/{u['id']}/update",json={'status':'Assessed','kind':'Pothole'}).json()
  self.assertEqual((done['service'],done['kind'],done['department']),('Road maintenance','Pothole','Public works'))
 def test_emergency_report_is_flagged(self):
  r=self.c.post('/api/reports',json={'description':'There is a downed power line across the road','location':'Demo road'}).json()
  self.assertTrue(r['safety']['emergency']);self.assertIn('911',r['updates'][-1])
  self.assertFalse(self.report()['safety']['emergency'])
 def test_live_safety_check_endpoint(self):
  self.assertTrue(self.c.post('/api/safety',json={'text':'I smell gas'}).json()['emergency'])
  self.assertFalse(self.c.post('/api/safety',json={'text':'big pothole'}).json()['emergency'])
 def test_duplicate_found_despite_different_spelling(self):
  self.c.post('/api/reports',json={'description':'Huge pothole in front of the school','location':'Oak St & 5th'})
  r=self.c.post('/api/reports',json={'description':'pothole by the school entrance','location':'Oak Street and 5th Street'}).json()
  self.assertEqual(len(r['duplicates']),1);self.assertEqual(r['candidate_ids'],[r['duplicates'][0]['id']]);self.assertTrue(r['duplicates'][0]['reasons'])
 def test_different_street_is_not_a_duplicate(self):
  self.c.post('/api/reports',json={'description':'Big pothole','location':'Oak Street'})
  self.assertEqual(self.c.post('/api/reports',json={'description':'Big pothole','location':'Elm Avenue'}).json()['candidate_ids'],[])
 def test_repaired_report_is_not_suggested_as_duplicate(self):
  first=self.report();self.c.post(f"/api/reports/{first['id']}/update",json={'status':'Verified','verified':True})
  self.assertEqual(self.report()['candidate_ids'],[])
 def test_nearby_outages_raise_priority_and_get_crew_eta(self):
  body={'description':'Our whole block lost power','location':'Maple Drive','lat':38.63,'lon':-90.25}
  first=self.c.post('/api/reports',json=body).json()
  second=self.c.post('/api/reports',json=dict(body,lat=38.631)).json()
  self.assertEqual(second['impact']['reports'],2);self.assertGreater(second['impact']['score'],first['impact']['score'])
  self.assertIsNotNone(second['impact']['arrival_min']);self.assertEqual(second['impact']['team'],'Electric utility')
  q=self.c.get('/api/queue').json();self.assertEqual(len(q),1);self.assertEqual(q[0]['reports'],2)
 def test_crew_shift_changes_eta(self):
  r=self.report()
  for c in [c for c in self.c.get('/api/crews').json() if c['team']=='Public works']:
   self.c.post(f"/api/crews/{c['id']}",json={'on_shift':False})
  self.assertIsNone(self.c.get(f"/api/reports/{r['id']}").json()['impact']['arrival_min'])
  self.assertEqual(self.c.post('/api/crews/NOPE',json={'on_shift':True}).status_code,404)
 def test_my_current_location_resolves_to_intersection_and_gps(self):
  r=self.c.post('/api/reports',json={'description':'No power on our street','location':'My current location'}).json()
  self.assertNotEqual(r['location'].lower(),'my current location')
  self.assertIsNotNone(r['lat']);self.assertIsNotNone(r['lon'])
  g=self.c.get('/api/geocode?lat=38.6266&lon=-90.5202').json()
  self.assertIn('Baxter',g['location'])
 def test_typical_iqr_window_narrower_than_tail_bound(self):
  id=self.report()['id']
  r=self.c.post(f'/api/reports/{id}/update',json={'status':'Assessed'}).json()
  self.assertIsNotNone(r['typical_estimate']);self.assertIsNotNone(r['estimate'])
  self.assertGreaterEqual(r['typical_estimate'][0],r['estimate'][0])
  self.assertLessEqual(r['typical_estimate'][1],r['estimate'][1])
 def test_sms_low_bandwidth_ingestion(self):
  res=self.c.post('/api/sms',json={'body':'Downed sparking power line @ Baxter Rd & Clayton Rd'}).json()
  self.assertLessEqual(len(res['sms_reply']),160)
  self.assertIn('911',res['sms_reply'])
  self.assertEqual(res['report']['channel'],'sms')
  self.assertGreaterEqual(len(self.c.get('/api/reports').json()),1)
 def test_one_tap_neighbor_confirm_increases_impact(self):
  base=self.c.post('/api/reports',json={'description':'Our whole block lost power','location':'Baxter Rd & Clayton Rd, Chesterfield','lat':38.6266,'lon':-90.5202}).json()
  up=self.c.post(f"/api/reports/{base['id']}/confirm").json()
  self.assertEqual(up['impact']['reports'],2)
  self.assertEqual(up['impact']['households'],4)
  self.assertGreater(up['impact']['score'],base['impact']['score'])
 def test_deduplicated_updates_and_post_verification_lock(self):
  id=self.report()['id']
  r1=self.c.post(f'/api/reports/{id}/update',json={'status':'Assessed'}).json()
  r2=self.c.post(f'/api/reports/{id}/update',json={'status':'Assessed'}).json()
  self.assertEqual(r1['updates'],r2['updates'])
  r3=self.c.post(f'/api/reports/{id}/update',json={'status':'In progress'}).json()
  self.assertIsNotNone(r3['typical_estimate'])
  self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True})
  self.c.post(f'/api/reports/{id}/feedback',json={'resolved':True,'rating':5,'comment':'Fixed fast!'})
  self.assertEqual(self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True}).status_code,400)
 def test_photo_attachment_and_landmarks_typeahead(self):
  lms=self.c.get('/api/landmarks').json()
  self.assertGreaterEqual(len(lms),10)
  r=self.c.post('/api/reports',json={'description':'Sparking wire on street','location':lms[0]['location'],'photo':'data:image/jpeg;base64,/9j/4AAQ','photo_label':'wire.jpg'}).json()
  self.assertEqual(r['photo_label'],'wire.jpg')
  self.assertTrue(r['photo'].startswith('data:image/'))
 def test_one_click_demo_reset_endpoint(self):
  res=self.c.post('/api/demo/reset').json()
  self.assertTrue(res['ok'])
  self.assertGreaterEqual(res['reports'],20)
  self.assertGreaterEqual(res['active_incidents'],5)
 def test_reopened_followup_resets_feedback_on_second_repair(self):
  id=self.report()['id']
  self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True})
  fb1=self.c.post(f'/api/reports/{id}/feedback',json={'resolved':False,'rating':2,'comment':'Still broken'}).json()
  self.assertEqual(fb1['status'],'Follow-up');self.assertFalse(fb1['verified'])
  second=self.c.post(f'/api/reports/{id}/update',json={'status':'Verified','verified':True}).json()
  self.assertEqual(second['status'],'Verified');self.assertTrue(second['verified'])
  self.assertIsNone(second['feedback'])
  self.assertEqual(len(second['feedback_history']),1)
