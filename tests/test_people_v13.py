"""Public regressions for long projects, voice routing and age-based geometry."""
import json,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from pyreels.schema import validate_project
from pyreels.lipsync import generate_lipsync
from pyreels.dialogue import drive,speaking,voice_project
from pyreels.people import PEOPLE,shape
from pyreels.character import CharacterSpec,build_character,validate_character
from pyreels.town.timeline import Project
from pyreels.town.face_v8 import Face
from pyreels.town.human_detail import locks,textiles

class PeopleTests(unittest.TestCase):
    def test_budget(self):
        def report(*durations):
            return validate_project(dict(mode='motion_graphics',shots=[dict(set='none',duration=d) for d in durations]))
        self.assertTrue(report(300)['valid'])
        self.assertTrue(report(60,1)['warnings'])
        self.assertFalse(report(150,150.001)['valid'])
        self.assertFalse(report(float('nan'))['valid'])
        self.assertTrue(report(*([.1]*3000))['valid'])
    def test_age(self):
        sizes=[]
        for age in range(111):
            spec=build_character(dict(character={'age':age,'gender':'female'}))
            form=shape(spec)
            self.assertGreater(form.size,0)
            sizes.append(form.size)
        self.assertTrue(sizes[0]<sizes[9]<sizes[25])
        self.assertLess(sizes[80],sizes[25])
        self.assertFalse(validate_character({'age':-1})['valid'])
        self.assertFalse(validate_character({'age':111})['valid'])
    def test_persistence(self):
        for model in PEOPLE:
            a=build_character(dict(character={'preset':model}))
            b=CharacterSpec.from_dict(a.to_dict())
            self.assertEqual((a.gender,a.age,a.fabric,a.haircut),(b.gender,b.age,b.fabric,b.haircut))
            self.assertTrue(validate_character(b.to_dict())['valid'])
    def test_hair(self):
        for v in locks().values():
            self.assertTrue(np.isfinite(v).all())
            self.assertEqual(v.shape[1],8)
            np.testing.assert_allclose(np.linalg.norm(v[:,3:6],axis=1),1.,atol=.001)
    def test_surfaces(self):
        for _,im in textiles(128):
            self.assertGreater(np.asarray(im)[:,:,3].std(),10)
    def test_speaker(self):
        a,b=dict(id='a'),dict(id='b')
        shot={'actors':[a,b]}
        self.assertTrue(speaking({},shot,a,.3))
        self.assertFalse(speaking({},shot,b,.3))
        self.assertTrue(speaking({'speaker':'b'},shot,b,.3))
        b.update(speech=[[.2,.4]])
        self.assertFalse(speaking({},shot,a,.3))
        self.assertTrue(speaking({},shot,b,.3))
        self.assertFalse(speaking({},shot,b,.41))
    def test_silence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'tone.wav'
            samples=np.zeros(16000)
            samples[3200:12000]=np.sin(np.arange(8800)*.25)*21000
            with wave.open(str(path),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(samples.astype('<i2').tobytes())
            tr=generate_lipsync(path)
            self.assertEqual(drive(Face(),tr.sample(.05)).jaw,0)
            self.assertGreater(drive(Face(),tr.sample(.42)).jaw,.2)
            self.assertEqual(drive(Face(),tr.sample(1.1)).jaw,0)
            out=Path(d)/'talk.json'
            self.assertEqual(voice_project(path,out,'woman')['duration'],1.)
            data=json.loads(out.read_text('utf8'))
            self.assertTrue(validate_project(data,out.parent)['valid'])
            class Sink:
                def face(self,name,f,c):self.expression=f
            sink=Sink()
            scene=Project(sink,out)
            scene.evaluate(.4)
            self.assertGreater(sink.expression.jaw,.2)
            scene.evaluate(.99)
            self.assertEqual(sink.expression.jaw,0)
    def test_bones_resize(self):
        class Sink:
            def face(self,*args):pass
        root=Path(__file__).parents[1]/'pyreels'/'town'
        scene=Project(Sink(),root/'people.json')
        def measure(t):
            scene.evaluate(t)
            b=scene.sockets['lead']
            return np.linalg.norm(b['l_el'][:3,3]-b['l_hand'][:3,3]),b['head'][1,3]
        adult=measure(.4);child=measure(4.4);baby=measure(10.4)
        for i in range(2):self.assertTrue(baby[i]<child[i]<adult[i])
