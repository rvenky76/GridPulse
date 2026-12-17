import unittest,tempfile,os
from experience import cases,train,estimate,timeline,benchmark,feedback
from integration import Store
class ExperienceTests(unittest.TestCase):
    def test_unknown(self): self.assertIsNone(estimate('unknown',train(),15))
    def test_reproducible(self): self.assertEqual(benchmark(),benchmark())
    def test_restoration(self):
        for c in cases(42):
            for mode in (True,False):
                e=timeline(c,train(),mode); self.assertGreaterEqual(e[-1]['minute'],c['duration']+(20 if c['residual'] else 0))
    def test_residual(self):
        c=dict(next(cases(42)),residual=True); self.assertTrue(any(e['status']=='Follow-up' for e in timeline(c,train())))
    def test_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(os.path.join(d,'db')); c=next(cases(42)); self.assertTrue(feedback(s,c,False,2)['follow_up']); self.assertEqual(len(s.records('customer_feedback')),1)
    def test_delay(self): self.assertLess(benchmark()['proactive']['mean_notification_delay'],benchmark()['reactive']['mean_notification_delay'])
