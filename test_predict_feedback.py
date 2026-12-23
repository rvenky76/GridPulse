import unittest
from pathlib import Path
from feedback_themes import themes
import repair_history

class FeedbackThemeTests(unittest.TestCase):
    def test_examples(self):
        self.assertIn('slow or missing updates', themes('I had to call three times before anyone gave me an update'))
        self.assertIn('repeated or duplicate reports', themes('I reported the same pothole three times'))
        self.assertIn('not actually fixed', themes('The signal was marked fixed but it is still broken'))
        self.assertIn('water safety', themes('Water is back but it looks brown, is it safe to drink?'))
        self.assertIn('positive', themes('Thanks, that was quick'))

    def test_unresolved_answer_always_flagged(self):
        self.assertIn('not actually fixed', themes('', resolved=False, rating=3))

    def test_low_rating_without_reason(self):
        self.assertEqual(themes('', resolved=True, rating=1), ['unhappy, no reason given'])
        self.assertEqual(themes('', resolved=True, rating=4), [])

    def test_restored_lights_came_back_not_flagged_as_unfixed(self):
        t = themes('Crew restored power quickly, but update arrived late after lights came back.', resolved=True, rating=3)
        self.assertNotIn('not actually fixed', t)

class RepairHistoryTests(unittest.TestCase):
    def test_every_type_has_history_and_a_source(self):
        for service in ('Electricity', 'Road maintenance', 'Traffic infrastructure', 'Water services'):
            hist, source = repair_history.history(service)
            for kind, vals in hist.items():
                self.assertGreaterEqual(len(vals), 20); self.assertEqual(vals, sorted(vals)); self.assertIn(kind, source)

    def test_electricity_stays_synthetic(self):
        _, source = repair_history.history('Electricity')
        self.assertTrue(all(s == 'synthetic demo history' for s in source.values()))

    @unittest.skipUnless(repair_history.FILE.exists(), 'real 311 history not built')
    def test_real_history_used_for_city_types(self):
        _, source = repair_history.history('Road maintenance')
        self.assertIn('311', source['Pothole'])

    @unittest.skipUnless(repair_history.FILE.exists(), 'real 311 history not built')
    def test_evaluation_runs(self):
        import evaluate_predict
        r = evaluate_predict.run()
        self.assertTrue(r['by_type'])
        self.assertTrue(0 <= r['overall_coverage']['real_311'] <= 1)
        for kind, row in r['by_type'].items():
            lo, hi = row['actual_iqr_days']
            self.assertLessEqual(lo, row['median_actual_days'], kind)
            self.assertGreaterEqual(hi, row['median_actual_days'], kind)

if __name__ == '__main__': unittest.main()
