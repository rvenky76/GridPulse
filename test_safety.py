import unittest
from safety import check

class SafetyTests(unittest.TestCase):
    def types(self, text): return {h['type'] for h in check(text)['hazards']}

    def test_dangerous_reports_flagged(self):
        cases = {
            'There is a downed power line across the road': 'power_line',
            'A wire fell on my car and is sparking': 'power_line',
            'Live wires hanging low over the sidewalk': 'power_line',
            'The transformer is on fire': 'power_line',
            'I smell gas near the intersection': 'gas',
            'strong gas odor outside the school': 'gas',
            'Smoke is coming from the manhole': 'fire',
            'Someone is hurt, a car crashed into the pole': 'injury',
            'The road is flooded and cars are stuck': 'flood',
            'A sinkhole opened in the street': 'collapse',
        }
        for text, kind in cases.items():
            with self.subTest(text=text):
                self.assertTrue(check(text)['emergency']); self.assertIn(kind, self.types(text))

    def test_ordinary_reports_not_flagged(self):
        for text in ['Big pothole near the school entrance', 'Traffic light stuck on red', 'No water from our taps',
                     'Whole street lost power', 'Streetlight is out on Cedar Lane', 'Cracked pavement along the curb',
                     'The water main is leaking near the curb']:
            with self.subTest(text=text): self.assertFalse(check(text)['emergency'])

    def test_negation_is_respected(self):
        for text in ["I don't smell gas, just no water", 'There is no smoke or fire, only a pothole', 'no sparks, the light is just out']:
            with self.subTest(text=text): self.assertFalse(check(text)['emergency'])

    def test_negation_does_not_hide_a_second_hazard(self):
        self.assertIn('power_line', self.types('no power and a fallen wire on the road'))

    def test_fire_hydrant_is_not_a_fire(self):
        self.assertFalse(check('the fire hydrant is leaking on 7th street')['emergency'])

    def test_output_shape(self):
        r = check('gas leak by the school')
        self.assertTrue(r['message']); self.assertTrue(r['hazards'][0]['advice']); self.assertEqual(check('')['hazards'], [])
        self.assertFalse(check(None)['emergency'])

if __name__ == '__main__': unittest.main()
