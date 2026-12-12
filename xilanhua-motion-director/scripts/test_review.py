"""Run with python3 scripts/test_review.py."""
import unittest
from director import validate
from visual import samples, changed, preview_size
from timeline import write_sound
from soundtrack import locate
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from motion_review import inspect
from impact import inspect_impacts, sample_report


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

    def test_impact_plan_and_missing_trace(self):
        shot=self.plan['shots'][0]
        for wrong in ([0],[2],[7,4],[7,7],[4.0]):
            shot['impacts']=wrong
            with self.assertRaises(ValueError):
                validate(self.plan)
        shot['impacts']=[4,7]
        validate(self.plan)
        self.delta[4]=4
        self.delta[9]=12
        motion=inspect(self.plan,self.delta,[])[0]
        report=inspect_impacts(self.plan,motion)
        self.assertFalse(report['trace_provided'])
        self.assertEqual(report['visual_recheck'],[7])
        with self.assertRaises(ValueError):
            inspect_impacts(self.plan,motion,[])

    def test_slow_wipe_and_rebound(self):
        row={'frame':8,'start':5,'label':'wipe','from':0,'to':1,'kind':'accent'}
        row['values']=[(i/13)**2*(3-2*i/13) for i in range(14)]
        r=sample_report(row,30,30)
        self.assertAlmostEqual(r['progress'],.1352,places=3)
        self.assertEqual(r['peak_delta'],4)
        self.assertIn('spread_or_mistimed',r['flags'])
        row['values']=[0,.035,.17,.72,.92,1.035,.999,1,1]
        r=sample_report(row,30,30)
        self.assertEqual(r['flags'],[])
        self.assertEqual((r['peak_delta'],r['overshoot'],r['settled_frame']),(0,.035,11))
        row['values'][5]=1.12
        self.assertIn('large_rebound',sample_report(row,30,30)['flags'])
        for values in ([0,1],[0,.1,.3,.5,float('nan')]):
            with self.assertRaises(ValueError):
                sample_report(dict(row,values=values),30,30)

    def test_contact_is_not_an_eased_wipe(self):
        row=dict(frame=4,start=1,kind='contact',label='paper',values=[90,65,40,0,0,0])
        row.update({'from':90,'to':0})
        self.assertFalse(sample_report(row,30,30)['flags'])
        row['values']=[90,65,40,22,-3,0]
        self.assertEqual(sample_report(row,30,30)['flags'],['wrong_contact','penetration'])

    def test_cut_validation(self):
        for cuts in ([0],[20],[-1],[3,3],[8,7],[False]):
            self.plan['shots'][0]['cuts']=cuts
            with self.assertRaises(ValueError):
                validate(self.plan)


class VisualAndMusicTests(unittest.TestCase):
    def test_small_screen_dimensions(self):
        self.assertEqual(preview_size(dict(width=1920,height=1080),512),(512,288))
        self.assertEqual(preview_size(dict(width=1080,height=1920),360),(202,360))
        with self.assertRaises(ValueError):
            preview_size(dict(width=1920,height=1080),0)

    def test_no_accidental_replacement_wav(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'beat.wav'
            for plan in (dict(audio=True),dict(audio=True,music='thu-v4'),dict(audio=False)):
                with self.assertRaisesRegex(ValueError,'custom'):
                    write_sound(plan,path)
                self.assertFalse(path.exists())

    def test_only_changes_inside_the_reveal_count(self):
        before = bytes(4*4*3)
        after = bytearray(before)
        after[:3] = b'\xff'*3
        region = (.25,.25,.5,.5)
        self.assertEqual(changed(before,after,(4,4),region),0)
        after[15] = 24
        self.assertEqual(changed(before,after,(4,4),region),.25)

    def test_sampling_is_sorted_and_includes_probe(self):
        p = dict(frames=10,boards=[['a',[8,1,4]],['b',[4,5]]],
                 reveals=[dict(before=0,after=5,roi=[0,0,1,1])])
        self.assertEqual(samples(p),[0,1,4,5,8])
        p['reveals'][0]['roi'] = [.6,0,.5,1]
        with self.assertRaises(ValueError):
            samples(p)

    def test_explicit_path_cannot_silently_fall_back(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'input.m4a'
            with patch.dict('os.environ',THU_V4_MIX=str(path)):
                with self.assertRaises(ValueError):
                    locate()
                path.touch()
                with patch('soundtrack.original',return_value=False):
                    with self.assertRaises(ValueError):
                        locate()
                with patch('soundtrack.original',return_value=True):
                    self.assertEqual(locate(),path.resolve())


if __name__=='__main__':
    unittest.main()
