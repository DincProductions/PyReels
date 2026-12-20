"""Offline regression checks. These do not create a GL context."""
import unittest
from pathlib import Path
from math import cos as cosine
import numpy as np
from . import motion_v8 as motion
from . import rig_v8 as rig
from .face_v8 import MOODS,acting,paint
from .shapes_v8 import meshes
from .timeline_v8 import Project,pose_at,ACTIONS

class RigTests(unittest.TestCase):
    def test_poles_and_reach(self):
        for b in [(0,0,0),(0,0,2),(.3,.4,.2),(0,-.33,0)]:
            mid,end=motion.solve([0,0,0],b,(0,0,1),.38,.39)
            self.assertAlmostEqual(np.linalg.norm(mid),.38)
            self.assertAlmostEqual(np.linalg.norm(end-mid),.39)
    def test_feet(self):
        for running,stride in [(0,1.11),(1,1.68)]:
            last={}
            for d in np.linspace(0,stride*4,241):
                p=motion.travel(d,d,4*stride,running,stride)
                b=rig.skeleton(p)
                for s,k in ((-1,'l'),(1,'r')):
                    goal,pitch,contact=motion.step(d,s,stride,running,4*stride)
                    foot=b[k+'_foot'][:3,3]+[0,0,d]
                    if contact:
                        np.testing.assert_allclose(foot[1],.14,atol=1e-5)
                        if k in last:np.testing.assert_allclose(foot,last[k],atol=1e-5)
                        last[k]=foot
                    else:last.pop(k,None)
                    self.assertGreaterEqual(foot[1]-.14*cosine(pitch)-max(.29*np.sin(pitch),-.15*np.sin(pitch)),-.002)
    def test_hammer_sync(self):
        for i in range(7):
            t=24.75+i*.75
            y=1.324-.07*(t-24.25)/5.5
            p=motion.strike(t,0,y)
            p.update(plant=True)
            _,b=rig.actor((-.36,0,-2.02),pose=p,hammer=True)
            np.testing.assert_allclose(b['strike'][:3,3],[.08,y,-1],atol=2e-5)
    def test_meshes(self):
        for name,v in meshes().items():
            self.assertTrue(np.isfinite(v).all(),name)
            self.assertEqual(v.shape[1],8)
            self.assertEqual(len(v)%3,0)
            np.testing.assert_allclose(np.linalg.norm(v[:,3:6],axis=1),1,atol=.001)
    def test_caps(self):
        from .shapes_v8 import loft
        v=loft([(-.5,.3,.3,0),(.5,.3,.3,0)])
        tris=v.reshape(-1,3,8)
        normals=np.cross(tris[:,1,:3]-tris[:,0,:3],tris[:,2,:3]-tris[:,0,:3])
        self.assertTrue(np.all((normals*tris[:,0,3:6]).sum(axis=1)>0))
    def test_eyes(self):
        f=acting(1,[(0,'neutral'),(2,'shock')],blinks=[1])
        self.assertEqual(f.blink,1)
        self.assertNotEqual(paint(f).tobytes(),paint(MOODS['neutral']).tobytes())
    def test_shots(self):
        class Dummy:
            def face(self,*args):pass
        p=Project(Dummy(),Path(__file__).with_name('cast.json'))
        before=p.evaluate(3.72)
        for t in p.samples:p.evaluate(t)
        after=p.evaluate(3.72)
        np.testing.assert_equal([x['model'] for x in before[0]],[x['model'] for x in after[0]])
    def test_actions(self):
        for action in ACTIONS:
            for t in (0,.25,.65,1.2):
                pos,yaw,scale,p=pose_at(dict(action=action),t,1.2)
                _,b=rig.actor(pos,yaw,p,t,scale)
                for mat in b.values():self.assertTrue(np.isfinite(mat).all())
    def test_wave(self):
        _,_,_,p=pose_at({'action':'wave'},.6,2)
        b=rig.skeleton(p)
        self.assertGreater(b['r_hand'][1,3],b['r_el'][1,3])
    def test_rotation_scale(self):
        _,b=rig.actor((1,0,2),np.pi/2,dict(plant=True),scale=1.5)
        np.testing.assert_allclose(b['r_foot'][:3,3],[1,.21,2-.182*1.5],atol=1e-5)

if __name__=='__main__':unittest.main()
