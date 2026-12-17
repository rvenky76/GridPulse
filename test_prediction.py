import unittest
from simulation import simulate,validate
from correlation import correlate
from prediction import predict

class PredictionTests(unittest.TestCase):
    def test_scenarios(self):
        for scenario in ['mixed','nearby','widespread','delayed','missing']:
            h,r,c,t,truth,conditions=simulate(42,scenario); g=correlate(r)
            p=predict(h,g,c,t)
            self.assertTrue(all(x['reported_households']<=x['estimated_households']<=800 for x in p))
            assigned=[x['crew'] for x in p if x['crew']]
            self.assertEqual(len(assigned),len(set(assigned)))
            self.assertTrue(all(x['eta_minutes']>=0 for x in p if x['crew']))
            self.assertLessEqual(validate(p,g,truth,c,conditions,t)[1]['coverage'],1)
    def test_empty(self):
        h,r,c,t,_,_=simulate(); self.assertEqual(predict(h,[],c,t),[])
    def test_no_crews(self):
        h,r,c,t,_,_=simulate(); self.assertTrue(all(x['eta_minutes'] is None for x in predict(h,correlate(r),[],t)))
    def test_invalid_rate(self):
        h,r,c,t,_,_=simulate(); self.assertRaises(ValueError,predict,h,[],c,t,0)
    def test_no_label_dependency(self):
        h,r,c,t,_,_=simulate(); g=correlate(r); self.assertEqual(predict(h,g,c,t),predict(h,[{k:v for k,v in x.items() if k!='truth'} for x in g],c,t))
