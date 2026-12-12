"""Run with python3 scripts/test_review.py."""
import unittest
from director import validate
from motion_review import inspect


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(fps=30, frames=30, width=1920, height=1080, audio=True, idea='open',
            shots=[dict(start=a, end=b, hits=h, visual='object', action='rotate',
                        focus='hinge', sound='click', exit='circle')
                   for a,b,h in [(0,20,[4,7]),(20,30,[25])]])
        self.delta = [0]*30

    def test_offset_and_silence(self):
        self.delta[6]=20
        cues=inspect(self.plan,self.delta,[7])[0]['cues']
        self.assertIsNone(cues[0]['peak_frame'])
        self.assertIsNone(cues[0]['bass_delta'])
        self.assertEqual(cues[1]['peak_minus_bass'],-1)
        self.assertEqual(cues[1]['visual_delta'],-1)
        self.assertTrue(all(a['window'][1]<b['window'][0] for a,b in zip(cues,cues[1:])))

    def test_spike_and_planned_cut(self):
        self.delta[13]=55
        report,frames=inspect(self.plan,self.delta,[])
        self.assertEqual(report['unmarked_spikes'][0]['frame'],13)
        self.assertEqual(report['seams'][0]['carry'],'circle')
        self.assertTrue({12,13,14,18,19,20,21}<=frames)
        self.plan['shots'][0].update(cuts=[13],hold=[15,19])
        validate(self.plan)
        report,frames=inspect(self.plan,self.delta,[])
        self.assertFalse(report['unmarked_spikes'])
        self.assertTrue({12,13,14,15,16,18}<=frames)

    def test_cut_validation(self):
        for cuts in ([0],[20],[-1],[3,3],[8,7],[False]):
            self.plan['shots'][0]['cuts']=cuts
            with self.assertRaises(ValueError):
                validate(self.plan)


if __name__=='__main__':
    unittest.main()
