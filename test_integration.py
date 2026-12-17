import unittest,tempfile
from pathlib import Path
from integration import run,Store,approved_parameters,encode
class IntegrationTests(unittest.TestCase):
    def test_reproducible(self): self.assertEqual(encode(run()),encode(run()))
    def test_all_scenarios(self):
        for s in ('mixed','nearby','widespread','delayed','missing'):
            r=run(scenario=s); self.assertEqual(len(r['homes']),800); self.assertTrue(r['predictions']); self.assertTrue(all('truth' not in x for x in r['groups']))
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db'; s=Store(path); r=run(); s.persist(r); s.persist(r); self.assertEqual(len(Store(path).records('run')),1)
    def test_notifications(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/'db'); r=run(scenario='nearby'); i=r['predictions'][0]['incident']; self.assertFalse(r['passed']); x=s.notify(r,i,'Detected','SMS'); self.assertIn('withheld',x['body']); s.notify(r,i,'Detected','SMS'); self.assertEqual(len(s.records('notification')),1)
            with self.assertRaises(ValueError): s.notify(r,i,'Restored','SMS',confirmed=True)
    def test_calibration(self):
        p=approved_parameters(dict(improved={'eta':True},parameters={'reporting_rate':.5,'eta_offset':2})); a=run(); b=run(calibration=p)
        for x,y in zip(a['predictions'],b['predictions']):
            self.assertEqual(x['estimated_households'],y['estimated_households']); self.assertEqual(x['crew'],y['crew'])
            if x['eta_minutes'] is not None: self.assertAlmostEqual(y['eta_minutes'],x['eta_minutes']+2)
if __name__=='__main__': unittest.main()
