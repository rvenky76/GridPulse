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
