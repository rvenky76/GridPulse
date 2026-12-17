import unittest
import services as s
class ServiceTests(unittest.TestCase):
    def test_reproducible(self):
        for service in s.SERVICES: self.assertEqual(list(s.cases(service,42)),list(s.cases(service,42)))
    def test_verified_only_after_repair(self):
        for service in s.SERVICES:
            for r in s.cases(service,42):
                for mode in (True,False):
                    ev=s.timeline(r,s.train(service),mode)
                    self.assertGreaterEqual(ev[-1]['minute'],r['duration']+(30 if r['residual'] else 0))
    def test_unknown_estimate(self): self.assertIsNone(s.estimate('unknown',{},15))
    def test_priority(self): self.assertEqual(s.priority({'kind':'Signal outage'}),'Urgent assessment')
    def test_benchmark(self): self.assertEqual(len(s.benchmark()),8)
