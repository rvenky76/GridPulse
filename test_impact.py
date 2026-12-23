import unittest
from datetime import datetime, timedelta, timezone
import impact

NOW = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)
DEPTS = {'Electricity': 'Electric utility', 'Road maintenance': 'Public works', 'Traffic infrastructure': 'Traffic operations', 'Water services': 'Water utility'}

def rep(id, kind, service, lat=None, lon=None, loc='Somewhere', hours=1, status='Received', emergency=False):
    r = dict(id=id, kind=kind, service=service, location=loc, status=status, created=(NOW - timedelta(hours=hours)).isoformat(),
             safety=dict(emergency=emergency))
    if lat is not None: r.update(lat=lat, lon=lon)
    return r

def one_crew(team='Electric utility'): return [dict(id='X1', team=team, lat=38.63, lon=-90.25, on_shift=True)]

class GroupTests(unittest.TestCase):
    def test_nearby_outages_join_one_incident(self):
        a = rep('a', 'Power outage', 'Electricity', 38.6300, -90.2500); b = rep('b', 'Power outage', 'Electricity', 38.6325, -90.2500, hours=2)
        self.assertEqual(len(impact.group([a, b])), 1)           # about 280 m apart, area radius 600 m

    def test_point_problems_need_to_be_closer(self):
        a = rep('a', 'Pothole', 'Road maintenance', 38.6300, -90.2500); b = rep('b', 'Pothole', 'Road maintenance', 38.6325, -90.2500)
        self.assertEqual(len(impact.group([a, b])), 2)           # 280 m is more than the 150 m point radius

    def test_related_types_join(self):
        a = rep('a', 'Water main break', 'Water services', 38.63, -90.25); b = rep('b', 'Water outage', 'Water services', 38.631, -90.25)
        self.assertEqual(len(impact.group([a, b])), 1)

    def test_old_outage_reports_do_not_join(self):
        a = rep('a', 'Power outage', 'Electricity', 38.63, -90.25, hours=30); b = rep('b', 'Power outage', 'Electricity', 38.63, -90.25)
        self.assertEqual(len(impact.group([a, b])), 2)           # 12-hour window for sudden outages

    def test_other_service_and_closed_reports_never_join(self):
        a = rep('a', 'Power outage', 'Electricity', 38.63, -90.25); b = rep('b', 'Signal outage', 'Traffic infrastructure', 38.63, -90.25)
        c = rep('c', 'Power outage', 'Electricity', 38.63, -90.25, status='Verified')
        g = impact.group([a, b, c]); self.assertEqual(len(g), 2); self.assertNotIn('c', [r['id'] for rows in g.values() for r in rows])

    def test_place_names_used_without_gps(self):
        a = rep('a', 'Pothole', 'Road maintenance', loc='Oak St & 5th'); b = rep('b', 'Pothole', 'Road maintenance', loc='Oak Street and 5th Street')
        self.assertEqual(len(impact.group([a, b])), 1)

class PriorityTests(unittest.TestCase):
    def test_more_reports_raise_priority(self):
        one = impact.priority([rep('a', 'Power outage', 'Electricity')], NOW)
        many = impact.priority([rep(str(i), 'Power outage', 'Electricity') for i in range(5)], NOW)
        self.assertGreater(many['score'], one['score']); self.assertEqual(many['households'], 10)
        self.assertTrue(any('5 reports' in x for x in many['reasons']))

    def test_emergency_raises_priority(self):
        base = impact.priority([rep('a', 'Pothole', 'Road maintenance')], NOW)['score']
        self.assertEqual(impact.priority([rep('a', 'Pothole', 'Road maintenance', emergency=True)], NOW)['score'], base + 30)

    def test_score_capped_and_levels(self):
        rows = [rep(str(i), 'Transformer failure', 'Electricity', emergency=True, hours=200) for i in range(40)]
        p = impact.priority(rows, NOW); self.assertEqual(p['score'], 100); self.assertEqual(p['level'], 'Critical')
        self.assertEqual(impact.priority([rep('a', 'Streetlight failure', 'Traffic infrastructure')], NOW)['level'], 'Low')

