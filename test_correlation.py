import unittest
from data_generator import generate
from correlation import detect,correlate
from evaluation import evaluate
class Tests(unittest.TestCase):
    def test_detection(self):
        for t in ['No electricity','Lights went out','Everything went dark']: self.assertTrue(detect(t))
        for t in ['Power is back','No outage here','How to report a power outage?']: self.assertFalse(detect(t))
    def test_reproducible(self): self.assertEqual(generate(42),generate(42))
    def test_accounts(self): self.assertEqual(len(generate()[0]),800)
    def test_no_truth_leak(self):
        _,r=generate(); a=correlate(r); b=correlate([dict(x,truth='changed') for x in r]); self.assertEqual([x['incident'] for x in a],[x['incident'] for x in b])
    def test_missing(self): self.assertTrue(any(x['incident']=='Review' for x in correlate(generate(42,'missing')[1])))
    def test_metrics(self):
        for s in ['mixed','nearby','widespread','delayed','missing']:
            _,r=generate(42,s); m=evaluate(r,correlate(r)); self.assertTrue(0<=m['grouping']['f1']<=1)
if __name__=='__main__': unittest.main()
