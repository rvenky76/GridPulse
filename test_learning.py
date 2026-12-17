import unittest
from learning import fit,apply,errors,experiment
class LearningTests(unittest.TestCase):
    def test_fit(self):
        self.assertEqual(fit([dict(reported=20,actual_households=50,actual_eta=20,estimated_eta=15)]),dict(reporting_rate=.4,eta_offset=5))
    def test_apply(self):
        r=dict(reported=20,estimated_eta=15)
        self.assertEqual(apply([r],dict(reporting_rate=.4,eta_offset=5))[0]['estimated_households'],50)
        self.assertEqual(r['estimated_eta'],15)
    def test_empty(self):
        self.assertIsNone(errors([], 'a','b')['mae'])
        with self.assertRaises(ValueError): fit([])
    def test_overlap(self):
        with self.assertRaises(ValueError): experiment([1],[1])
    def test_holdout(self):
        r=experiment([100],[200]); self.assertEqual(r['holdout_runs'],5)
        self.assertLessEqual(r['holdout_matches'],r['holdout_true'])
    def test_missing_eta(self):
        self.assertIsNone(apply([dict(reported=1,estimated_eta=None)],dict(reporting_rate=.5,eta_offset=3))[0]['estimated_eta'])
