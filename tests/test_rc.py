import unittest,tempfile,json
from pathlib import Path
from copy import deepcopy
import numpy as np
from PIL import Image
from pyreels.scene import Graph,History
from pyreels.gltf import Asset,interpolate
from pyreels.motion import BVH,Visemes
from pyreels.animation import weights,sample,ground
from pyreels.physics import XPBD
from pyreels.accelerate import weighted4,skin_matrices
from pyreels.passes import Readback
from pyreels.nle import waveform,effects
from pyreels.town.director import ROOT,old,TownRenderer
from pyreels.town.timeline import Project
from pyreels.town.automation import plan

class CPU(unittest.TestCase):
    def test_graph(self):
        data={'shots':[{'camera':{},'actors':[dict(id='x')]}]}
        g=Graph.shots(data)
        self.assertEqual(list(g.nodes),list(Graph.shots(deepcopy(data)).nodes))
        root,cam,actor=list(g.nodes)
        mat=np.eye(4);mat[1,3]=2
        g.nodes[root].data['matrix']=mat.tolist()
        self.assertEqual(g.world(actor)[1,3],2)
        with self.assertRaises(ValueError):g.reparent(root,actor)
    def test_history_branch(self):
        h=History()
        t={'x':2};h.record(t,{'x':1})
        self.assertTrue(h.undo());self.assertEqual(t['x'],1)
        self.assertTrue(h.redo());self.assertEqual(t['x'],2)
        h.undo();t['x']=3;h.record(t,{'x':1})
        self.assertFalse(h.redo())
    def test_skin_morph(self):
        asset=Asset(ROOT/'pip.glb')
        def geom(t,**kwargs):return [v[:,:3] for k,v,m,p in asset.geometry(t,**kwargs)]
        a,b,c=geom(0),geom(1),geom(0,morph={'AA':1})
        self.assertGreater(max(np.max(abs(x-y)) for x,y in zip(a,b)),.4)
        self.assertTrue(np.allclose(a[0],b[0]))
        self.assertGreater(np.ptp(c[-1][:,1]),np.ptp(a[-1][:,1])*3)
        self.assertTrue(np.allclose(geom(2)[-1],a[-1]))
    def test_cubic_gltf(self):
        v=np.array([[0],[0],[0],[0],[2],[0]],dtype=float)
        self.assertAlmostEqual(float(interpolate(np.array([0,1]),v,.5,'CUBICSPLINE')[0]),1.)
    def test_bvh(self):
        b=BVH(ROOT/'reach.bvh').tracks()
        self.assertGreater(float(sample(b['r_sh_z'],1)),1)
        self.assertEqual(len(b['r_elbow']['keys']),9)
    def test_voice(self):
        v=Visemes(ROOT/'elevenlabs_vo.mp3')
        self.assertGreater(sum(v.at(.4).values()),.5)
        self.assertEqual(sum(v.at(-1).values()),0)
    def test_curves(self):
        self.assertAlmostEqual(float(sample(dict(keys=[[0,0],[1,2]]),.5)),1.,places=5)
        self.assertTrue(0<sample(dict(mode='spline',keys=[[0,0],[1,1],[2,0]]),.5)<1)
        with self.assertRaises(ValueError):sample(dict(keys=[[0,0],[0,1]]),0.)
    def test_transitions(self):
        tree=dict(initial='idle',events=[[1,dict(speed=2)]],rules=[dict(when=['speed','>',1],to='run',fade=.5)])
        self.assertEqual(dict(weights(tree,1.25)),dict(idle=.5,run=.5))
        self.assertEqual(weights(tree,0),[('idle',1.)])
        self.assertAlmostEqual(dict(weights(dict(points=[[0,'a'],[1,'b']],value=.3),0))['b'],.3)
    def test_ground(self):
        p=ground({'plant':True},[0,0,0],0,1,lambda x,z:.2*x+.1*z)
        self.assertGreater(p['r_foot'][1],p['l_foot'][1])
        self.assertAlmostEqual(p['r_roll'],np.arctan(.2))
    def test_dynamics(self):
        cloth=XPBD.cloth(4,4)
        initial=cloth.x.copy()
        for i in range(8):cloth.step(1/60,floor=-.06)
        np.testing.assert_equal(cloth.x[:4],initial[:4])
        self.assertAlmostEqual(cloth.x[:,1].min(),-.06)
        s=XPBD.strand()
        s.step(.01,accel=(25,0,0),spheres=[([0,-.05,0],.018)])
        self.assertTrue(np.isfinite(s.x).all())
        self.assertGreater(s.x[-1,0],0)
    def test_accel(self):
        mat=np.arange(32).reshape(2,4,4)
        ix=np.array([[0,1,0,0]]);ws=np.array([[.7,.3,0,0]])
        np.testing.assert_allclose(weighted4(mat,ix,ws),skin_matrices(mat,ix,ws,False))
    def test_direction(self):
        row=plan('Kamerayı yavaşça yaklaştır, oyuncu sevinsin')['shots'][0]
        self.assertEqual(row['actors'][0]['action'],'celebrate')
        self.assertEqual(row['camera']['eye']['mode'],'bezier')
    def test_sound(self):
        w=waveform(ROOT/'mix.wav',100)
        self.assertEqual(len(w),100)
        self.assertTrue(any(lo<0<hi for lo,hi in w))
    def test_fx_cycle(self):
        with self.assertRaises(ValueError):list(effects({'x':{'input':'x'}},'x',ROOT,ROOT))

class Frames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=old.setup_engine(180,320,TownRenderer)
        cls.scene=Project(cls.r,ROOT/'rc.json')
    @classmethod
    def frame(cls,t):
        return cls.r.render_frame(*cls.scene.evaluate(t),time_s=t)
    def test_aov(self):
        obj,c,_,_=self.scene.evaluate(.5)
        passes=self.r.passes(obj,c)
        self.assertGreater(passes['mask'].max(),0)
        self.assertGreater(passes['depth'].max(),0)
        self.assertEqual(passes['normal'].shape,(320,180,3))
    def test_golden(self):
        for t in (.37,5.1,6.71):
            with self.subTest(t=t):
                expected=np.asarray(Image.open(Path(__file__).parent/f'golden/{t}.png'))
                rgb=self.frame(t)
                delta=np.abs(rgb.astype(float)-expected)
                self.assertLess(delta.mean(),6.)
                self.assertLess((delta>38).mean(),.045)
    def test_readback(self):
        q=Readback(self.r)
        reference=self.frame(.4)
        for t in (.4,5.2):
            self.r.render_frame(*self.scene.evaluate(t),time_s=t,read=False)
            pair=q.push(t)
        np.testing.assert_array_equal(pair[1],reference)
        self.assertEqual(q.pop()[0],5.2)
        np.testing.assert_array_equal(self.frame(.4),reference)
    def test_hdr(self):
        import cv2
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'light.hdr'
            cv2.imwrite(str(path),np.full((16,32,3),1.4,'f4'))
            self.r.environment(path)
            o,c,s,p=self.scene.evaluate(.5)
            a=self.r.render_frame(o,c,s,p)
            s['ibl']=1.
            b=self.r.render_frame(o,c,s,p)
            self.assertGreater(np.abs(a.astype(float)-b).mean(),1.)