class CrewTests(unittest.TestCase):
    def test_higher_priority_served_first_and_queue_adds_time(self):
        hi = rep('hi', 'Power outage', 'Electricity', 38.63, -90.25, emergency=True)
        lo = rep('lo', 'Power outage', 'Electricity', 38.70, -90.30)
        a = impact.analyze([lo, hi], one_crew(), NOW, DEPTS)
        self.assertEqual(a['hi']['queue_position'], 1); self.assertEqual(a['lo']['queue_position'], 2)
        self.assertGreaterEqual(a['lo']['arrival_min'], a['hi']['finish_min'])

    def test_two_crews_work_in_parallel(self):
        r1 = rep('r1', 'Power outage', 'Electricity', 38.63, -90.25); r2 = rep('r2', 'Power outage', 'Electricity', 38.70, -90.30)
        crews = one_crew() + [dict(id='X2', team='Electric utility', lat=38.70, lon=-90.30, on_shift=True)]
        a = impact.analyze([r1, r2], crews, NOW, DEPTS)
        self.assertEqual({a['r1']['crew'], a['r2']['crew']}, {'X1', 'X2'}); self.assertLess(a['r2']['arrival_min'], 60)

    def test_no_crew_on_shift(self):
        a = impact.analyze([rep('a', 'Pothole', 'Road maintenance')], [dict(one_crew('Public works')[0], on_shift=False)], NOW, DEPTS)
        self.assertIsNone(a['a']['arrival_min']); self.assertIn('No Public works crew', a['a']['note'])

    def test_review_and_in_progress(self):
        a = impact.analyze([rep('r', None, 'Review required'), rep('p', 'Pothole', 'Road maintenance', status='In progress')],
                           one_crew('Public works'), NOW, DEPTS)
        self.assertIsNone(a['r']['arrival_min']); self.assertEqual(a['p']['arrival_min'], 0)

    def test_grouped_reports_share_one_crew_visit(self):
        rows = [rep(str(i), 'Power outage', 'Electricity', 38.63, -90.25 + i * 0.0005) for i in range(3)]
        a = impact.analyze(rows, one_crew(), NOW, DEPTS)
        self.assertEqual(len({a[str(i)]['incident'] for i in range(3)}), 1); self.assertEqual(a['0']['queue_position'], 1)

    def test_no_gps_uses_fixed_travel(self):
        a = impact.analyze([rep('a', 'Pothole', 'Road maintenance', loc='Elm Ave')], one_crew('Public works'), NOW, DEPTS)
        self.assertEqual(a['a']['arrival_min'], impact.DISPATCH_MIN + impact.NO_GPS_TRAVEL_MIN)

    def test_west_county_crew_serves_chesterfield_quickly(self):
        r = rep('w', 'Power outage', 'Electricity', 38.6266, -90.5202)
        a = impact.analyze([r], impact.default_crews(), NOW, DEPTS)
        self.assertIn(a['w']['crew'], {'E1', 'E2'})
        self.assertLessEqual(a['w']['arrival_min'], 30)

    def test_critical_facility_proximity_boosts_priority(self):
        far = rep('f', 'Water main break', 'Water services', 38.6300, -90.2500)
        near_hosp = rep('h', 'Water main break', 'Water services', 38.6546, -90.4486)
        pf = impact.priority([far], NOW)
        ph = impact.priority([near_hosp], NOW)
        self.assertIsNotNone(ph['facility'])
        self.assertEqual(ph['score'], pf['score'] + 15)

    def test_category_conflict_holds_crew_until_reviewed(self):
        conflict_rep = rep('c', None, 'Water services', 38.6742, -90.4430)
        a = impact.analyze([conflict_rep], impact.default_crews(), NOW, DEPTS)
        self.assertIsNone(a['c']['crew'])
        self.assertIsNone(a['c']['arrival_min'])

if __name__ == '__main__': unittest.main()
