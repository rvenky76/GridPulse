import unittest
from datetime import datetime, timedelta, timezone
from duplicates import find, parse_place, text_place_score, place_score, THRESHOLD
import evaluate_duplicates as ev

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)

def rep(id, desc, loc, service='Road maintenance', kind='Pothole', hours=2, status='Received', lat=None, lon=None):
    r = dict(id=id, description=desc, location=loc, service=service, kind=kind, status=status, created=(NOW - timedelta(hours=hours)).isoformat())
    if lat is not None: r.update(lat=lat, lon=lon)
    return r

class PlaceTests(unittest.TestCase):
    def test_spelling_variants_match(self):
        for a, b in [('Oak St', 'Oak Street'), ('Maple Dr', 'maple drive'), ('Second Street', '2nd St'), ('Rt 9 & Cherry', 'Route 9 and Cherry')]:
            with self.subTest(a=a): self.assertEqual(text_place_score(a, b), 1.0)

    def test_different_places_do_not_match(self):
        for a, b in [('100 Cedar Lane', '400 Cedar Lane'), ('Main and 5th', 'Main and 6th'), ('Elm Avenue', 'Elm Court'), ('Oak Street', 'Pine Road')]:
            with self.subTest(a=a): self.assertLess(text_place_score(a, b), 0.6)

    def test_generic_labels_are_not_evidence(self):
        self.assertIsNone(parse_place('My current location')); self.assertEqual(text_place_score('My current location', 'My current location'), 0.0)

    def test_gps_overrides_text(self):
        near = (38.6300, -90.4500); far = (38.6420, -90.4700)
        a = dict(location='Oak Street', lat=near[0], lon=near[1]); b = dict(location='Oak Street', lat=far[0], lon=far[1])
        self.assertEqual(place_score(a, b)[0], 0.0)
        self.assertEqual(place_score(a, dict(a))[0], 1.0)

class FindTests(unittest.TestCase):
    def test_finds_reworded_duplicate(self):
        new = rep('n', 'huge pothole by the school', 'Oak Street', hours=0)
        got = find(new, [rep('a', 'Big pothole in front of school', 'Oak St')])
        self.assertEqual([g['id'] for g in got], ['a']); self.assertTrue(got[0]['reasons'])

    def test_hard_checks(self):
        new = rep('n', 'pothole', 'Oak Street', hours=0)
        self.assertEqual(find(new, [rep('a', 'pothole', 'Oak Street', service='Water services', kind='Water leak')]), [])    # other service
        self.assertEqual(find(new, [rep('a', 'tree', 'Oak Street', kind='Road obstruction')]), [])                        # other type
        self.assertEqual(find(new, [rep('a', 'pothole', 'Oak Street', status='Verified')]), [])                           # already repaired
        self.assertEqual(find(new, [rep('a', 'pothole', 'Oak Street', hours=24 * 40)]), [])                               # too old
        self.assertEqual(find(new, [rep('n', 'pothole', 'Oak Street')]), [])                                              # itself

    def test_unknown_type_still_needs_place(self):
        new = rep('n', 'something is broken', 'Oak Street', service='Review required', kind=None, hours=0)
        self.assertEqual(find(new, [rep('a', 'something is broken', 'Pine Road')]), [])
        self.assertEqual(len(find(new, [rep('a', 'something is broken', 'Oak St')])), 1)

    def test_unknown_type_needs_similar_wording(self):
        # Found by the journey simulator: an unclassified report linked to an unrelated one on the same street.
        new = rep('n', 'A ladder fell off a truck and is in the highway lane.', 'Hickory Ln', service='Review required', kind=None, hours=0)
        old = rep('a', 'A water main burst and the street is flooding.', 'Hickory Lane', service='Water services', kind='Water main break')
        self.assertEqual(find(new, [old]), [])

    def test_best_first_and_scores_in_range(self):
        new = rep('n', 'pothole near school', 'Oak Street', hours=0)
        got = find(new, [rep('a', 'pothole', 'Oak Street'), rep('b', 'pothole near the school', 'Oak Street')])
        self.assertEqual(got[0]['id'], 'b'); self.assertTrue(all(THRESHOLD <= g['score'] <= 1 for g in got))

class EvaluationTests(unittest.TestCase):
    def test_new_detector_beats_exact_match_rule_on_test_set(self):
        t = ev.evaluate()['test']
        self.assertGreater(t['new_detector']['recall'], t['old_rule']['recall'])
        self.assertGreaterEqual(t['new_detector']['precision'], 0.8)

if __name__ == '__main__': unittest.main()
