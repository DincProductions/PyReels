"""CPU regressions for geometry, shot evaluation, overlay rounding and attachments."""
import unittest
from pathlib import Path
import numpy as np
from . import rig_v9 as rig
from .performance import ACTIONS,LEGACY,curve
from .layers import primary,pose_at,mirror
from .timeline import Project
from .director import overlays
from .tailor import fabrics,tailored
from .shapes_v8 import meshes
ROOT=Path(__file__).resolve().parent
HAS_DEMO_SCORE=(ROOT/'../../assets-demo/motion_score.wav').resolve().is_file()

class Sink:
    def face(self,*args):pass

class MotionTests(unittest.TestCase):
    def test_all_actions(self):
        self.assertEqual(len(ACTIONS-LEGACY),38)
        for action in ACTIONS:
            for t in (0,.1,.39,.65,1.,1.45,1.81,2.):
                pos,yaw,scale,p=primary(dict(action=action),t,2)
                joints=rig.skeleton(p)
                self.assertTrue(np.isfinite(list(joints.values())).all(),action)
                for side in 'lr':
                    for upper,lower,length in [('thigh','shin',.42),('shin','foot',.42),('arm','el',.38),('el','hand',.39)]:
                        v=joints[side+'_'+upper][:3,3]-joints[side+'_'+lower][:3,3]
                        self.assertAlmostEqual(np.linalg.norm(v),length,places=5,msg=action)
    def test_kinematic_limits(self):
        p=pose_at({'action':'idle','pose':{'r_elbow':5,'l_knee':-3,'l_wrist':-7}},0,1)[-1]
        self.assertLessEqual(p['r_elbow'],2.7)
        self.assertEqual(p['l_knee'],0)
        self.assertGreaterEqual(p['l_wrist'],-1.35)
    def test_finger_independence(self):
        _,a=rig.actor(pose={'r_index':.15})
        _,b=rig.actor(pose={'r_index':.94})
        self.assertGreater(np.linalg.norm(a['r_index_tip']-b['r_index_tip']),.1)
        np.testing.assert_allclose(a['r_middle_tip'],b['r_middle_tip'])
        for side in 'lr':
            for finger in ('index','middle','ring','little','thumb'):
                self.assertIn(side+'_'+finger+'_tip',b)
    def test_layer_mask(self):
        a={'action':'walk','layers':[dict(start=.16,end=1.8,mask='r',action='wave')]}
        plain=primary(dict(action='walk'),.91,2)[-1]
        mixed=primary(a,.91,2)[-1]
        np.testing.assert_allclose(plain['r_foot'],mixed['r_foot'])
        self.assertEqual(plain['l_elbow'],mixed['l_elbow'])
        self.assertNotEqual(plain['r_elbow'],mixed['r_elbow'])
    def test_mirror_roundtrip(self):
        p=primary({'action':'clap'},.74,1.4)[3]
        q=mirror(mirror(p))
        for k in p:np.testing.assert_allclose(p[k],q[k])
    def test_seekable_spring(self):
        cfg={'action':'dance'}
        expected=pose_at(cfg,.76,2)[3]['lag']
        pose_at(cfg,1.32,2)
        np.testing.assert_array_equal(expected,pose_at(cfg,.76,2)[3]['lag'])
        self.assertGreater(np.linalg.norm(expected),.001)
    @unittest.skipUnless(HAS_DEMO_SCORE,'assets-demo/motion_score.wav not present in lite package')
    def test_contact_pins(self):
        p=Project(Sink(),ROOT/'showcase.json')
        for t in (20,20.48,20.87,21.33,21.98):
            p.evaluate(t)
            a,b=[p.sockets[name]['r_hand'][:3,3] for name in ('josh','nova')]
            self.assertAlmostEqual(a[1],b[1],places=5)
            np.testing.assert_allclose(b-a,[.15,0,.088],atol=2e-5)
    def test_catalog(self):
        project=Project(Sink(),ROOT/'motion_lab.json')
        self.assertEqual({s['actors'][0]['action'] for _,s in project.shots},ACTIONS)
        for t,_ in project.shots:
            objs,cam,style,post=project.evaluate(t+.76)
            self.assertGreaterEqual(len(objs),100)
            self.assertTrue(np.isfinite([o['model'] for o in objs]).all())
    @unittest.skipUnless(HAS_DEMO_SCORE,'assets-demo/motion_score.wav not present in lite package')
    def test_shooting(self):
        scene=Project(Sink(),ROOT/'showcase.json')
        scene.evaluate(.27)
        for h in (320,576,1280,1920):
            im=np.zeros((h,int(h*9/16),3),np.uint8)
            out=overlays(im,.27,scene,False)
            self.assertEqual(out.shape,im.shape)
            self.assertGreater(out.max(),100)
            np.testing.assert_array_equal(overlays(im,.27,scene,True),im)
    def test_uv(self):
        for name,v in meshes().items():
            if name not in ('sleeve','hoodie','fore','denim'):continue
            verts=tailored(v,name)
            self.assertTrue(np.isfinite(verts).all())
            self.assertGreater(np.ptp(verts[:,6]),.95)
    def test_materials(self):
        for name,img in fabrics(256):
            self.assertEqual(img.mode,'RGBA')
            self.assertGreater(np.asarray(img)[:,:,3].std(),10.)
    def test_hermite(self):
        v=[curve(x,(0,0),(.1,1),(.24,.8),(1,0)) for x in np.linspace(0,1,101)]
        self.assertLessEqual(max(v),1.000001)
        self.assertGreaterEqual(min(v),-.000001)
    def test_floor(self):
        for name in ('dash','limp','sneak','heavy_walk','retreat','sidestep'):
            prev={}
            for t in np.linspace(0,2,91):
                pos,yaw,s,p=primary({'action':name},t,2)
                b=rig.skeleton(p)
                for k in 'lr':
                    if abs(p[k+'_foot'][1]-.14)<1e-8:
                        ankle=b[k+'_foot'][:3,3]+pos
                        if k in prev:np.testing.assert_allclose(prev[k],ankle,atol=.0001,err_msg=name)
                        prev[k]=ankle
                    else:prev.pop(k,None)

if __name__=='__main__':unittest.main()
