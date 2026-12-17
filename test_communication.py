import unittest
from datetime import datetime
from communication import message, recipients, append_history, CHANNELS

class CommunicationTests(unittest.TestCase):
    def setUp(self):
        self.p=dict(incident='C1',estimated_households=40,crew='Crew 1',eta_minutes=12.2)
        self.now=datetime(2026,1,1,12)
    def make(self,status='Investigating',channel='SMS',**kw):
        return message(self.p,status,channel,self.now,**kw)
    def test_channels(self):
        for c in CHANNELS: self.assertIn('DEMO',self.make(channel=c)['body'])
    def test_eta(self):
        self.assertIn('13 min',self.make()['body']); self.assertIn('Restoration time is not confirmed',self.make()['body'])
    def test_no_crew(self):
        self.p['crew']=None; self.assertNotIn('Estimated crew arrival',self.make()['body'])
    def test_restoration_guard(self):
        with self.assertRaises(ValueError): self.make('Restored')
    def test_confirmed(self):
        self.assertIn('Restoration has been confirmed',self.make('Restored',confirmed=True)['body'])
    def test_uncertain(self):
        b=self.make(quality_ok=False)['body']; self.assertNotIn('40 households',b); self.assertNotIn('13 min',b)
    def test_recipients(self):
        self.assertEqual(recipients([dict(incident='C1',household_id='H1')]*2+[dict(incident='C2',household_id='H2')],'C1'),['H1'])
    def test_history(self):
        h=[]; r=self.make(); append_history(h,r); append_history(h,r); self.assertEqual(len(h),1)
    def test_personalized(self):
        self.assertIn('Your household',self.make(household='H1')['body'])
    def test_invalid_status(self):
        with self.assertRaises(ValueError): self.make('Unknown')
