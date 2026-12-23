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
