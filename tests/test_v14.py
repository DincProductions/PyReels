import unittest
from dataclasses import replace
import numpy as np
from pyreels.town.face_v8 import Face,paint
from pyreels.town.portrait14 import beard,lids,lens,facial_field
from pyreels.town.dynamics14 import hair_motion,garment,bend
from pyreels.town.shapes_v8 import meshes
from pyreels.town.human_detail import locks
from pyreels.character import build_character,CharacterSpec,validate_character

class PortraitTests(unittest.TestCase):
    def spec(self,preset):
        return build_character({'character':{'preset':preset}})
    def test_beard(self):
        self.assertEqual(beard(self.spec('boy')),'none')
        self.assertEqual(beard(self.spec('man')),'short')
        self.assertEqual(beard(self.spec('elder_man')),'full')
        self.assertEqual(beard(self.spec('woman')),'none')
    def test_controls(self):
        s=replace(self.spec('man'),beard='none',wrinkles=.44)
        t=CharacterSpec.from_dict(s.to_dict())
        self.assertEqual((t.beard,t.wrinkles),('none',.44))
        self.assertFalse(validate_character({'wrinkles':1.1})['valid'])
    def test_age_lines(self):
        for key in ('elder_woman','elder_man'):
            s=self.spec(key)
            a=paint(Face(),spec=s)
            b=paint(Face(),spec=replace(s,wrinkles=0))
            self.assertGreater(np.count_nonzero(np.asarray(a)!=np.asarray(b)),300)
    def test_eye_geometry(self):
        a=lids(Face())[0]
        b=lids(Face(blink=1))[0]
        self.assertEqual(a.shape,b.shape)
        self.assertGreater(abs(a-b).max(),.3)
        self.assertLess(np.linalg.norm(lens(.13,1.031)[:,:3],axis=1).max(),np.linalg.norm(b[:,:3],axis=1).min())
    def test_expression(self):
        a=meshes()['face8'].copy()
        b=a.copy()
        facial_field(a,Face(smile=1,brow=1),self.spec('woman'))
        self.assertGreater(abs(a-b).max(),.01)
    def test_hair(self):
        a={'action':'idle','wind':1.6}
        first=hair_motion(a,.95,2)
        hair_motion(a,.23,2)
        np.testing.assert_array_equal(first,hair_motion(a,.95,2))
        raw=locks()['wave13']
        moved=bend(raw,first,.73)
        self.assertGreater(abs(moved[:,:3]-raw[:,:3]).max(),.01)
        self.assertTrue(np.isfinite(moved).all())
    def test_fit(self):
        base=meshes()['hoodie']
        def width(build):
            v=garment(base,'hoodie',build,1,.35)
            return np.abs(v[abs(v[:,1]+.18)<.03,0]).max()
        self.assertLess(width('slim'),width('heavy'))
